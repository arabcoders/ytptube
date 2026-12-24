"""Video entry processing."""

import time
from datetime import UTC, datetime, timedelta
from email.utils import formatdate
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

from yt_dlp import YoutubeDL

from app.features.downloads.items import ItemDTO
from app.features.ytdlp.extractor import REEXTRACT_INFO_KEY, needs_reextract
from app.features.ytdlp.utils import get_extras
from app.library.Events import Events
from app.library.logging import get_logger
from app.library.Utils import calc_download_path, merge_dict, str_to_dt

from .core import Download
from .hooks import NestedLogger

if TYPE_CHECKING:
    from app.features.downloads.items import Item

    from .queue_manager import DownloadQueue

LOG = get_logger()
LIGHT_EXTRACT_KEY = "_ytptube_light_extract"
_REDUNDANT_FORMAT_WARNINGS = {"No video formats found!", "Requested format is not available"}
_MISSING_FIELD = "__YTP_PREVIEW_MISSING__"


@cache
def _preview_renderer() -> YoutubeDL:
    return YoutubeDL({"quiet": True, "outtmpl_na_placeholder": _MISSING_FIELD}, auto_init=False)


def _preview_filename(template: str | None, entry: dict) -> str | None:
    # The download generates its own random value.
    if not template or "%(ytp_random:" in template:
        return None

    if not entry.get("ext"):
        template = template.removesuffix(".%(ext)s")

    try:
        name = _preview_renderer().evaluate_outtmpl(template, entry, sanitize=True)
    except (TypeError, ValueError, OverflowError):
        LOG.debug("Could not render the output filename preview.", exc_info=True)
        return None

    if name == "-" or name.endswith(("/", "\\")):
        return None

    filename = Path(name).name
    return filename if filename and _MISSING_FIELD not in filename else None


