import asyncio
from types import SimpleNamespace
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, Mock

import pytest
from aiohttp.web import Request, Response

from app.features.downloads.store import DataStore, StoreType
from app.library.cache import Cache
from app.features.downloads.items import Item, ItemDTO
from app.features.retries.schemas import RetryDefaults, RetryRule
from app.features.retries.service import Policy, Retries
from app.library.encoder import Encoder
from app.routes.api import history
from app.routes.api.history import (
    item_rename,
    item_requeue,
    item_thumbnail,
    items_delete,
    items_list,
    items_live,
    items_retry,
)
from app.tests.helpers import temporary_test_dir, url_for


async def _request(test_client, route: str, handler, method: str = "GET", *, query=None, params=None, payload=None):
    client = await test_client({route: handler})
    return await client.request(method, url_for(route, query=query, **(params or {})), json=payload)


def _make_download(
    *,
    filename: str | None = None,
    folder: str = "",
    download_dir: str | None = None,
    status: str = "finished",
) -> SimpleNamespace:
    base_dir = download_dir or "/downloads"
    original_post_init = ItemDTO.__post_init__
    cls: Any = ItemDTO
    cls.__post_init__ = lambda self: None

    try:
        item = ItemDTO(
            id="test-id",
            title="Test Video",
            url="https://example.com/watch?v=test-id",
            folder=folder,
            status=status,
            filename=filename,
            download_dir=base_dir,
        )
    finally:
        ItemDTO.__post_init__ = original_post_init

    return SimpleNamespace(info=item)


@pytest.mark.asyncio
async def test_batch_shares_options(test_client) -> None:
    queued: list[Item] = []
    done = asyncio.Event()

    async def add(item: Item) -> dict[str, str]:
        queued.append(item)
        if len(queued) == 8:
            done.set()
        return {"status": "ok"}

    async def handler(request: Request) -> Response:
        return await history.items_add(request, Mock(add=add), Encoder())

    client = await test_client({"items_add": handler})
    cookies = "# Netscape HTTP Cookie File\n" + "example.com\tFALSE\t/\tTRUE\t0\tname\t" + "x" * (160 * 1024) + "\n"
    urls = [f"https://example.com/{i}" for i in range(7)]
    response = await client.post(
        url_for("items_add"),
        json={
            "cookies": cookies,
            "folder": "shared",
            "template": "%(title)s.%(ext)s",
            "cli": "--no-download-archive",
            "auto_start": False,
            "extras": {"source": "picker", "variant": "default"},
            "urls": [
                *urls,
                {"url": urls[0], "folder": "other", "cookies": "", "auto_start": True, "extras": {"variant": "alt"}},
            ],
        },
        timeout=5,
    )
    assert response.status == 202, await response.text()
    body = await response.json()
    assert body["count"] == 8

    await asyncio.wait_for(done.wait(), timeout=5)
    queued.sort(key=lambda item: item.extras["batch_index"])
    assert [item.url for item in queued] == [*urls, urls[0]]
    assert [item.cookies for item in queued] == [cookies] * 7 + [""]
    assert [item.folder for item in queued] == ["shared"] * 7 + ["other"]
    assert [item.auto_start for item in queued] == [False] * 7 + [True]
    assert {item.template for item in queued} == {"%(title)s.%(ext)s"}
    assert {item.cli for item in queued} == {"--no-download-archive"}
    assert {item.extras["source"] for item in queued} == {"picker"}
    assert [item.extras["variant"] for item in queued] == ["default"] * 7 + ["alt"]
    assert [item.extras["batch_index"] for item in queued] == list(range(8))


@pytest.mark.asyncio
@pytest.mark.parametrize("as_list", [False, True])
async def test_add_existing_shapes(test_client, as_list: bool) -> None:
    queue = Mock(add=AsyncMock(return_value={"status": "ok"}))

    async def handler(request: Request) -> Response:
        return await history.items_add(request, queue, Encoder())

    client = await test_client({"items_add": handler})
    item = {"url": "https://example.com/video", "folder": "existing"}
    response = await client.post(
        url_for("items_add", query={"sync": "true"}), json=[item] if as_list else item, timeout=5
    )

    assert response.status == 200
    assert queue.add.await_args.kwargs["item"].folder == "existing"


