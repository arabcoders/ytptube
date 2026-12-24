from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import pytest

from app.features.downloads.items import ItemDTO
from app.features.downloads.runtime import monitors, queue_manager, temp_manager
from app.features.downloads.runtime.core import Download
from app.features.downloads.runtime.monitors import cleanup_temp
from app.features.downloads.runtime.queue_manager import DownloadQueue
from app.features.downloads.runtime.temp_manager import temp_name
from app.features.downloads.store import DataStore, StoreType
from app.library.config import Config
from app.routes.socket.history import item_delete


@pytest.fixture
def queue(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> DownloadQueue:
    monkeypatch.setattr(monitors, "time", Mock(time=lambda: 200_000))
    queue = object.__new__(DownloadQueue)
    queue.config = Mock(temp_path=str(tmp_path), temp_disabled=False, temp_max_age=1, remove_files=False)
    queue._notify = Mock()
    queue.queue = DataStore(StoreType.QUEUE, AsyncMock())
    queue.pool = Mock(get_active_downloads=Mock(return_value={}))
    queue.done = AsyncMock()
    queue.done.exists.return_value = False
    queue.done.bulk_delete.return_value = 1
    queue.done.bulk_delete_by_status.return_value = 1
    return queue


def partial(root: Path, name: str, *, live: bool = False) -> tuple[Download, Path]:
    info = ItemDTO(
        id=name,
        title="An unfinished recording",
        url=f"https://example.test/{name}?token=secret",
        folder="",
        temp_dir=str(root),
        is_live=live,
        downloaded_bytes=10,
        status="cancelled",
    )
    item = Download(info)
    path = item._temp_manager.create_temp_path()
    assert path
    data = path / "video.part"
    data.write_bytes(b"unfinished")
    for file in (path / "ytptube.json", data, path):
        os.utime(file, (100, 100))
    return item, path


def test_marker_retry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(temp_manager, "time", Mock(time=Mock(side_effect=[100, 200])))
    original, path = partial(tmp_path, "None")
    retry, reused = partial(tmp_path, "None")
    assert reused == path
    marker = (path / "ytptube.json").read_text()
    assert "secret" not in marker
    data = json.loads(marker)
    assert data["download_id"] == retry.info._id != original.info._id
    assert data["title"] == retry.info.title
    assert data["created_at"] == 100


def test_fresh_retry(tmp_path: Path) -> None:
    item, path = partial(tmp_path, "video")
    item.delete_temp(by_pass=True)
    assert not (path / "video.part").exists()
    assert json.loads((path / "ytptube.json").read_text())["download_id"] == item.info._id


def test_fresh_cookies(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    item, path = partial(tmp_path, "video")
    cookies = "# Netscape HTTP Cookie File\n.example.com\tTRUE\t/\tTRUE\t0\tsession\tvalue\n"
    item.info._retry = {"fresh": True, "cookies": cookies}
    item.info_dict = {"id": "video", "url": item.info.url}
    item.download_info_expires = 0
    item.status_queue = Mock()
    item._hook_handlers = Mock()
    files = []

    def worker(params: dict) -> Mock:
        file = Path(params["cookiefile"])
        files.append((file, file.read_text(), (path / "video.part").exists()))
        return Mock(_download_retcode=0)

    monkeypatch.setattr("app.features.downloads.runtime.core.YTDLP", worker)
    monkeypatch.setattr("app.features.downloads.runtime.core.signal.signal", Mock())
    item._download()
    file, content, has_partial = files[0]
    assert content == cookies
    assert not has_partial
    assert not file.exists()


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["socket", "ids", "status"])
@pytest.mark.parametrize(("live", "remove_file"), [(False, False), (True, False), (True, True)])
async def test_history_cleanup(
    queue: DownloadQueue, tmp_path: Path, action: str, *, live: bool, remove_file: bool
) -> None:
    queue.config.temp_max_age = 0
    queue.config.remove_files = remove_file
    item, path = partial(tmp_path, "video", live=live)
    key = item.info._id
    stored = Download(info=item.info)
    queue.done.get = AsyncMock(return_value=stored)
    queue.done.get_many_by_ids = AsyncMock(return_value=[(key, stored)])
    queue.done.get_many_by_status = AsyncMock(return_value=[(key, stored)])
    async with asyncio.timeout(3):
        if action == "socket":
            await item_delete(queue, queue._notify, "sid", {"id": key, "remove_file": remove_file})
        elif action == "ids":
            await queue.clear_bulk([key], remove_file=remove_file)
        else:
            await queue.clear_by_status("cancelled", remove_file=remove_file)
    assert not path.exists()


def test_live_recovery(tmp_path: Path) -> None:
    item, path = partial(tmp_path, "stream", live=True)
    item.delete_temp()
    assert (path / "video.part").read_bytes() == b"unfinished"


@pytest.mark.asyncio
async def test_legacy_reuse(queue: DownloadQueue, tmp_path: Path) -> None:
    info = ItemDTO(id="video", url="https://example.test", title="Video", folder="", temp_dir=str(tmp_path))
    path = tmp_path / temp_name(info)
    path.mkdir()
    data = path / "video.part"
    data.write_bytes(b"old")
    os.utime(data, (100, 100))
    item = Download(info)
    assert item._temp_manager.create_temp_path() == path
    assert not (path / "ytptube.json").exists()
    async with asyncio.timeout(3):
        await cleanup_temp(queue, [(info._id, item)])
        await cleanup_temp(queue)
    assert data.read_bytes() == b"old"


@pytest.mark.asyncio
async def test_startup_pruning(queue: DownloadQueue, tmp_path: Path) -> None:
    queued, reserved = partial(tmp_path, "paused")
    queued.info.auto_start = False
    active, busy = partial(tmp_path, "active")
    owner, saved = partial(tmp_path, "history", live=True)
    repository = AsyncMock()
    repository.exists.side_effect = lambda _, key, url: key == owner.id
    repository.fetch_saved.return_value = [(queued.id, queued.info)]
    queue.done = DataStore(StoreType.HISTORY, repository)
    queue.queue = DataStore(StoreType.QUEUE, repository)
    _, old = partial(tmp_path, "abandoned", live=True)
    _, recent = partial(tmp_path, "recent")
    nested = recent / "parts"
    nested.mkdir()
    data = nested / "fragment"
    data.write_bytes(b"new")
    os.utime(data, (199_999, 199_999))
    os.utime(recent, (100, 100))

    queue.pool.get_active_downloads = Mock(return_value={active.id: active})
    queue.pool.start_pool = AsyncMock()
    with patch.object(queue_manager, "Scheduler") as scheduler:
        async with asyncio.timeout(3):
            await queue.initialize()
            assert not old.exists()
            assert reserved.exists() and busy.exists() and data.exists() and saved.exists()
            os.utime(data, (100, 100))
            await scheduler.get_instance.return_value.add.call_args.kwargs["func"]()
            assert not recent.exists()


@pytest.mark.asyncio
async def test_requeue_keeps_partial(queue: DownloadQueue, tmp_path: Path) -> None:
    item, path = partial(tmp_path, "retry")
    queue.done.get = AsyncMock(return_value=item)
    async with asyncio.timeout(3):
        await queue.clear([item.id], remove_file=False)
    assert (path / "video.part").read_bytes() == b"unfinished"


@pytest.mark.asyncio
async def test_reused_directory(queue: DownloadQueue, tmp_path: Path) -> None:
    old, path = partial(tmp_path, "shared")
    current, _ = partial(tmp_path, "shared")
    async with asyncio.timeout(3):
        await cleanup_temp(queue, [(old.id, old)])
        assert path.exists()
        await queue.queue.put(old)
        await cleanup_temp(queue, [(current.id, current)])
        assert path.exists()


@pytest.mark.asyncio
async def test_untrusted_markers(queue: DownloadQueue, tmp_path: Path) -> None:
    _, invalid = partial(tmp_path, "invalid")
    bad = invalid / "ytptube.json"
    bad.write_text("{")
    os.utime(bad, (100, 100))
    _, link = partial(tmp_path, "symlink")
    target = link.rename(tmp_path / "other")
    link.symlink_to(target, target_is_directory=True)
    _, foreign = partial(tmp_path, "foreign")
    marker = foreign / "ytptube.json"
    original = marker.rename(tmp_path / "external.json")
    marker.symlink_to(original)
    async with asyncio.timeout(3):
        await cleanup_temp(queue)
    assert all((path / "video.part").exists() for path in (invalid, link, foreign))


@pytest.mark.asyncio
@pytest.mark.parametrize(("age", "disabled"), [(-1, False), (0, False), (1, True)])
async def test_disabled_cleanup(queue: DownloadQueue, tmp_path: Path, age: int, *, disabled: bool) -> None:
    item, path = partial(tmp_path, "video")
    queue.config.temp_max_age = age
    queue.config.temp_disabled = disabled
    async with asyncio.timeout(3):
        await cleanup_temp(queue)
        if age != 0:
            await cleanup_temp(queue, [(item.id, item)])
    assert path.exists()


@pytest.mark.parametrize("age", [-1, 0, 7])
def test_finished_retention(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, age: int) -> None:
    monkeypatch.setattr(Config.get_instance(), "temp_max_age", age)
    item, path = partial(tmp_path, "finished")
    item.info.status = "finished"
    item.delete_temp()
    assert path.exists() == (age < 0)
