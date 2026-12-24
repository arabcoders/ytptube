"""Queue monitoring functions."""

import asyncio
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

from app.features.downloads.items import Item, ItemDTO
from app.features.presets.service import Presets
from app.features.retries.service import Retries
from app.library.ag_utils import ag
from app.library.Events import Events
from app.library.logging import get_logger
from app.library.Utils import calc_download_path, dt_delta, str_to_dt

from .item_adder import get_ignored_conditions, ignore_download
from .temp_manager import discard_temp, read_marker, temp_name

if TYPE_CHECKING:
    from .core import Download
    from .queue_manager import DownloadQueue

LOG = get_logger()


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


async def check_retries(queue: "DownloadQueue") -> None:
    if queue.is_paused():
        return
    policy = await Retries.get_instance().policy()
    if not policy.defaults.attempts or not policy.rules:
        return
    async with queue._retry_lock:
        items = await queue.done.get_many_by_status("error")
    for id, item in items:
        if item.info.status != "error" or item.is_live:
            continue

        info = item.info
        decision = policy.for_item(info)
        if decision.status != "eligible" or not decision.rule:
            continue

        metadata = {
            **info.extras,
            "id": info.id,
            "title": info.title,
            "description": info.description,
            "url": info.url,
            "webpage_url": info.url,
            "original_url": info.url,
            "is_live": item.is_live,
        }
        condition = await decision.condition(
            info.get_extractor() or "", info.error or "", metadata, get_ignored_conditions(info.extras)
        )
        async with queue._retry_lock:
            if queue.is_paused():
                return
            # A rejected manual retry can restore the same ID with a new cooldown.
            if await queue.done.get_by_id(id) is not item:
                continue
            try:
                removed = await queue.clear([id], remove_file=False)
            except asyncio.CancelledError:
                await restore_retries(queue, [item])
                raise
            except Exception:
                LOG.exception("Failed to clear retry '%s'.", id, extra={"download_id": id})
                await restore_retries(queue, [item])
                continue
            if removed.get(id) != "ok":
                continue

        info.extras["retry_attempt"] = decision.attempt
        context = {
            "download_id": id,
            "item_id": info.id,
            "retry_attempt": decision.attempt,
            "retry_limit": decision.limit,
            "fresh": decision.fresh,
            "retry_rule_id": decision.rule.id,
            "condition_id": condition.id if condition else None,
        }
        LOG.info(
            "Retrying failed download '%s' (%d/%d)%s.",
            info.title,
            decision.attempt,
            decision.limit,
            " from scratch" if decision.fresh else "",
            extra={"download": context},
        )

        try:
            retry = info.retry_item()
            retry.auto_start = True
            if condition:
                if condition.extras.get("ignore_download"):
                    await ignore_download(queue, retry, metadata, condition)
                    continue
                if (name := condition.extras.get("set_preset")) and (preset := Presets.get_instance().get(name)):
                    retry._retry.update(preset=preset.name, preset_cli=preset.cli, cookies=preset.cookies)
                    if preset.folder:
                        retry._retry["folder"] = preset.folder
                        retry._retry["download_dir"] = calc_download_path(queue.config.download_path, preset.folder)
                    if preset.template:
                        retry._retry["template"] = preset.template
                cookies = condition.extras.get("set_cookies")
                if isinstance(cookies, str) and cookies.strip():
                    retry._retry["cookies"] = cookies
                if condition.cli:
                    retry._retry["cli"] = condition.cli
            if decision.fresh:
                retry._retry["fresh"] = True
            result = await queue.add(item=retry)
            if "ok" == result.get("status"):
                continue
            LOG.error("Failed to requeue download '%s'.", id, extra={"download": context})
        except asyncio.CancelledError:
            await restore_retries(queue, [item])
            raise
        except Exception:
            LOG.exception("Failed to retry download '%s'.", id, extra={"download": context})
        await restore_retries(queue, [item])


async def restore_retries(queue: "DownloadQueue", rejected: list["Download"]) -> None:
    for item in rejected:
        if item.info.status == "error":
            item.info.extras["retry_failed_at"] = time.time()
    for item in await queue.done.restore(rejected):
        queue._notify.emit(
            Events.ITEM_MOVED,
            data={"to": "history", "preset": item.info.preset, "item": item.info},
            title="Download History Update",
            message=f"Restored '{item.info.title}' to history because it could not be queued.",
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