@pytest.mark.asyncio
async def test_items_delete_status(test_client) -> None:
    queue = Mock()
    queue.clear_by_status = AsyncMock(return_value={"deleted": 12})
    encoder = Encoder()

    async def handler(request):
        return await items_delete(request, queue, encoder)

    response = await _request(
        test_client,
        "items_delete",
        handler,
        "DELETE",
        payload={"type": StoreType.HISTORY.value, "status": "finished,skip", "remove_file": False},
    )

    assert response.status == 200
    queue.clear_by_status.assert_awaited_once_with("finished,skip", remove_file=False)
    body = await response.json()
    assert body == {"items": {}, "deleted": 12}


@pytest.mark.asyncio
async def test_items_delete_ids(test_client) -> None:
    queue = Mock()
    queue.clear_bulk = AsyncMock(return_value={"deleted": 2})
    encoder = Encoder()

    async def handler(request):
        return await items_delete(request, queue, encoder)

    response = await _request(
        test_client,
        "items_delete",
        handler,
        "DELETE",
        payload={"type": StoreType.HISTORY.value, "ids": ["a", "b"], "remove_file": False},
    )

    assert response.status == 200
    queue.clear_bulk.assert_awaited_once_with(["a", "b"], remove_file=False)
    body = await response.json()
    assert body == {"items": {}, "deleted": 2}