async def add_video(queue: "DownloadQueue", entry: dict, item: "Item", logs: list[str] | None = None) -> dict[str, Any]:
    """
    Process and add a video entry to the queue.

    Args:
        queue: DownloadQueue instance
        entry: Video entry dict from yt-dlp
        item: Item configuration
        logs: Optional yt-dlp logs

    Returns:
        dict: Status dict with "status" and optional "msg" keys

    """
    if not logs:
        logs: list[str] = []

    options: dict = {}
    error: str | None = None
    live_in: str | None = None
    is_premiere: bool = bool(entry.get("is_premiere", False))

    release_in: str | None = None
    if entry.get("release_timestamp"):
        release_in = formatdate(entry.get("release_timestamp"), usegmt=True)
        item.extras["release_in"] = release_in

    # check if the video is live stream.
    if "is_upcoming" == entry.get("live_status"):
        if release_in:
            live_in = release_in
            item.extras["live_in"] = live_in
        else:
            error = f"No start time is set for {'premiere' if is_premiere else 'live stream'}."
    else:
        error = entry.get("msg")

    entry_url = entry.get("webpage_url") or entry.get("url")
    LOG.debug(
        f"Processing extracted entry '{entry.get('title')}' from '{entry_url}'.",
        extra={
            "download": {
                "item_id": entry.get("id"),
                "title": entry.get("title"),
                "url": entry_url,
                "preset": item.preset,
                "has_cookies": bool(item.cookies),
            }
        },
    )

    try:
        _item: Download = await queue.done.get(key=entry.get("id"), url=entry.get("webpage_url") or entry.get("url"))
        err_msg: str = f"Removing {_item.info.name()} from history list."
        LOG.warning(err_msg)
        await queue.clear([_item.info._id], remove_file=False)
    except KeyError:
        pass

    try:
        _item: Download = await queue.queue.get(
            key=str(entry.get("id")), url=str(entry.get("webpage_url") or entry.get("url"))
        )
        err_msg: str = f"Item {_item.info.name()} is already in download queue."
        LOG.info(err_msg)
        return {"status": "error", "msg": err_msg, "hidden": True}
    except KeyError:
        pass

    live_status: list = ["is_live", "is_upcoming"]
    is_live = bool(entry.get("is_live") or live_in or entry.get("live_status") in live_status)

    try:
        download_dir: str = calc_download_path(base_path=queue.config.download_path, folder=item.folder)
    except Exception as e:
        LOG.exception(
            f"Failed to resolve download path for '{item.url}' in folder '{item.folder}'.",
            extra={
                "download": {
                    "url": item.url,
                    "folder": item.folder,
                    "preset": item.preset,
                    "exception_type": type(e).__name__,
                }
            },
        )
        return {"status": "error", "msg": str(e)}

    for field in ("uploader", "channel", "thumbnail"):
        if entry.get(field):
            item.extras[field] = entry.get(field)

    for key in entry:
        if isinstance(key, str) and key.startswith("playlist") and entry.get(key):
            item.extras[key] = entry.get(key)

    item.extras["duration"] = entry.get("duration", item.extras.get("duration"))

    if not item.extras.get("live_in") and live_in:
        item.extras["live_in"] = live_in

    if not item.extras.get("is_premiere") and is_premiere:
        item.extras["is_premiere"] = is_premiere

    dl = ItemDTO(
        id=str(entry.get("id")),
        title=str(entry.get("title")),
        description=str(entry.get("description", "")),
        url=str(entry.get("webpage_url") or entry.get("url")),
        preset=item.preset,
        folder=item.folder,
        download_dir=download_dir,
        temp_dir=queue.config.temp_path,
        cookies=item.cookies,
        template=item.template or queue.config.output_template,
        template_chapter=queue.config.output_template_chapter,
        datetime=formatdate(time.time()),
        error=error,
        is_live=is_live,
        live_in=live_in or item.extras.get("live_in", None),
        options=options,
        cli=item.cli,
        _retry=item._retry,
        auto_start=item.auto_start,
        force_start=item.force_start,
        extras=merge_dict(item.extras, get_extras(entry)),
    )

    try:
        dl.filename_preview = _preview_filename(dl._retry.get("template") or dl.template, {**dl.extras, **entry})
        _reextract: bool = bool(
            entry.get("_type") == "url_transparent"
            or entry.get(REEXTRACT_INFO_KEY)
            or entry.get(LIGHT_EXTRACT_KEY)
            or needs_reextract(entry)
        )
        dlInfo: Download = Download(info=dl, info_dict=entry if item.auto_start and not _reextract else None, logs=logs)
        nEvent: str | None = None
        nTitle: str | None = None
        nMessage: str | None = None
        nStore: str = "queue"
        hasFormats: bool = _reextract or bool(entry.get("formats") or entry.get("url"))
        ytdlp_logger = NestedLogger(LOG, logs)
        warning_text = ytdlp_logger.failure_message(filter_out=_REDUNDANT_FORMAT_WARNINGS)

        if "is_upcoming" == entry.get("live_status"):
            nEvent = Events.ITEM_MOVED
            nStore = "history"
            nTitle = "Upcoming Premiere" if is_premiere else "Upcoming Live Stream"
            nMessage = f"{'Premiere video' if is_premiere else 'Stream'} '{dlInfo.info.title}' is not available yet."

            dlInfo.info.status = "not_live"
            dlInfo.info.msg = ytdlp_logger.failure_message(
                nMessage.replace(f" '{dlInfo.info.title}'", ""), filter_out=_REDUNDANT_FORMAT_WARNINGS
            )
            queue._notify.emit(
                Events.LOG_INFO,
                data={"preset": dlInfo.info.preset, "lowPriority": True},
                title=nTitle,
                message=ytdlp_logger.failure_message(nMessage, filter_out=_REDUNDANT_FORMAT_WARNINGS),
            )

            itemDownload: Download = await queue.done.put(dlInfo)
        elif not hasFormats:
            ava: str = entry.get("availability", "public")
            nTitle = "Download Error"
            nMessage: str = f"No formats for '{dl.title}'."
            nEvent = Events.ITEM_MOVED
            nStore = "history"

            if ava and ava not in ("public",):
                nMessage += f" Availability is set for '{ava}'."

            dlInfo.info.error = ytdlp_logger.failure_message(
                nMessage.replace(f" for '{dl.title}'.", "."), filter_out=_REDUNDANT_FORMAT_WARNINGS
            )
            dlInfo.info.status = "error"
            itemDownload = await queue.done.put(dlInfo)

            queue._notify.emit(
                Events.LOG_WARNING,
                data={"preset": dlInfo.info.preset, "logs": warning_text},
                title=nTitle,
                message=ytdlp_logger.failure_message(nMessage, filter_out=_REDUNDANT_FORMAT_WARNINGS),
            )
        elif is_premiere and queue.config.prevent_live_premiere:
            nStore = "history"
            nTitle = "Premiere Video"
            dlInfo.info.error = "Premiering right now."

            _requeue = True
            if release_in:
                try:
                    starts_in: datetime = str_to_dt(release_in)
                    starts_in: datetime = (
                        starts_in.replace(tzinfo=UTC) if starts_in.tzinfo is None else starts_in.astimezone(UTC)
                    )
                    buffer_time = queue.config.live_premiere_buffer if queue.config.live_premiere_buffer >= 0 else 5
                    starts_in = starts_in + timedelta(minutes=buffer_time, seconds=dl.extras.get("duration", 0))
                    dlInfo.info.error += f" Download will start at {starts_in.astimezone().isoformat()}."
                    _requeue = False
                except Exception as e:
                    LOG.error(
                        "Failed to parse live start date '%s' for '%s'.",
                        release_in,
                        dlInfo.info.title,
                        extra={
                            "download": {
                                "download_id": dlInfo.id,
                                "item_id": dlInfo.info.id,
                                "title": dlInfo.info.title,
                                "url": dlInfo.info.url,
                                "live_in": release_in,
                                "exception_type": type(e).__name__,
                            }
                        },
                    )
                    dlInfo.info.error += f" Failed to parse live_in date '{release_in}'."
            else:
                dlInfo.info.error += f" Delaying download by '{300 + dl.extras.get('duration', 0)}' seconds."

            nMessage = f"'{dlInfo.info.title}': '{dlInfo.info.error.strip()}'."

            if _requeue:
                nEvent = Events.ITEM_ADDED
                itemDownload = await queue.queue.put(dlInfo)
                if item.auto_start:
                    queue.pool.trigger_download()
            else:
                dlInfo.info.status = "not_live"
                itemDownload = await queue.done.put(dlInfo)
                nStore = "history"
                nEvent = Events.ITEM_MOVED
                nTitle = "Premiering right now"
                queue._notify.emit(Events.LOG_INFO, data={"preset": dlInfo.info.preset}, title=nTitle, message=nMessage)
        else:
            nEvent = Events.ITEM_ADDED
            nTitle = "Item Added"
            nMessage = f"Item '{dlInfo.info.title}' has been added to the download queue."
            itemDownload = await queue.queue.put(dlInfo)
            if item.auto_start:
                queue.pool.trigger_download()
            else:
                LOG.debug(
                    "Download '%s' was queued without auto-start.",
                    itemDownload.info.title,
                    extra={
                        "download": {
                            "download_id": itemDownload.id,
                            "item_id": itemDownload.info.id,
                            "title": itemDownload.info.title,
                            "url": itemDownload.info.url,
                            "preset": itemDownload.info.preset,
                            "auto_start": itemDownload.info.auto_start,
                        }
                    },
                )

        queue._notify.emit(
            nEvent,
            data={"to": nStore, "preset": itemDownload.info.preset, "item": itemDownload.info}
            if Events.ITEM_MOVED == nEvent
            else itemDownload.info,
            title=nTitle,
            message=nMessage,
        )

        return {"status": "ok"}
    except Exception as e:
        LOG.exception(
            f"Failed to queue extracted item '{dl.title}' from '{dl.url}'.",
            extra={
                "download": {
                    "item_id": dl.id,
                    "title": dl.title,
                    "url": dl.url,
                    "path": dl.download_dir,
                    "preset": dl.preset,
                    "has_cookies": bool(dl.cookies),
                    "exception_type": type(e).__name__,
                }
            },
        )
        return {"status": "error", "msg": str(e)}
