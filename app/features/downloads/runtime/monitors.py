"""Queue monitoring functions."""

import asyncio
import time
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import TYPE_CHECKING

from app.features.downloads.items import Item, ItemDTO
from app.library.ag_utils import ag
from app.library.config import RetryRule
from app.library.Events import Events
from app.library.logging import get_logger
from app.library.Utils import dt_delta, str_to_dt

from .temp_manager import discard_temp, read_marker, temp_name

if TYPE_CHECKING:
    from app.library.config import Config

    from .core import Download
    from .queue_manager import DownloadQueue

LOG = get_logger()

RETRYABLE_ERRORS = (
    RetryRule(pattern="http error 403"),
    RetryRule(pattern="http error 410"),
    RetryRule(pattern="http error 416"),
    RetryRule(pattern="bytes read"),
)


def retry_delay(error: str | None, rules: tuple[RetryRule, ...], attempt: int, default: int) -> int | None:
    if not error:
        return None

    text = error.casefold()
    delay = None
    for rule in rules:
        pattern = rule.pattern
        matches = pattern.casefold() in text if isinstance(pattern, str) else pattern.search(error) is not None
        if not matches:
            continue

        seconds = rule.delays[min(attempt, len(rule.delays) - 1)] if rule.delays else default
        delay = seconds if delay is None else max(delay, seconds)
    return delay


async def check_for_stale(queue: "DownloadQueue") -> None:
    """
    Monitor pool for stale downloads and cancel them if needed.

    Iterates through active queue items and cancels any that have become stale
    (not making progress for an extended period).

    Args:
        queue: DownloadQueue instance

    """
    if queue.is_paused() or queue.queue.empty():
        return

    for _id, item in list(queue.queue.items()):
        if not item.is_stale():
            continue

        try:
            LOG.warning(
                f"Cancelling stale download '{item.info.title}' from queue.",
                extra={
                    "download": {
                        "download_id": _id,
                        "item_id": item.info.id,
                        "title": item.info.title,
                        "url": item.info.url,
                        "status": item.info.status,
                    }
                },
            )
            await queue.cancel([_id])
        except Exception as e:
            LOG.exception(
                f"Failed to cancel stale download '{item.info.title}'.",
                extra={
                    "download": {
                        "download_id": _id,
                        "item_id": item.info.id,
                        "title": item.info.title,
                        "url": item.info.url,
                        "status": item.info.status,
                        "exception_type": type(e).__name__,
                    }
                },
            )


async def check_live(queue: "DownloadQueue") -> None:
    """
    Monitor the queue for items marked as live events and queue them when time is reached.

    Checks history for live streams/premieres that are scheduled to start and
    re-adds them to the download queue when their start time arrives.

    Args:
        queue: DownloadQueue instance

    """
    if queue.is_paused() or queue.done.empty():
        return

    if queue.config.debug:
        LOG.debug("Checking history queue for queued live stream links.")

    time_now = datetime.now(tz=UTC)

    status: list[str] = ["not_live", "is_upcoming", "is_live"]

    for id, item in list(queue.done.items()):
        if item.info.status not in status:
            continue

        if not item.is_live:
            LOG.debug(
                "Skipping history item '%s' because it is not a live stream.",
                item.info.title,
                extra={
                    "download": {
                        "download_id": id,
                        "item_id": item.info.id,
                        "title": item.info.title,
                        "status": item.info.status,
                    }
                },
            )
            continue

        duration: int | None = item.info.extras.get("duration", None)
        is_premiere: bool = item.info.extras.get("is_premiere", False)

        live_in: str | None = item.info.live_in or ag(item.info.extras, ["live_in", "release_in"], None)
        if not live_in:
            LOG.debug(
                "Skipping %s '%s' because no start time is set.",
                "premiere video" if is_premiere else "live stream",
                item.info.title,
                extra={
                    "download": {
                        "download_id": id,
                        "item_id": item.info.id,
                        "title": item.info.title,
                        "is_premiere": is_premiere,
                    }
                },
            )
            continue

        starts_in = str_to_dt(live_in)
        starts_in = starts_in.replace(tzinfo=UTC) if starts_in.tzinfo is None else starts_in.astimezone(UTC)

        if time_now < (starts_in + timedelta(minutes=1)):
            starts_in_text = dt_delta(starts_in - time_now)
            LOG.debug(
                "Live item '%s' is not ready yet. Starts in %s.",
                item.info.title,
                starts_in_text,
                extra={
                    "download": {
                        "download_id": id,
                        "item_id": item.info.id,
                        "title": item.info.title,
                        "live_in": live_in,
                        "starts_in": starts_in_text,
                    }
                },
            )
            continue

        if queue.config.prevent_live_premiere and is_premiere and duration:
            buffer_time = queue.config.live_premiere_buffer if queue.config.live_premiere_buffer >= 0 else 5
            premiere_ends: datetime = starts_in + timedelta(minutes=buffer_time, seconds=duration)
            if time_now < premiere_ends:
                start_after = premiere_ends.astimezone().isoformat()
                LOG.debug(
                    "Premiere '%s' is still running; download will start after '%s'.",
                    item.info.title,
                    start_after,
                    extra={
                        "download": {
                            "download_id": id,
                            "item_id": item.info.id,
                            "title": item.info.title,
                            "is_premiere": is_premiere,
                            "start_after": start_after,
                        }
                    },
                )
                continue

        LOG.info(
            f"Retrying live download '{item.info.title}' from '{item.info.url}'.",
            extra={
                "download": {
                    "download_id": id,
                    "item_id": item.info.id,
                    "title": item.info.title,
                    "url": item.info.url,
                    "preset": item.info.preset,
                    "live_in": live_in,
                    "is_premiere": is_premiere,
                }
            },
        )

        try:
            await queue.clear([item.info._id], remove_file=False)
        except Exception as e:
            LOG.exception(
                "Failed to clear live download '%s' before retry.",
                item.info.title,
                extra={
                    "download": {
                        "download_id": id,
                        "item_id": item.info.id,
                        "title": item.info.title,
                        "url": item.info.url,
                        "preset": item.info.preset,
                        "exception_type": type(e).__name__,
                    }
                },
            )
            continue

        try:
            await queue.add(
                item=Item(
                    url=item.info.url,
                    preset=item.info.preset,
                    folder=item.info.folder,
                    cookies=item.info.cookies,
                    template=item.info.template,
                    cli=item.info.cli,
                    extras=item.info.extras,
                )
            )
        except Exception as e:
            await queue.done.put(item)
            LOG.exception(
                "Failed to retry live download '%s' from '%s'.",
                item.info.title,
                item.info.url,
                extra={
                    "download": {
                        "download_id": id,
                        "item_id": item.info.id,
                        "title": item.info.title,
                        "url": item.info.url,
                        "preset": item.info.preset,
                        "exception_type": type(e).__name__,
                    }
                },
            )


