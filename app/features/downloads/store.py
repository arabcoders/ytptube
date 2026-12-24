import time
from collections import OrderedDict
from collections.abc import Iterable
from email.utils import parsedate_to_datetime
from enum import Enum
from pathlib import Path

from app.features.downloads.items import ItemDTO
from app.features.downloads.repository import DownloadsRepository
from app.features.downloads.runtime.core import Download
from app.features.downloads.runtime.utils import safe_relative_path
from app.library.Events import EventBus, Events
from app.library.logging import get_logger
from app.library.operations import matches_condition
from app.library.Utils import calc_download_path, get_file_sidecar

LOG = get_logger()


class StoreType(str, Enum):
    HISTORY = "done"
    QUEUE = "queue"

    @classmethod
    def all(cls) -> list[str]:
        return [member.value for member in cls]

    @classmethod
    def from_value(cls, value: str) -> "StoreType":
        for member in cls:
            if member.value == value:
                return member
        msg = f"Invalid StoreType value: {value}"
        raise ValueError(msg)

    def __str__(self) -> str:  # pragma: no cover
        return self.value


class DataStore:
    def __init__(self, type: StoreType, connection: DownloadsRepository):
        self._type = type
        self._connection: DownloadsRepository = connection
        self._dict: OrderedDict[str, Download] = OrderedDict()

    async def load(self) -> None:
        saved = await self._connection.fetch_saved(str(self._type))
        for key, item in saved:
            self._dict[key] = Download(info=item)

    async def saved_items(self) -> list[tuple[str, ItemDTO]]:
        return await self._connection.fetch_saved(str(self._type))

    async def exists(self, key: str | None = None, url: str | None = None) -> bool:
        if not key and not url:
            msg = "key or url must be provided."
            raise KeyError(msg)

        if key and key in self._dict:
            return True

        if any((key and self._dict[i].info._id == key) or (url and self._dict[i].info.url == url) for i in self._dict):
            return True

        return StoreType.HISTORY == self._type and await self._connection.exists(str(self._type), key=key, url=url)

    async def get(self, key: str | None = None, url: str | None = None) -> Download:
        if not key and not url:
            msg = "key or url must be provided."
            raise KeyError(msg)

        for i in self._dict:
            if (key and self._dict[i].info._id == key) or (url and self._dict[i].info.url == url):
                return self._dict[i]

        if StoreType.HISTORY == self._type and (item := await self._connection.get(str(self._type), key=key, url=url)):
            self._dict[item._id] = Download(info=item)
            return self._dict[item._id]

        msg: str = f"{key=} or {url=} not found."
        raise KeyError(msg)

    async def get_item(self, **kwargs) -> Download | None:
        if not kwargs:
            return None

        for i in self._dict:
            if not self._dict[i].info:
                continue

            info = self._dict[i].info.__dict__

            if any(matches_condition(key, value, info) for key, value in kwargs.items()):
                return self._dict[i]

        if StoreType.HISTORY == self._type and (item := await self._connection.get_item(str(self._type), **kwargs)):
            self._dict[item._id] = Download(info=item)
            return self._dict[item._id]

        return None

    async def get_by_id(self, id: str) -> Download | None:
        val = self._dict.get(id)
        if val or self._type == StoreType.QUEUE:
            return val

        if item := await self._connection.get_by_id(str(self._type), id):
            self._dict[item._id] = Download(info=item)
            return self._dict[id]

        return None

    async def get_by_file(self, file: Path, root: Path) -> list[Download]:
        file, root = file.resolve(), root.resolve()
        parts = file.relative_to(root).parts
        names = {str(file), *(str(Path(*parts[index:])) for index in range(len(parts)))}
        candidates = {key: item for key, item in self._dict.items() if item.info.filename in names}
        if StoreType.HISTORY == self._type:
            await self._connection.flush()
            for key, info in await self._connection.get_by_filenames(str(self._type), names):
                candidates[key] = self._dict.get(key) or Download(info=info)
        matched = []
        for key, item in candidates.items():
            info = item.info
            if not info.filename:
                continue
            filename = Path(info.filename)
            base = Path(info.download_dir) if info.download_dir else root / info.folder
            path = (base / filename).resolve()
            if not path.is_file() and filename.parent != Path("."):
                # Directory-bearing filenames can already be relative to the download root.
                path = (root / filename).resolve()
            if file == path:
                self._dict[key] = item
                matched.append(item)
        return matched

    async def update_file(self, items: Iterable[Download], file: Path, root: Path, notify: EventBus) -> None:
        for item in items:
            base = (
                Path(item.info.download_dir)
                if item.info.download_dir
                else Path(calc_download_path(base_path=root, folder=item.info.folder, create_path=False))
            )
            item.info.filename = safe_relative_path(file, base, root)
            try:
                item.info.sidecar = get_file_sidecar(file)
            except OSError:
                item.info.sidecar = {}
            await self.put(item, no_notify=True)
            notify.emit(Events.ITEM_UPDATED, data=item.info)

    async def get_many_by_ids(self, ids: Iterable[str], *, persisted: bool = False) -> list[tuple[str, Download]]:
        ids_list = list(ids)
        if not ids_list:
            return []

        if persisted and StoreType.HISTORY == self._type:
            await self._connection.flush()
            loaded = await self._connection.get_many_by_ids(str(self._type), dict.fromkeys(ids_list))
            return [(key, Download(info=info)) for key, info in loaded]

        items: list[tuple[str, Download]] = []
        missing_ids: list[str] = []

        for item_id in ids_list:
            cached = self._dict.get(item_id)
            if cached:
                items.append((item_id, cached))
                continue
            missing_ids.append(item_id)

        if StoreType.HISTORY == self._type and missing_ids:
            loaded = await self._connection.get_many_by_ids(str(self._type), missing_ids)
            for item_id, item in loaded:
                self._dict[item_id] = Download(info=item)

        items.extend((item_id, download) for item_id in ids_list if (download := self._dict.get(item_id)))

        seen: set[str] = set()
        ordered: list[tuple[str, Download]] = []
        for item_id, download in items:
            if item_id in seen:
                continue
            seen.add(item_id)
            ordered.append((item_id, download))
        return ordered

    async def get_many_by_status(self, status_filter: str) -> list[tuple[str, Download]]:
        if StoreType.HISTORY != self._type:
            return []

        items = await self._connection.get_many_by_status(str(self._type), status_filter)
        downloads: list[tuple[str, Download]] = []
        for item_id, item in items:
            self._dict[item_id] = Download(info=item)
            downloads.append((item_id, self._dict[item_id]))
        return downloads

    def items(self):
        return self._dict.items()

    def __contains__(self, key: str) -> bool:
        return key in self._dict

    def __len__(self) -> int:
        return len(self._dict)

    async def put(self, value: Download, no_notify: bool = False) -> Download:
        _ = no_notify
        if self._type == StoreType.HISTORY:
            info = value.info
            if info._retry:
                if info.status == "finished" and "folder" in info._retry:
                    info.folder = info._retry["folder"]
                    info.download_dir = value.download_dir
                info._retry = {}
                if info.status not in ("finished", "skip"):
                    info._archive_file = None
                    info.get_archive_file()
                    info.archive_status()
            if info.status == "error":
                info.extras.setdefault("retry_failed_at", time.time())
        self._dict[value.info._id] = value
        await self._connection.enqueue_upsert(str(self._type), value.info.to_download_model(str(self._type)))
        return self._dict[value.info._id]

    async def restore(self, values: list[Download]) -> list[Download]:
        models = []
        for value in values:
            model = value.info.to_download_model(str(self._type))
            model.created_at = parsedate_to_datetime(value.info.datetime)
            models.append(model)

        ids = await self._connection.restore(models)
        restored = [value for value in values if value.info._id in ids]
        self._dict.update((value.info._id, value) for value in restored)
        return restored

    async def delete(self, key: str) -> None:
        self._dict.pop(key, None)
        await self._connection.enqueue_delete(str(self._type), key)

    async def position(self, ids: list[str], position: str) -> list[str]:
        """Move selected queue items to the front or back of pending items."""
        if StoreType.QUEUE != self._type or not ids or position not in ("front", "back"):
            return []

        selected = set(ids)
        entries = list(self._dict.items())
        active = [(key, item) for key, item in entries if item.started()]
        pending = [(key, item) for key, item in entries if not item.started()]
        promoted = [(key, item) for key, item in pending if key in selected and not item.is_cancelled()]
        if not promoted:
            return []

        promoted_ids = [key for key, _ in promoted]
        promoted_set = set(promoted_ids)
        remaining = [(key, item) for key, item in pending if key not in promoted_set]
        ordered = active + promoted + remaining if position == "front" else active + remaining + promoted
        self._dict.clear()

        for queue_position, (key, item) in enumerate(ordered):
            self._dict[key] = item
            item.info.queue_position = queue_position
            await self._connection.enqueue_upsert(str(self._type), item.info.to_download_model(str(self._type)))

        return promoted_ids

    def next(self):
        return next(iter(self._dict.items()))

    def empty(self) -> bool:
        return 0 == len(self._dict)

    def has_downloads(self) -> bool:
        return any(self._dict[key].info.auto_start and self._dict[key].started() is False for key in self._dict)

    def get_next_download(self) -> Download | None:
        for key in self._dict:
            ref = self._dict[key]
            if ref.info.auto_start and not ref.started() and not ref.is_cancelled():
                return ref
        return None

    async def get_total_count(self, status_filter: str | None = None, source_id: int | None = None) -> int:
        return await self._connection.count(str(self._type), status_filter=status_filter, source_id=source_id)

    async def get_items_paginated(
        self,
        page: int = 1,
        per_page: int = 50,
        order: str = "DESC",
        status_filter: str | None = None,
        source_id: int | None = None,
    ) -> tuple[list[tuple[str, Download]], int, int, int]:
        if page < 1:
            msg = "page must be >= 1"
            raise ValueError(msg)

        if per_page < 1:
            msg = "per_page must be >= 1"
            raise ValueError(msg)

        order = order.upper()
        if order not in ("ASC", "DESC"):
            msg = f"order must be 'ASC' or 'DESC', got '{order}'"
            raise ValueError(msg)

        await self._connection.flush()
        items, total_items, current_page, total_pages = await self._connection.paginate(
            str(self._type), page, per_page, order, status_filter, source_id
        )

        return [(item_id, Download(info=item)) for item_id, item in items], total_items, current_page, total_pages

    async def bulk_delete(self, ids: Iterable[str]) -> int:
        ids_list = list(ids)
        deleted = await self._connection.bulk_delete(str(self._type), ids_list)
        for _id in ids_list:
            self._dict.pop(_id, None)
        return deleted

    async def bulk_delete_by_status(self, status_filter: str) -> int:
        deleted = await self._connection.bulk_delete_by_status(str(self._type), status_filter)
        if deleted > 0:
            self._drop_cached_by_status(status_filter)
        return deleted

    def _drop_cached_by_status(self, status_filter: str) -> None:
        raw_statuses = [entry.strip() for entry in status_filter.split(",") if entry.strip()]
        if not raw_statuses:
            return

        if all(entry.startswith("!") for entry in raw_statuses):
            excluded = {entry[1:].strip() for entry in raw_statuses if entry[1:].strip()}
            if not excluded:
                return

            for item_id, download in list(self._dict.items()):
                if download.info and download.info.status not in excluded:
                    self._dict.pop(item_id, None)
            return

        included = {entry for entry in raw_statuses if not entry.startswith("!")}
        if not included:
            return

        for item_id, download in list(self._dict.items()):
            if download.info and download.info.status in included:
                self._dict.pop(item_id, None)

    async def test(self) -> bool:
        await self._connection.count(str(self._type))
        return True

    async def flush(self) -> None:
        await self._connection.flush()
