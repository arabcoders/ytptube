import asyncio
import functools
import glob
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from aiohttp import web

from app.features.downloads.items import Item, ItemDTO
from app.features.downloads.repository import DownloadsRepository
from app.library.config import Config
from app.library.Events import EventBus, Events
from app.library.logging import get_logger
from app.library.Scheduler import Scheduler
from app.library.Services import Services
from app.library.Singleton import Singleton
from app.library.Utils import calc_download_path

from .core import Download
from .item_adder import add as add_impl
from .monitors import check_for_stale, check_live, check_retries, cleanup_temp, cleanup_thumbnails, delete_old_history
from .pool_manager import PoolManager
from .utils import handle_task_exception

if TYPE_CHECKING:
    from app.features.downloads.store import StoreType

LOG = get_logger()


class DownloadQueue(metaclass=Singleton):
    def __init__(self, config: Config | None = None):
        # Imported here to avoid circular import with DataStore
        from app.features.downloads.store import DataStore, StoreType

        self.config: Config = config or Config.get_instance()
        self._notify: EventBus = EventBus.get_instance()
        repository = DownloadsRepository.get_instance()
        self.done = DataStore(type=StoreType.HISTORY, connection=repository)
        self.queue = DataStore(type=StoreType.QUEUE, connection=repository)
        self.pool = PoolManager(queue=self, config=self.config)
        self._retry_lock = asyncio.Lock()
        self._retry_limit = asyncio.Semaphore(max(1, self.config.extract_info_concurrency))

    @staticmethod
    def get_instance(config: Config | None = None) -> "DownloadQueue":
        return DownloadQueue(config=config)

    def attach(self, _: web.Application) -> None:
        Services.get_instance().add("queue", self)

        async def event_handler(_, __):
            await self.initialize()

        self._notify.subscribe(Events.STARTED, event_handler, f"{DownloadQueue.__name__}.initialize")

        Scheduler.get_instance().add(
            timer="* * * * *",
            func=functools.partial(check_for_stale, self),
            id=check_for_stale.__name__,
        )

        Scheduler.get_instance().add(
            timer="* * * * *",
            func=functools.partial(check_live, self),
            id=check_live.__name__,
        )

        if self.config.retry > 0:
            Scheduler.get_instance().add(
                timer="* * * * *",
                func=functools.partial(check_retries, self),
                id=check_retries.__name__,
            )

        Scheduler.get_instance().add(
            timer="10 */1 * * *",
            func=functools.partial(cleanup_thumbnails, self),
            id=cleanup_thumbnails.__name__,
        )

        if self.config.auto_clear_history_days > 0:
            Scheduler.get_instance().add(
                timer="8 */1 * * *",
                func=functools.partial(delete_old_history, self),
                id=delete_old_history.__name__,
            )

        # app.on_shutdown.append(self.on_shutdown)

    async def test(self) -> bool:
        await self.done.test()
        return True

    async def initialize(self) -> None:
        await self.queue.load()
        LOG.info(
            f"Using '{self.config.max_workers}' workers for downloading and '{self.config.max_workers_per_extractor}' per extractor."
        )
        await self.pool.start_pool()

        if self.config.temp_max_age > 0 and not self.config.temp_disabled:
            await cleanup_temp(self)
            Scheduler.get_instance().add(
                timer="30 3 * * *",
                func=functools.partial(cleanup_temp, self),
                id=cleanup_temp.__name__,
            )

    async def start_items(self, ids: list[str]) -> dict[str, str]:
        """
        Returns:
            dict[str, str]: Dictionary of per-ID results and overall status.

        """
        status: dict[str, str] = {"status": "ok"}
        started = False

        for item_id in ids:
            try:
                item: Download = await self.queue.get(key=item_id)
            except KeyError as e:
                status[item_id] = f"not found: {e!s}"
                status["status"] = "error"
                LOG.warning(
                    "Start requested for missing queued download '%s'.", item_id, extra={"download_id": item_id}
                )
                continue

            if item.info.auto_start:
                status[item_id] = "already started"
                continue

            item.info.auto_start = True
            updated: Download = await self.queue.put(item)
            self._notify.emit(Events.ITEM_UPDATED, data=updated.info)
            self._notify.emit(
                Events.ITEM_RESUMED,
                data=item.info,
                title="Download Resumed",
                message=f"Download '{item.info.title}' has been resumed.",
            )
            status[item_id] = "started"
            started = True

        if started:
            self.pool.trigger_download()

        return status

    async def retry(self, ids: list[str] | None = None, status: str | None = None) -> int:
        async with self._retry_lock:
            items = await (
                self.done.get_many_by_ids(ids, persisted=True) if ids else self.done.get_many_by_status(status or "")
            )
            if not items:
                return 0

            keys = [key for key, _ in items]
            refs = [{"id": key, "title": item.info.title, "url": item.info.url} for key, item in items]
            self._notify.emit(
                Events.LOG_INFO,
                data={"items": refs},
                title="History Retry Started",
                message=f"Retrying {len(items)} history item{'s' if len(items) != 1 else ''}.",
            )
            LOG.info("Retrying %d history item(s).", len(items), extra={"items": refs})

            deleted = await self.done.bulk_delete(keys)
            if deleted < 1:
                return 0

            self._notify.emit(
                Events.ITEM_BULK_DELETED,
                data={"count": deleted, "ids": keys},
                title="History Retry Started",
                message=f"Removed {deleted} item{'s' if deleted != 1 else ''} from history for retry.",
            )
            task = asyncio.create_task(self._finish_retry(items), name="retry_history")
            task.add_done_callback(lambda done: handle_task_exception(done, LOG))
            return deleted

    async def _finish_retry(self, items: list[tuple[str, Download]]) -> None:
        async def add(item: Download) -> dict[str, str]:
            async with self._retry_limit:
                return await self.add(
                    Item(
                        url=item.info.url,
                        preset=item.info.preset,
                        folder=item.info.folder,
                        cookies=item.info.cookies or "",
                        template=item.info.template or "",
                        cli=item.info.cli or "",
                        extras={k: v for k, v in item.info.extras.items() if k != "retry_failed_at"},
                        auto_start=item.info.auto_start,
                    )
                )

        results = await asyncio.gather(
            *(add(item) for _, item in items),
            return_exceptions=True,
        )
        rejected = []
        for (key, item), result in zip(items, results, strict=True):
            if isinstance(result, dict) and result.get("status") == "ok":
                continue

            if isinstance(result, BaseException):
                LOG.error("Failed to requeue history download '%s'.", key, exc_info=result, extra={"download_id": key})
            if isinstance(result, dict) and (msg := result.get("msg")):
                item.info.error = msg
            rejected.append(item)

        if rejected:
            for item in await self.done.restore(rejected):
                self._notify.emit(
                    Events.ITEM_MOVED,
                    data={"to": "history", "preset": item.info.preset, "item": item.info},
                    title="Download History Update",
                    message=f"Restored '{item.info.title}' to history because it could not be queued.",
                )

        failed = len(rejected)
        ok = len(items) - failed
        self._notify.emit(
            Events.LOG_SUCCESS if failed == 0 else Events.LOG_ERROR,
            data={"status": "ok" if failed == 0 else "error", "succeeded": ok, "failed": failed},
            title="History Retry Finished",
            message=f"Retried {ok} of {len(items)} history item{'s' if len(items) != 1 else ''}.",
        )

    async def force_start_items(self, ids: list[str]) -> dict[str, str]:
        status: dict[str, str] = {"status": "ok"}
        started = False

        for item_id in ids:
            try:
                item: Download = await self.queue.get(key=item_id)
            except KeyError as e:
                status[item_id] = f"not found: {e!s}"
                status["status"] = "error"
                continue

            if item.started() or item.is_cancelled():
                status[item_id] = "already started"
                continue

            item.info.auto_start = True
            item.info.force_start = True
            updated: Download = await self.queue.put(item)
            self._notify.emit(Events.ITEM_UPDATED, data=updated.info)
            status[item_id] = "started"
            started = True

        if started:
            self.pool.trigger_download()

        return status

    async def position_items(self, ids: list[str], position: str) -> dict[str, str]:
        status: dict[str, str] = {"status": "ok"}
        promotable: list[str] = []

        for item_id in ids:
            try:
                item: Download = await self.queue.get(key=item_id)
            except KeyError as e:
                status[item_id] = f"not found: {e!s}"
                status["status"] = "error"
                continue

            if item.started():
                status[item_id] = "already started"
                continue

            if item.is_cancelled():
                status[item_id] = "cancelled"
                continue

            promotable.append(item_id)

        positioned: list[str] = await self.queue.position(promotable, position)
        for item_id in positioned:
            status[item_id] = "moved_front" if position == "front" else "moved_back"

        if positioned:
            for item_id in positioned:
                item = await self.queue.get(key=item_id)
                self._notify.emit(Events.ITEM_UPDATED, data=item.info)
            self._notify.emit(
                Events.QUEUE_REORDERED,
                data={"ids": positioned, "order": [item_id for item_id, _ in self.queue.items()]},
                title="Queue Reordered",
                message="The download queue order has been updated.",
            )
            self.pool.trigger_download()

        return status

    async def pause_items(self, ids: list[str]) -> dict[str, str]:
        """
        Returns:
            dict[str, str]: Dictionary of per-ID results and overall status.

        """
        status: dict[str, str] = {"status": "ok"}

        for item_id in ids:
            try:
                item: Download = await self.queue.get(key=item_id)
            except KeyError as e:
                status[item_id] = f"not found: {e!s}"
                status["status"] = "error"
                LOG.warning(
                    "Pause requested for missing queued download '%s'.", item_id, extra={"download_id": item_id}
                )
                continue

            if item.started() or item.is_cancelled():
                status[item_id] = "already started"
                continue

            if item.info.auto_start is False:
                status[item_id] = "not started"
                continue

            item.info.auto_start = False
            updated: Download = await self.queue.put(item)
            self._notify.emit(Events.ITEM_UPDATED, data=updated.info)
            self._notify.emit(
                Events.ITEM_PAUSED,
                data=item.info,
                title="Download Paused",
                message=f"Download '{item.info.title}' has been paused.",
            )
            status[item_id] = "paused"

        return status

    async def requeue_paused(self, id: str) -> Literal["requeued", "stopping"] | None:
        if (item := await self.queue.get_by_id(id)) is None:
            return None

        if self.pool.requeue_active(id):
            return "stopping"

        item.info.auto_start = False
        item.info.force_start = False
        await self.position_items([id], "back")
        return "requeued"

    async def finish_requeue(self, item: Download, *, keep_history: bool = False) -> None:
        info = replace(
            item.info,
            auto_start=False,
            force_start=False,
            status=None,
            error=None,
            file_size=None,
            sidecar={},
            download_skipped=False,
            tmpfilename=None,
            filename=None,
            total_bytes=None,
            total_bytes_estimate=None,
            downloaded_bytes=None,
            msg=None,
            percent=None,
            speed=None,
            eta=None,
            postprocessor=None,
        )
        if not keep_history:
            info._id = item.info._id

        updated = await self.queue.put(Download(info=info))
        if keep_history:
            self._notify.emit(Events.ITEM_ADDED, data=updated.info)
        await self.position_items([info._id], "back")

    def pause(self, shutdown: bool = False) -> bool:
        if not self.pool.is_paused():
            self.pool.pause()
            if not shutdown:
                paused_at = datetime.now(tz=UTC).isoformat()
                LOG.warning("Paused the download queue.", extra={"paused_at": paused_at})
            return True

        return False

    def resume(self) -> bool:
        if self.pool.is_paused():
            self.pool.resume()
            resumed_at = datetime.now(tz=UTC).isoformat()
            LOG.warning("Resumed the download queue.", extra={"resumed_at": resumed_at})
            return True

        return False

    def is_paused(self) -> bool:
        return self.pool.is_paused()

    async def on_shutdown(self, _: web.Application):
        await self.pool.shutdown()

    async def add(self, item: Item, already: set | None = None, entry: dict | None = None) -> dict[str, str]:
        """
        Add an item to the download queue.

        Args:
            item: Item to be added to the queue
            already: Set of already downloaded items
            entry: Entry associated with the item (if already extracted)

        Returns:
            dict[str, str]: Status dict with "status" and optional "msg" keys

        """
        source: str = str(item.extras.get("source_handler", "")).casefold()
        task_source: bool = source == "web" and item.extras.get("source_id") is not None
        task_data = {
            "task_id": item.extras.get("source_id"),
            "task_name": item.extras.get("source_name"),
            "preset": item.preset,
        }
        try:
            result = await add_impl(queue=self, item=item, already=already, entry=entry)
        except Exception as exc:
            if task_source and already is None:
                self._notify.emit(
                    Events.TASK_ERROR,
                    data={**task_data, "error": str(exc)},
                    title=f"Task '{task_data['task_name']}' failed",
                    message=f"Task '{task_data['task_name']}' failed while dispatching items.",
                )
            raise

        if task_source and already is None:
            event = Events.TASK_ERROR if result.get("status") == "error" else Events.TASK_FINISHED
            self._notify.emit(
                event,
                data={**task_data, **result},
                title=f"Task '{task_data['task_name']}' {'failed' if event == Events.TASK_ERROR else 'finished'}",
                message=f"Task '{task_data['task_name']}' {'failed' if event == Events.TASK_ERROR else 'finished'} dispatching items.",
            )

        if result.get("status") == "error" and not result.get("hidden"):
            self._notify.emit(
                Events.LOG_ERROR,
                data={"preset": item.preset},
                title="Download Error",
                message=result.get("msg", "Unknown error"),
            )

        return result

    async def cancel(self, ids: list[str]) -> dict[str, str]:
        """
        Returns:
            dict: The status of the operation.

        """
        status: dict[str, str] = {}

        for id in ids:
            if self.pool.is_requeueing(id):
                status[id] = "requeueing"
                continue

            try:
                item = await self.queue.get(key=id)
            except KeyError as e:
                status[id] = str(e)
                status["status"] = "error"
                LOG.warning("Cancel requested for missing queued download '%s'.", id, extra={"download_id": id})
                continue

            if item.running():
                LOG.debug(
                    "Cancelling running download '%s'.",
                    item.info.title,
                    extra={
                        "download": {
                            "download_id": id,
                            "item_id": item.info.id,
                            "title": item.info.title,
                            "url": item.info.url,
                        }
                    },
                )
                item.cancel()
                LOG.info(
                    "Cancelled running download '%s'.",
                    item.info.title,
                    extra={
                        "download": {
                            "download_id": id,
                            "item_id": item.info.id,
                            "title": item.info.title,
                            "url": item.info.url,
                        }
                    },
                )
                if not item.is_live:
                    await item.close()
            else:
                await item.close()
                LOG.debug(
                    "Removing cancelled download '%s' from queue.",
                    item.info.title,
                    extra={
                        "download": {
                            "download_id": id,
                            "item_id": item.info.id,
                            "title": item.info.title,
                            "url": item.info.url,
                        }
                    },
                )
                await self.queue.delete(id)
                self._notify.emit(
                    Events.ITEM_CANCELLED,
                    data=item.info,
                    title="Download Cancelled",
                    message=f"Download '{item.info.title}' has been cancelled.",
                )
                item.info.status = "cancelled"
                await self.done.put(item)
                self._notify.emit(
                    Events.ITEM_MOVED,
                    data={"from": "queue", "to": "history", "preset": item.info.preset, "item": item.info},
                    title="Download Cancelled",
                    message=f"Download '{item.info.title}' has been cancelled.",
                )
                LOG.info(
                    "Moved cancelled download '%s' from queue to history.",
                    item.info.title,
                    extra={
                        "download": {
                            "download_id": id,
                            "item_id": item.info.id,
                            "title": item.info.title,
                            "url": item.info.url,
                            "status": item.info.status,
                        }
                    },
                )

            status[id] = "ok"

        return status

    async def clear(self, ids: list[str], remove_file: bool = False, *, discard_temp: bool = False) -> dict[str, str]:
        """
        Returns:
            dict: The status of the operation.

        """
        status: dict[str, str] = {}
        deleted: list[tuple[str, Download]] = []

        for id in ids:
            try:
                item: Download = await self.done.get(key=id)
            except KeyError as e:
                status[id] = str(e)
                status["status"] = "error"
                LOG.warning("Delete requested for missing history download '%s'.", id, extra={"download_id": id})
                continue

            removed_files = 0
            filename: str = ""

            if self.config.remove_files is not True:
                remove_file = False

            LOG.debug(
                "Clearing history download '%s'.",
                item.info.title,
                extra={
                    "download": {
                        "download_id": id,
                        "item_id": item.info.id,
                        "title": item.info.title,
                        "status": item.info.status,
                        "remove_file": remove_file,
                    }
                },
            )

            if remove_file and "finished" == item.info.status and item.info.filename:
                filename = str(item.info.filename)
                if item.info.folder:
                    filename = f"{item.info.folder}/{item.info.filename}"

                try:
                    rf = Path(
                        calc_download_path(
                            base_path=Path(self.config.download_path),
                            folder=filename,
                            create_path=False,
                        )
                    )
                    if rf.is_file() and rf.exists():
                        if rf.stem and rf.suffix:
                            for f in rf.parent.glob(f"{glob.escape(rf.stem)}.*"):
                                if f.is_file() and f.exists() and not f.name.startswith("."):
                                    removed_files += 1
                                    LOG.debug(
                                        "Removing local file '%s' for '%s'.",
                                        f.name,
                                        item.info.title,
                                        extra={
                                            "download": {
                                                "download_id": id,
                                                "item_id": item.info.id,
                                                "title": item.info.title,
                                                "filename": f.name,
                                            }
                                        },
                                    )
                                    f.unlink(missing_ok=True)
                        else:
                            LOG.debug(
                                "Removing local file '%s' for '%s'.",
                                rf.name,
                                item.info.title,
                                extra={
                                    "download": {
                                        "download_id": id,
                                        "item_id": item.info.id,
                                        "title": item.info.title,
                                        "filename": rf.name,
                                    }
                                },
                            )
                            rf.unlink(missing_ok=True)
                            removed_files += 1
                    else:
                        LOG.warning(
                            "Could not remove local file '%s' for '%s' because it was not found.",
                            filename,
                            item.info.title,
                            extra={
                                "download": {
                                    "download_id": id,
                                    "item_id": item.info.id,
                                    "title": item.info.title,
                                    "filename": filename,
                                }
                            },
                        )
                except Exception as e:
                    LOG.exception(
                        "Failed to remove local file '%s' for '%s'.",
                        filename,
                        item.info.title,
                        extra={
                            "download": {
                                "download_id": id,
                                "item_id": item.info.id,
                                "title": item.info.title,
                                "filename": filename,
                                "remove_file": remove_file,
                                "exception_type": type(e).__name__,
                            }
                        },
                    )

            await self.done.delete(id)
            deleted.append((id, item))

            _status: str = "Removed" if removed_files > 0 else "Cleared"
            self._notify.emit(
                Events.ITEM_DELETED,
                data=item.info,
                title=f"Download {_status}",
                message=f"{_status} '{item.info.title}' from history.",
            )

            LOG.info(
                "Deleted completed download '%s' from history%s.",
                item.info.title,
                f" and removed {removed_files} local file(s)" if removed_files > 0 else "",
                extra={
                    "download": {
                        "download_id": id,
                        "item_id": item.info.id,
                        "title": item.info.title,
                        "removed_files": removed_files,
                    }
                },
            )
            status[id] = "ok"

        if deleted:
            await self.done.flush()
            if discard_temp:
                await cleanup_temp(self, deleted)

        return status

    async def clear_bulk(self, ids: list[str], remove_file: bool = False) -> dict[str, int | str]:
        if not ids:
            return {"deleted": 0}

        items: list[tuple[str, Download]] = await self.done.get_many_by_ids(ids)
        if not items:
            return {"deleted": 0}

        remove_file = False if self.config.remove_files is not True else remove_file

        removed_files = 0
        deleted_ids: list[str] = []
        item_summaries: list[dict] = []

        for item_id, item in items:
            filename: str = ""

            LOG.debug(
                "Clearing history download '%s'.",
                item.info.title,
                extra={
                    "download": {
                        "download_id": item_id,
                        "item_id": item.info.id,
                        "title": item.info.title,
                        "status": item.info.status,
                        "remove_file": remove_file,
                        "preset": item.info.preset,
                        "path": str(p) if (p := item.info.get_file()) else None,
                    }
                },
            )

            if remove_file and "finished" == item.info.status and item.info.filename:
                filename = str(item.info.filename)
                if item.info.folder:
                    filename = f"{item.info.folder}/{item.info.filename}"

                try:
                    rf = Path(
                        calc_download_path(
                            base_path=Path(self.config.download_path),
                            folder=filename,
                            create_path=False,
                        )
                    )
                    if rf.is_file() and rf.exists():
                        if rf.stem and rf.suffix:
                            for file_ref in rf.parent.glob(f"{glob.escape(rf.stem)}.*"):
                                if file_ref.is_file() and file_ref.exists() and not file_ref.name.startswith("."):
                                    removed_files += 1
                                    LOG.debug(
                                        "Removing local file '%s' for '%s'.",
                                        file_ref.name,
                                        item.info.title,
                                        extra={
                                            "download": {
                                                "download_id": item_id,
                                                "item_id": item.info.id,
                                                "title": item.info.title,
                                                "preset": item.info.preset,
                                                "filename": file_ref.name,
                                                "path": str(file_ref),
                                            }
                                        },
                                    )
                                    file_ref.unlink(missing_ok=True)
                        else:
                            LOG.debug(
                                "Removing local file '%s' for '%s'.",
                                rf.name,
                                item.info.title,
                                extra={
                                    "download": {
                                        "download_id": item_id,
                                        "item_id": item.info.id,
                                        "title": item.info.title,
                                        "filename": rf.name,
                                        "preset": item.info.preset,
                                        "path": str(rf),
                                    }
                                },
                            )
                            rf.unlink(missing_ok=True)
                            removed_files += 1
                    else:
                        LOG.warning(
                            "Could not remove local file '%s' for '%s' because it was not found.",
                            filename,
                            item.info.title,
                            extra={
                                "download": {
                                    "download_id": item_id,
                                    "item_id": item.info.id,
                                    "title": item.info.title,
                                    "filename": filename,
                                    "preset": item.info.preset,
                                    "path": str(rf),
                                }
                            },
                        )
                except Exception as e:
                    LOG.exception(
                        "Failed to remove local file '%s' for '%s'.",
                        filename,
                        item.info.title,
                        extra={
                            "download": {
                                "download_id": item_id,
                                "item_id": item.info.id,
                                "title": item.info.title,
                                "filename": filename,
                                "preset": item.info.preset,
                                "remove_file": remove_file,
                                "exception_type": type(e).__name__,
                            }
                        },
                    )

            deleted_ids.append(item_id)
            item_summaries.append(
                {
                    "id": item_id,
                    "title": item.info.title,
                    "url": item.info.url,
                    "preset": item.info.preset,
                    "path": str(p) if (p := item.info.get_file()) else None,
                }
            )

        deleted_count: int = await self.done.bulk_delete(deleted_ids)
        if deleted_count < 1:
            return {"deleted": 0}

        await cleanup_temp(self, items)

        message: list[str] = [f"Cleared {deleted_count} item{'s' if deleted_count != 1 else ''} from history."]
        if removed_files > 0:
            message.append(f"Also removed {removed_files} local file{'s' if removed_files != 1 else ''}.")

        self._notify.emit(
            Events.ITEM_BULK_DELETED,
            data={"count": deleted_count, "removed_files": removed_files, "items": item_summaries},
            title="History Cleared",
            message=" ".join(message),
        )

        LOG.info(
            "Cleared %d history item(s).",
            deleted_count,
            extra={"deleted_count": deleted_count, "removed_files": removed_files, "items": item_summaries},
        )

        return {"deleted": deleted_count}

    async def clear_by_status(self, status_filter: str, remove_file: bool = False) -> dict[str, int | str]:
        if not (items := await self.done.get_many_by_status(status_filter)):
            return {"deleted": 0}

        remove_file = False if self.config.remove_files is not True else remove_file

        if remove_file:
            return await self.clear_bulk([item_id for item_id, _ in items], remove_file=remove_file)

        if deleted_count := await self.done.bulk_delete_by_status(status_filter):
            await cleanup_temp(self, items)

        item_summaries: list[dict[str, str | None]] = [
            {
                "id": item_id,
                "title": dto.info.title,
                "url": dto.info.url,
                "preset": dto.info.preset,
                "path": str(p) if (p := dto.info.get_file()) else None,
            }
            for item_id, dto in items
        ]

        self._notify.emit(
            Events.ITEM_BULK_DELETED,
            data={"count": deleted_count, "status": status_filter, "items": item_summaries},
            title="History Cleared",
            message=f"Cleared {deleted_count} item(s) from history.",
        )

        LOG.info(
            "Cleared %d history item(s) with status '%s'.",
            deleted_count,
            status_filter,
            extra={
                "deleted_count": deleted_count,
                "status_filter": status_filter,
                "items": item_summaries,
            },
        )
        return {"deleted": deleted_count}

    async def get(self, mode: str = "all") -> dict[str, dict[str, ItemDTO]]:
        """
        Get the download queue and the download history.

        Args:
            mode (str): The mode to get the items. Supported modes are 'all', 'queue', 'done'.

        Returns:
            dict: The download queue and the download history.

        """
        items = {"queue": {}, "done": {}}
        active = self.pool.get_active_downloads()

        if mode in ("all", "queue"):
            for k, v in await self.queue.saved_items():
                items["queue"][k] = active[k].info if k in active else v

        if mode in ("all", "done"):
            for k, v in await self.done.saved_items():
                items["done"][k] = v

        if mode in ("all", "queue"):
            for k, v in self.queue.items():
                if k not in items["queue"]:
                    items["queue"][k] = active[k].info if k in active else v

        if mode in ("all", "done"):
            for k, v in self.done.items():
                if k in items["done"]:
                    continue

                items["done"][k] = v.info

        return items

    def live_queue(self, limit: int = 0) -> dict[str, int | dict[str, ItemDTO]]:
        limit = max(0, int(limit or 0))
        items: dict[str, ItemDTO] = {}
        active = self.pool.get_active_downloads()

        for key, download in active.items():
            if key in self.queue:
                items[key] = download.info

        for key, download in self.queue.items():
            if limit > 0 and len(items) >= limit:
                break

            if key in items:
                continue

            items[key] = active[key].info if key in active else download.info

        return {
            "queue": items,
            "queue_count": len(self.queue),
            "queue_loaded": len(items),
            "queue_limit": limit,
        }

    async def get_item(self, **kwargs) -> tuple["StoreType", Download] | tuple[None, None]:
        """
        Get a specific item from the download queue or history.

        Args:
            **kwargs: The key-value pair to search for. Supported keys are 'id', 'url'.

        Returns:
            tuple[StoreType, Download] | tuple[None, None]: The requested item if found, otherwise None.

        """
        from app.features.downloads.store import StoreType

        if item := await self.queue.get_item(**kwargs):
            return (StoreType.QUEUE, item)

        if item := await self.done.get_item(**kwargs):
            return (StoreType.HISTORY, item)

        return (None, None)