def retry_cli(item: Item | ItemDTO, config: "Config") -> str:
    attempt = item.extras.get("retry_attempt")
    if not attempt or not config.retry_fresh or attempt != config.retry:
        return item.cli

    if item.get_ytdlp_opts().get_all().get("continuedl") is False:
        return item.cli

    return f"{item.cli}\n--no-continue".strip()


async def check_retries(queue: "DownloadQueue") -> None:
    """Requeue failed non-live downloads up to the configured retry limit."""
    retry_limit: int = queue.config.retry
    if retry_limit < 1 or queue.is_paused():
        return

    rules = queue.config.retry_errors
    common = (*RETRYABLE_ERRORS, *rules.get("global", ()))
    scoped = {name: phrases for name, phrases in rules.items() if name != "global"}

    items = await queue.done.get_many_by_status("error")
    for id, item in items:
        if item.info.status != "error" or item.is_live:
            continue

        retry_attempt = item.info.extras.get("retry_attempt", 0)
        if not isinstance(retry_attempt, int) or not 0 <= retry_attempt < retry_limit:
            continue

        extractor = item.info.get_extractor() if scoped else None
        applicable = common + scoped.get(extractor.casefold(), ()) if extractor else common
        delay = retry_delay(item.info.error, applicable, retry_attempt, queue.config.retry_delay)
        if delay is None:
            continue

        if delay:
            failed_at = item.info.extras.get("retry_failed_at")
            if not isinstance(failed_at, int | float):
                failed_at = parsedate_to_datetime(item.info.datetime).replace(tzinfo=UTC).timestamp()
            if time.time() < failed_at + delay:
                continue

        retry_attempt += 1
        item.info.extras.pop("retry_failed_at", None)
        item.info.extras["retry_attempt"] = retry_attempt
        cli = retry_cli(item.info, queue.config)
        fresh = cli != item.info.cli
        LOG.info(
            "Retrying failed download '%s' (%d/%d)%s.",
            item.info.title,
            retry_attempt,
            retry_limit,
            " from scratch" if fresh else "",
            extra={
                "download": {
                    "download_id": id,
                    "item_id": item.info.id,
                    "title": item.info.title,
                    "url": item.info.url,
                    "preset": item.info.preset,
                    "retry_attempt": retry_attempt,
                    "retry_limit": retry_limit,
                    "fresh": fresh,
                }
            },
        )

        try:
            await queue.clear([id], remove_file=False)
            result: dict[str, str] = await queue.add(
                item=Item(
                    url=item.info.url,
                    preset=item.info.preset,
                    folder=item.info.folder,
                    cookies=item.info.cookies or "",
                    template=item.info.template or "",
                    cli=cli,
                    extras=item.info.extras.copy(),
                )
            )
            if "ok" != result.get("status"):
                await queue.done.put(item)
                LOG.error(
                    "Failed to retry download '%s' from '%s'. %s",
                    item.info.title,
                    item.info.url,
                    result.get("msg", "Failed to requeue download."),
                    extra={
                        "download": {
                            "download_id": id,
                            "item_id": item.info.id,
                            "title": item.info.title,
                            "url": item.info.url,
                            "preset": item.info.preset,
                            "retry_attempt": retry_attempt,
                            "retry_limit": retry_limit,
                        }
                    },
                )
        except Exception as e:
            await queue.done.put(item)
            LOG.exception(
                "Failed to retry download '%s' from '%s'.",
                item.info.title,
                item.info.url,
                extra={
                    "download": {
                        "download_id": id,
                        "item_id": item.info.id,
                        "title": item.info.title,
                        "url": item.info.url,
                        "preset": item.info.preset,
                        "retry_attempt": retry_attempt,
                        "retry_limit": retry_limit,
                        "exception_type": type(e).__name__,
                    }
                },
            )