@pytest.mark.asyncio
async def test_items_source_filter(test_client) -> None:
    store = Mock(get_items_paginated=AsyncMock(return_value=([], 0, 1, 1)))
    queue = SimpleNamespace(queue=store, done=store)
    config = SimpleNamespace(default_pagination=50)

    async def handler(request):
        return await items_list(request, queue, Encoder(), config)

    response = await _request(test_client, "items_list", handler, query={"type": "done", "source_id": "7"})

    assert response.status == 200
    store.get_items_paginated.assert_awaited_once_with(
        page=1,
        per_page=50,
        order="DESC",
        status_filter=None,
        source_id=7,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("source_id", ["invalid", "0", "-1"])
async def test_items_source_invalid(source_id: str, test_client) -> None:
    store = Mock(get_items_paginated=AsyncMock())
    queue = SimpleNamespace(queue=store, done=store)
    config = SimpleNamespace(default_pagination=50)

    async def handler(request):
        return await items_list(request, queue, Encoder(), config)

    response = await _request(test_client, "items_list", handler, query={"type": "done", "source_id": source_id})

    assert response.status == 400
    store.get_items_paginated.assert_not_awaited()


@pytest.mark.asyncio
async def test_history_retries(test_client, monkeypatch: pytest.MonkeyPatch) -> None:
    rule = RetryRule(id=5, name="Network", extractor="Example", pattern="timeout", delays=[30, 90], attempts=2)
    policy = Policy(defaults=RetryDefaults(attempts=3, fresh=True), rules=[rule])
    load = AsyncMock(return_value=policy)
    monkeypatch.setattr(Retries, "get_instance", lambda: SimpleNamespace(policy=load))
    monkeypatch.setattr("app.features.retries.service.time", SimpleNamespace(time=lambda: 100))
    monkeypatch.setattr(
        "app.features.downloads.items.get_archive_id", lambda _: {"ie_key": "Example", "archive_id": "example id"}
    )

    first = _make_download(status="error")
    first.info.error = "timeout"
    first.info._retry = {"cli": "temporary-options", "cookies": "temporary-cookies"}
    first.info.extras = {"retry_attempt": 1, "retry_failed_at": 60}
    second = _make_download(status="error")
    second.info.error = "permanent"
    live = _make_download(status="error")
    live.info.is_live = True
    scheduled = _make_download(status="error")
    scheduled.info.live_in = "2026-12-04T12:00:00Z"
    records = [(item.info._id, item) for item in (first, second, live, scheduled, _make_download(status="skip"))]
    done = Mock(
        get_items_paginated=AsyncMock(return_value=(records, len(records), 1, 1)),
        get_by_id=AsyncMock(return_value=first),
    )
    queue = Mock(done=done, queue=done)

    async def listing(request: Request) -> Response:
        return await items_list(request, queue, Encoder(), Mock(default_pagination=50))

    async def detail(request: Request) -> Response:
        return await history.item_view(request, queue, Encoder())

    client = await test_client({"items_list": listing, "item_view": detail})
    response = await client.get(url_for("items_list", query={"type": "done"}), timeout=5)
    assert response.status == 200
    assert "temporary-" not in await response.text()
    items = (await response.json())["items"]
    load.assert_awaited_once()
    assert items[0]["extractor"] == "Example"
    assert items[0]["retry"] == {
        "rule": {"id": 5, "name": "Network"},
        "status": "waiting",
        "attempt": 2,
        "limit": 2,
        "delay": 90,
        "fresh": True,
        "retry_at": "1970-01-01T00:02:30+00:00",
    }
    assert items[1]["retry"]["status"] == "unmatched"
    assert all("retry" not in item and "extractor" not in item for item in items[2:])
    assert first.info.archive_id is None
    assert "retry" not in first.info.serialize()

    rule.delays = [0]
    response = await client.get(url_for("item_view", id=first.info._id), timeout=5)
    assert response.status == 200
    detail_data = await response.json()
    assert detail_data["retry"]["status"] == "eligible"
    assert detail_data["retry"]["retry_at"] == "1970-01-01T00:01:00+00:00"
    assert load.await_count == 2

    response = await client.get(url_for("items_list", query={"type": "queue"}), timeout=5)
    assert all("retry" not in item for item in (await response.json())["items"])
    assert load.await_count == 2


@pytest.mark.asyncio
async def test_update_keeps_internal(test_client, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    policy = Policy(defaults=RetryDefaults(), rules=[])
    monkeypatch.setattr(Retries, "get_instance", lambda: SimpleNamespace(policy=AsyncMock(return_value=policy)))
    item = _make_download(status="error")
    item.info.datetime = "Thu, 01 Jan 1970 00:01:00 -0000"
    queue = SimpleNamespace(done=SimpleNamespace(get_by_id=AsyncMock(return_value=item), put=AsyncMock()))
    notify = Mock()
    target = tmp_path / "archive"

    async def update(request):
        return await history.item_update(request, queue, Encoder(), notify)

    async def archive(request):
        return await history.item_archive_add(request, queue, notify)

    client = await test_client({"item_update": update, "history.item.archive.add": archive})
    response = await client.post(
        url_for("item_update", id="item-1"),
        json={
            "title": "Updated",
            "archive_id": "test marker",
            "is_archivable": True,
            "retry": {"status": "eligible"},
            "_archive_file": str(target),
            "archive_add": "not callable",
        },
    )

    assert response.status == 200
    assert (await response.json())["retry"]["status"] == "disabled"
    assert "retry" not in item.info.serialize()
    assert item.info.title == "Updated"
    assert item.info.extras["retry_failed_at"] == 60
    assert item.info._archive_file is None
    assert callable(item.info.archive_add)

    response = await client.post(url_for("history.item.archive.add", id="item-1"))

    assert response.status == 500
    assert not target.exists()


@pytest.mark.asyncio
@pytest.mark.parametrize(("result", "status"), [("requeued", 200), ("stopping", 202), (None, 404)])
async def test_requeue_response(test_client, result: str | None, status: int) -> None:
    requeue = AsyncMock(return_value=result)
    queue = Mock(requeue_paused=requeue)

    async def handler(request):
        return await item_requeue(request, queue, Encoder())

    response = await _request(test_client, "queue.item.requeue", handler, "POST", params={"id": "queued-id"})

    requeue.assert_awaited_once_with("queued-id")
    assert response.status == status
    body = await response.json()
    assert body == {"status": result} if result else body["code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_retry_ids(test_client) -> None:
    queue = Mock(retry=AsyncMock(return_value=2))

    async def handler(request):
        return await items_retry(request, queue, Encoder())

    response = await _request(test_client, "items_retry", handler, "POST", payload={"ids": ["a", "b"]})

    assert response.status == 202
    queue.retry.assert_awaited_once_with(ids=["a", "b"], status=None)


@pytest.mark.asyncio
async def test_retry_status(test_client) -> None:
    queue = Mock(retry=AsyncMock(return_value=12))

    async def handler(request):
        return await items_retry(request, queue, Encoder())

    response = await _request(test_client, "items_retry", handler, "POST", payload={"status": "!finished,!skip"})

    assert response.status == 202
    queue.retry.assert_awaited_once_with(ids=None, status="!finished,!skip")


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [{}, {"ids": "a"}, {"ids": [1]}, {"ids": [" "]}, {"status": 1}])
async def test_retry_invalid(payload: dict[str, Any], test_client) -> None:
    async def handler(request):
        return await items_retry(request, Mock(), Encoder())

    response = await _request(test_client, "items_retry", handler, "POST", payload=payload)

    assert response.status == 400


@pytest.mark.asyncio
async def test_items_live_metadata(test_client) -> None:
    queue = Mock()
    queue.live_queue = Mock(
        return_value={"queue": {"a": {"title": "A"}}, "queue_count": 3, "queue_loaded": 1, "queue_limit": 1}
    )
    queue.done.get_total_count = AsyncMock(return_value=7)
    encoder = Encoder()
    config = SimpleNamespace(queue_display_limit=1)

    async def handler(request):
        return await items_live(request, queue, encoder, config)

    response = await _request(test_client, "items_live", handler)

    assert response.status == 200
    queue.live_queue.assert_called_once_with(1)
    body = await response.json()
    assert body["queue_count"] == 3
    assert body["queue_loaded"] == 1
    assert body["queue_limit"] == 1
    assert body["history_count"] == 7


@pytest.mark.asyncio
async def test_items_live_limit_query(test_client) -> None:
    queue = Mock()
    queue.live_queue = Mock(return_value={"queue": {}, "queue_count": 0, "queue_loaded": 0, "queue_limit": 25})
    queue.done.get_total_count = AsyncMock(return_value=0)
    encoder = Encoder()
    config = SimpleNamespace(queue_display_limit=1)

    async def handler(request):
        return await items_live(request, queue, encoder, config)

    response = await _request(test_client, "items_live", handler, query={"limit": "25"})

    assert response.status == 200
    queue.live_queue.assert_called_once_with(25)


@pytest.mark.asyncio
async def test_items_live_bad_limit(test_client) -> None:
    queue = Mock()
    queue.live_queue = Mock()
    encoder = Encoder()
    config = SimpleNamespace(queue_display_limit=1)

    async def handler(request):
        return await items_live(request, queue, encoder, config)

    response = await _request(test_client, "items_live", handler, query={"limit": "many"})

    assert response.status == 400
    queue.live_queue.assert_not_called()


@pytest.mark.asyncio
async def test_item_rename_needs_name(test_client) -> None:
    queue = SimpleNamespace(
        done=SimpleNamespace(get_by_id=AsyncMock(return_value=_make_download(filename="video.mp4")))
    )
    encoder = Encoder()
    notify = Mock()
    config = SimpleNamespace(download_path="/downloads")

    async def handler(request):
        return await item_rename(request, queue, encoder, notify, config)

    response = await _request(test_client, "history.item.rename", handler, "POST", params={"id": "item-1"}, payload={})

    assert response.status == 400
    assert "error" in await response.json()


@pytest.mark.asyncio
async def test_item_rename_missing(test_client) -> None:
    queue = SimpleNamespace(done=SimpleNamespace(get_by_id=AsyncMock(return_value=None)))
    encoder = Encoder()
    notify = Mock()
    config = SimpleNamespace(download_path="/downloads")

    async def handler(request):
        return await item_rename(request, queue, encoder, notify, config)

    response = await _request(
        test_client,
        "history.item.rename",
        handler,
        "POST",
        params={"id": "missing"},
        payload={"new_name": "renamed.mp4"},
    )

    assert response.status == 404


@pytest.mark.asyncio
async def test_item_rename_needs_file(test_client) -> None:
    item = _make_download(filename="video.mp4")
    queue = SimpleNamespace(done=SimpleNamespace(get_by_id=AsyncMock(return_value=item)))
    encoder = Encoder()
    notify = Mock()
    config = SimpleNamespace(download_path="/downloads")

    item.info.get_file = lambda download_path=None: None

    async def handler(request):
        return await item_rename(request, queue, encoder, notify, config)

    response = await _request(
        test_client,
        "history.item.rename",
        handler,
        "POST",
        params={"id": "item-1"},
        payload={"new_name": "renamed.mp4"},
    )

    assert response.status == 400


@pytest.mark.asyncio
async def test_item_rename_sidecars(test_client) -> None:
    with temporary_test_dir("history-rename") as temp_dir:
        media = temp_dir / "video.mp4"
        subtitle = temp_dir / "video.en.srt"
        media.write_text("video")
        subtitle.write_text("subtitle")

        item = _make_download(filename="video.mp4", download_dir=str(temp_dir))
        item.info._id = "item-1"
        queue = SimpleNamespace(done=SimpleNamespace(get_by_id=AsyncMock(return_value=item), put=AsyncMock()))
        queue.done.update_file = lambda *args: DataStore.update_file(queue.done, *args)
        encoder = Encoder()
        notify = Mock()
        config = SimpleNamespace(download_path=str(temp_dir))

        async def handler(request):
            return await item_rename(request, queue, encoder, notify, config)

        response = await _request(
            test_client,
            "history.item.rename",
            handler,
            "POST",
            params={"id": "item-1"},
            payload={"new_name": "renamed.mp4"},
        )

        assert response.status == 200
        body = await response.json()
        assert body["filename"] == "renamed.mp4"
        assert item.info.filename == "renamed.mp4"
        assert (temp_dir / "renamed.mp4").exists()
        assert (temp_dir / "renamed.en.srt").exists()
        assert not media.exists()
        assert not subtitle.exists()
        queue.done.put.assert_awaited_once_with(item, no_notify=True)
        notify.emit.assert_called_once()


@pytest.mark.asyncio
async def test_item_rename_conflict(test_client) -> None:
    with temporary_test_dir("history-rename-conflict") as temp_dir:
        media = temp_dir / "video.mp4"
        conflict = temp_dir / "renamed.mp4"
        media.write_text("video")
        conflict.write_text("existing")

        item = _make_download(filename="video.mp4", download_dir=str(temp_dir))
        queue = SimpleNamespace(done=SimpleNamespace(get_by_id=AsyncMock(return_value=item), put=AsyncMock()))
        encoder = Encoder()
        notify = Mock()
        config = SimpleNamespace(download_path=str(temp_dir))

        async def handler(request):
            return await item_rename(request, queue, encoder, notify, config)

        response = await _request(
            test_client,
            "history.item.rename",
            handler,
            "POST",
            params={"id": "item-1"},
            payload={"new_name": "renamed.mp4"},
        )

    assert response.status == 409
    queue.done.put.assert_not_awaited()
    notify.emit.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("new_name", ["../outside.mp4", "sub/file.mp4", "/tmp/outside.mp4", "video\x00.mp4"])
async def test_item_rename_traversal(new_name: str, test_client) -> None:
    with temporary_test_dir("history-rename-traversal") as temp_dir:
        media = temp_dir / "video.mp4"
        media.write_text("video")
        item = _make_download(filename="video.mp4", download_dir=str(temp_dir))
        queue = SimpleNamespace(done=SimpleNamespace(get_by_id=AsyncMock(return_value=item), put=AsyncMock()))
        notify = Mock()

        config = SimpleNamespace(download_path=str(temp_dir))

        async def handler(request):
            return await item_rename(request, queue, Encoder(), notify, config)

        response = await _request(
            test_client, "history.item.rename", handler, "POST", params={"id": "item-1"}, payload={"new_name": new_name}
        )

        assert response.status == 400
        assert (await response.json())["code"] == "INVALID"
        assert media.exists()
        queue.done.put.assert_not_awaited()
        notify.emit.assert_not_called()


@pytest.mark.asyncio
async def test_item_thumbnail_sidecar(test_client) -> None:
    with temporary_test_dir("history-thumb-sidecar") as temp_dir:
        media = temp_dir / "video.mp4"
        image = temp_dir / "video.jpg"
        media.write_text("video")
        image.write_text("image")

        item = _make_download(filename="video.mp4", download_dir=str(temp_dir))
        queue = SimpleNamespace(done=SimpleNamespace(get_by_id=AsyncMock(return_value=item)))
        config = SimpleNamespace(download_path=str(temp_dir), temp_path=str(temp_dir / "tmp"))

        async def handler(request):
            return await item_thumbnail(request, queue, config)

        response = await _request(test_client, "history.item.thumbnail", handler, params={"id": "item-1"})

        assert response.status == 200
        assert await response.text() == "image"


@pytest.mark.asyncio
async def test_item_thumbnail_generated(monkeypatch: pytest.MonkeyPatch, test_client) -> None:
    with temporary_test_dir("history-thumb-gen") as temp_dir:
        media = temp_dir / "video.mp4"
        media.write_text("video")
        cache_dir = temp_dir / "tmp"
        generated = cache_dir / "thumbnails" / "item-1.jpg"

        item = _make_download(filename="video.mp4", download_dir=str(temp_dir))
        queue = SimpleNamespace(done=SimpleNamespace(get_by_id=AsyncMock(return_value=item)))
        config = SimpleNamespace(download_path=str(temp_dir), temp_path=str(cache_dir))

        monkeypatch.setattr(history, "pick_local_thumb", lambda _file: None)

        called = {"count": 0}

        async def fake_ensure_thumb(_file: Path, _cache_root: Path, item_id: str | None = None) -> Path:
            called["count"] += 1
            assert item_id == item.info._id
            generated.parent.mkdir(parents=True, exist_ok=True)
            generated.write_text("generated")
            return generated

        monkeypatch.setattr(history, "ensure_thumb", fake_ensure_thumb)

        async def handler(request):
            return await item_thumbnail(request, queue, config)

        response = await _request(test_client, "history.item.thumbnail", handler, params={"id": item.info._id})

        assert response.status == 200
        assert await response.text() == "generated"
        assert called["count"] == 1


@pytest.mark.asyncio
async def test_item_thumbnail_no_thumb(monkeypatch: pytest.MonkeyPatch, test_client) -> None:
    with temporary_test_dir("history-thumb-miss") as temp_dir:
        media = temp_dir / "video.mp4"
        media.write_text("video")

        item = _make_download(filename="video.mp4", download_dir=str(temp_dir))
        queue = SimpleNamespace(done=SimpleNamespace(get_by_id=AsyncMock(return_value=item)))
        config = SimpleNamespace(download_path=str(temp_dir), temp_path=str(temp_dir / "tmp"))

        monkeypatch.setattr(history, "pick_local_thumb", lambda _file: None)
        monkeypatch.setattr(history, "ensure_thumb", AsyncMock(return_value=None))

        async def handler(request):
            return await item_thumbnail(request, queue, config)

        response = await _request(test_client, "history.item.thumbnail", handler, params={"id": "item-1"})

    assert response.status == 404


@pytest.mark.asyncio
async def test_item_thumbnail_missing_cache(test_client) -> None:
    Cache.get_instance().clear()

    item = _make_download(filename="video.mp4", download_dir="/downloads")
    seen = {"count": 0}

    def fake_get_file(download_path=None):
        del download_path
        seen["count"] += 1
        return None

    item.info.get_file = fake_get_file
    queue = SimpleNamespace(done=SimpleNamespace(get_by_id=AsyncMock(return_value=item)))
    config = SimpleNamespace(download_path="/downloads", temp_path="/tmp")

    async def handler(request):
        return await item_thumbnail(request, queue, config)

    client = await test_client({"history.item.thumbnail": handler})
    path = url_for("history.item.thumbnail", id="item-1")
    first = await client.get(path)
    second = await client.get(path)

    assert first.status == 404
    assert second.status == 404
    assert seen["count"] == 1


@pytest.mark.asyncio
async def test_item_info_without_ffprobe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, test_client) -> None:
    """Item info must still return 200 with empty probe data when ffprobe is missing."""
    from app.library.config import Config
    from app.routes.api.history import item_view

    Config.get_instance().download_path = str(tmp_path)
    media = tmp_path / "video.mp4"
    media.write_text("video")

    item = _make_download(filename="video.mp4", download_dir=str(tmp_path), status="finished")
    queue = Mock()
    queue.done.get_by_id = AsyncMock(return_value=item)
    queue.queue.get_by_id = AsyncMock(return_value=None)
    encoder = Encoder()

    async def handler(request):
        return await item_view(request, queue, encoder)

    def fail_if_probed(_file):
        raise AssertionError("ffprobe must not run when the binary is unavailable")

    monkeypatch.setattr("app.features.streaming.library.ffprobe.ffprobe", fail_if_probed)
    monkeypatch.setattr("app.features.streaming.library.ffprobe.ffprobe_bin", lambda: None)

    client = await test_client({"item_view": handler})
    response = await client.get(url_for("item_view", id="test-id"))

    assert response.status == 200
    body = await response.json()
    assert body["ffprobe"] == {}