async def delete_old_history(queue: "DownloadQueue") -> None:
    """
    Automatically delete old download history based on user specified days.

    Removes finished downloads from history that are older than the configured
    auto_clear_history_days setting. 0 or negative value disables this feature.

    Args:
        queue: DownloadQueue instance

    """
    if queue.config.auto_clear_history_days < 0 or queue.is_paused() or queue.done.empty():
        return

    cutoff_date: datetime = datetime.now(UTC) - timedelta(days=queue.config.auto_clear_history_days)
    items_to_delete: list[tuple[str, ItemDTO]] = []

    for key, download in queue.done.items():
        info: ItemDTO = download.info
        if not info or not info.timestamp:
            continue

        if "finished" != info.status or not info.filename:
            continue

        try:
            timestamp_seconds: float = info.timestamp / 1e9
            item_datetime: datetime = datetime.fromtimestamp(timestamp_seconds, tz=UTC)
            if item_datetime < cutoff_date:
                items_to_delete.append((key, info))
        except (OSError, ValueError, OverflowError) as e:
            LOG.exception(
                "Failed to parse timestamp for history item '%s'.",
                info.title,
                extra={
                    "download": {
                        "download_id": key,
                        "item_id": info.id,
                        "title": info.title,
                        "timestamp": info.timestamp,
                        "exception_type": type(e).__name__,
                    }
                },
            )

    titles: list[str] = []
    for key, info in items_to_delete:
        item_name: str = info.title or info.id or info._id
        queue._notify.emit(
            Events.ITEM_DELETED,
            data=info,
            title="Download Cleared",
            message=f"'{item_name}' record removed from history.",
        )
        titles.append(item_name)
        await queue.done.delete(key)

    if titles:
        LOG.info(
            "Automatically cleared %s old history item(s), including '%s'.",
            len(titles),
            titles[0],
            extra={"deleted_count": len(titles), "titles": titles},
        )


async def cleanup_temp(queue: "DownloadQueue", items: list[tuple[str, "Download"]] | None = None) -> None:
    config = queue.config
    if config.temp_disabled or config.temp_max_age < 0 or not config.temp_path:
        return

    root = Path(config.temp_path)
    cutoff = None
    if items is not None:
        targets = [(root / temp_name(item.info), key) for key, item in items]
    else:
        if config.temp_max_age == 0 or not root.is_dir():
            return
        cutoff = time.time() - config.temp_max_age * 86400
        targets = []
        for path in root.glob("*"):
            if marker := read_marker(path):
                targets.append((path, marker["download_id"]))

    if not targets:
        return

    busy = {temp_name(item.info) for _, item in queue.queue.items()}
    busy.update(temp_name(item.info) for item in queue.pool.get_active_downloads().values())
    for path, owner in targets:
        if path.name in busy or (items is None and await queue.done.exists(key=owner)):
            continue
        if owner not in queue.queue:
            await asyncio.to_thread(discard_temp, path, owner, cutoff)


async def cleanup_thumbnails(queue: "DownloadQueue") -> None:
    """
    Remove cached generated thumbnails whose history item no longer exists.

    Args:
        queue: DownloadQueue instance.

    """
    if queue.config.thumb_sidecar:
        return

    cache_root = Path(queue.config.temp_path) / "thumbnails"
    if not cache_root.exists() or not cache_root.is_dir():
        return

    removed = 0
    for thumb in cache_root.glob("*.jpg"):
        if not thumb.is_file():
            continue

        if await queue.done.get_by_id(thumb.stem):
            continue

        try:
            thumb.unlink(missing_ok=True)
            removed += 1
        except OSError as exc:
            LOG.exception(
                "Failed to remove orphaned thumbnail '%s'.",
                thumb,
                extra={"file_path": str(thumb), "exception_type": type(exc).__name__},
            )

    if removed > 0:
        LOG.info("Removed %s orphaned cached thumbnail(s).", removed, extra={"removed_count": removed})
