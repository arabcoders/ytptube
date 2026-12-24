from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from email.utils import formatdate
from unittest.mock import AsyncMock, Mock

import pytest
import pytest_asyncio

from app.features.downloads import store
from app.features.downloads.items import ItemDTO
from app.features.downloads.repository import DownloadsRepository
from app.features.downloads.runtime import monitors
from app.features.downloads.store import DataStore, StoreType
from app.features.retries.schemas import RetryDefaults, RetryRule
from app.features.retries.service import Policy, Retries
from app.library.sqlite_store import SqliteStore


@pytest_asyncio.fixture
async def repository() -> AsyncGenerator[DownloadsRepository, None]:
    SqliteStore._reset_singleton()
    DownloadsRepository._reset_singleton()
    store = SqliteStore.get_instance(db_path=":memory:downloads-tests")
    await asyncio.wait_for(store.get_connection(), 5)
    repository = DownloadsRepository(session=lambda: store.sessionmaker()())
    yield repository
    try:
        await asyncio.wait_for(repository.shutdown(), 5)
    finally:
        await asyncio.wait_for(store.close(), 5)
        SqliteStore._reset_singleton()
        DownloadsRepository._reset_singleton()


def make_item(url: str, position: int | None = None) -> ItemDTO:
    return ItemDTO(id=url, title=url, url=url, folder="", queue_position=position)


@pytest.mark.asyncio
async def test_round_trip(repository: DownloadsRepository, monkeypatch: pytest.MonkeyPatch) -> None:
    item = make_item("https://example.test/item")
    model = item.to_download_model(StoreType.HISTORY.value)
    model.created_at = datetime(2024, 1, 1, tzinfo=UTC)
    written = datetime(2024, 1, 1, 0, 0, 1, tzinfo=UTC)
    monkeypatch.setattr("app.features.downloads.repository.utcnow", lambda: written)
    assert "datetime" not in model.data

    async with asyncio.timeout(5):
        await repository.enqueue_upsert(StoreType.HISTORY.value, model)
        await repository.flush()
        loaded = await repository.get(StoreType.HISTORY.value, url=item.url)

    assert loaded is not None
    assert loaded._id == item._id
    assert loaded.datetime == formatdate(written.timestamp())


@pytest.mark.asyncio
async def test_retry_restart(repository: DownloadsRepository, monkeypatch: pytest.MonkeyPatch) -> None:
    clock = Mock()
    monkeypatch.setattr("app.features.retries.service.time", clock)
    monkeypatch.setattr(monitors, "time", clock)
    policy = Policy(defaults=RetryDefaults(attempts=2, delay=7200), rules=[RetryRule(name="Test", pattern="403")])
    monkeypatch.setattr(Retries, "policy", AsyncMock(return_value=policy))
    monkeypatch.setattr(store, "time", clock)
    info = make_item("https://example.test/retry")
    info.status = "error"
    info.error = "HTTP Error 403"
    model = info.to_download_model(StoreType.HISTORY.value)
    model.created_at = datetime(2024, 1, 1, tzinfo=UTC)
    queue = Mock(
        _retry_lock=asyncio.Lock(),
        is_paused=Mock(return_value=False),
        done=DataStore(StoreType.HISTORY, repository),
        add=AsyncMock(return_value={"status": "error", "msg": "Unable to extract info."}),
    )

    async def clear(ids: list[str], *, remove_file: bool) -> dict[str, str]:
        assert not remove_file
        assert await queue.done.bulk_delete(ids) == 1
        return {ids[0]: "ok"}

    queue.clear = clear
    async with asyncio.timeout(5):
        await repository.restore([model])
        clock.time.return_value = model.created_at.timestamp() + 7199
        await monitors.check_retries(queue)
        queue.add.assert_not_awaited()

        clock.time.return_value += 1
        await monitors.check_retries(queue)
        queue.add.assert_awaited_once()
        await repository.flush()

        queue.done = DataStore(StoreType.HISTORY, repository)
        clock.time.return_value += 7199
        await monitors.check_retries(queue)
        queue.add.assert_awaited_once()
        clock.time.return_value += 1
        await monitors.check_retries(queue)
        assert queue.add.await_args_list[1].kwargs["item"].extras == {"retry_attempt": 2}


@pytest.mark.asyncio
async def test_record_lookup(repository: DownloadsRepository) -> None:
    item = make_item("https://example.test/record")
    item.filename = "video.mp4"
    await repository.enqueue_upsert(StoreType.HISTORY.value, item.to_download_model(StoreType.HISTORY.value))

    record = await repository.get_record(StoreType.HISTORY.value, item._id)
    assert record and record["data"]["filename"] == "video.mp4" and record["type"] == StoreType.HISTORY.value
    assert await repository.get_record(StoreType.QUEUE.value, item._id) is None


@pytest.mark.asyncio
async def test_queue_order(repository: DownloadsRepository) -> None:
    first = make_item("https://example.test/first", 2)
    second = make_item("https://example.test/second", 1)
    old = make_item("https://example.test/old")
    new = make_item("https://example.test/new")
    models = []
    for minute, item in ((3, new), (1, first), (0, old), (2, second)):
        model = item.to_download_model(StoreType.QUEUE.value)
        model.created_at = datetime(2024, 1, 1, 0, minute, tzinfo=UTC)
        models.append(model)

    async with asyncio.timeout(5):
        await repository.restore(models)
        saved = await repository.fetch_saved(StoreType.QUEUE.value)
    assert [item.url for _, item in saved] == [second.url, first.url, old.url, new.url]


@pytest.mark.asyncio
async def test_crud_filters(repository: DownloadsRepository) -> None:
    items = [make_item(f"https://example.test/{index}") for index in range(3)]
    for item in items:
        item.status = "finished" if item.id != items[2].id else "pending"
        await repository.enqueue_upsert(StoreType.HISTORY.value, item.to_download_model(StoreType.HISTORY.value))
    await repository.flush()

    assert await repository.exists(StoreType.HISTORY.value, key=items[0]._id)
    loaded = await repository.get_many_by_ids(StoreType.HISTORY.value, [items[2]._id, items[0]._id])
    assert [item_id for item_id, _ in loaded] == [items[2]._id, items[0]._id]
    assert len(await repository.get_many_by_status(StoreType.HISTORY.value, "finished")) == 2
    assert len(await repository.get_many_by_status(StoreType.HISTORY.value, "!finished")) == 1


@pytest_asyncio.fixture
async def history(repository: DownloadsRepository) -> DownloadsRepository:
    models = []
    for index in (3, 6, 1, 5, 0, 2, 4):
        item = make_item(f"https://example.test/{index}")
        item.title = f"Video {index}"
        model = item.to_download_model(StoreType.HISTORY.value)
        model.created_at = datetime(2024, 1, 1, 0, index, tzinfo=UTC)
        models.append(model)
    await asyncio.wait_for(repository.restore(models), 5)
    return repository


@pytest.mark.asyncio
async def test_conditions_pages(history: DownloadsRepository) -> None:
    async with asyncio.timeout(5):
        match = await history.get_item(StoreType.HISTORY.value, title=("in", "Video"), missing="x")
        items, total, page, pages = await history.paginate(StoreType.HISTORY.value, 99, 2, "DESC")
    assert match is not None and match.title == "Video 0"
    assert (total, page, pages) == (7, 4, 4)
    assert [item.title for _, item in items] == ["Video 0"]


@pytest.mark.asyncio
async def test_url_conflict(repository: DownloadsRepository) -> None:
    first = make_item("https://example.test/same")
    second = make_item(first.url)
    await repository.enqueue_upsert(StoreType.HISTORY.value, first.to_download_model(StoreType.HISTORY.value))
    await repository.flush()
    await repository.enqueue_upsert(StoreType.HISTORY.value, second.to_download_model(StoreType.HISTORY.value))
    await repository.flush()

    loaded = await repository.get(StoreType.HISTORY.value, url=first.url)
    assert loaded is not None and loaded._id == first._id


@pytest.mark.asyncio
async def test_delete_writes(repository: DownloadsRepository) -> None:
    items = [make_item(f"https://example.test/delete/{index}") for index in range(3)]
    for item in items:
        await repository.enqueue_upsert(StoreType.QUEUE.value, item.to_download_model(StoreType.QUEUE.value))
    await repository.flush()
    await repository.enqueue_delete(StoreType.QUEUE.value, items[0]._id)
    assert await repository.bulk_delete(StoreType.QUEUE.value, [items[1]._id]) == 1
    assert [key for key, _ in await repository.fetch_saved(StoreType.QUEUE.value)] == [items[2]._id]


@pytest.mark.asyncio
@pytest.mark.parametrize(("order", "expected"), [("ASC", [3, 4, 5]), ("DESC", [3, 2, 1])])
async def test_pagination_order(history: DownloadsRepository, order: str, expected: list[int]) -> None:
    async with asyncio.timeout(5):
        items, total, page, pages = await history.paginate(StoreType.HISTORY.value, 2, 3, order)
    assert (total, page, pages) == (7, 2, 3)
    assert [item.title for _, item in items] == [f"Video {index}" for index in expected]


@pytest.mark.asyncio
async def test_operation_fallback(repository: DownloadsRepository) -> None:
    item = make_item("https://example.test/operation")
    item.title = "A title"
    await repository.enqueue_upsert(StoreType.HISTORY.value, item.to_download_model(StoreType.HISTORY.value))
    await repository.flush()
    assert await repository.get_item(StoreType.HISTORY.value, title=("invalid", "A title")) is not None
    assert await repository.get_item(StoreType.HISTORY.value, **{"bad.key": "A title"}) is None


@pytest.mark.asyncio
async def test_status_delete(repository: DownloadsRepository) -> None:
    for status in ("finished", "pending", "skip"):
        item = make_item(f"https://example.test/status/{status}")
        item.status = status
        await repository.enqueue_upsert(StoreType.HISTORY.value, item.to_download_model(StoreType.HISTORY.value))
    await repository.flush()
    assert await repository.bulk_delete_by_status(StoreType.HISTORY.value, "finished,skip") == 2
    assert await repository.count(StoreType.HISTORY.value) == 1


@pytest.mark.asyncio
async def test_id_lookup(repository: DownloadsRepository) -> None:
    item = make_item("https://example.test/id")
    await repository.enqueue_upsert(StoreType.QUEUE.value, item.to_download_model(StoreType.QUEUE.value))
    await repository.flush()
    loaded = await repository.get_by_id(StoreType.QUEUE.value, item._id)
    assert loaded is not None and loaded._id == item._id


@pytest.mark.asyncio
async def test_lookup_requires_key(repository: DownloadsRepository) -> None:
    with pytest.raises(KeyError):
        await repository.get(StoreType.QUEUE.value)


@pytest.mark.asyncio
async def test_missing_item(repository: DownloadsRepository) -> None:
    assert await repository.get_item(StoreType.HISTORY.value, title="missing") is None


@pytest.mark.asyncio
async def test_store_separation(repository: DownloadsRepository) -> None:
    item = make_item("https://example.test/separate")
    await repository.enqueue_upsert(StoreType.QUEUE.value, item.to_download_model(StoreType.QUEUE.value))
    await repository.flush()
    assert await repository.get(StoreType.HISTORY.value, url=item.url) is None
    assert await repository.get(StoreType.QUEUE.value, url=item.url) is not None


@pytest.mark.asyncio
async def test_negative_statuses(repository: DownloadsRepository) -> None:
    for status in ("one", "two", "three"):
        item = make_item(f"https://example.test/negative/{status}")
        item.status = status
        await repository.enqueue_upsert(StoreType.HISTORY.value, item.to_download_model(StoreType.HISTORY.value))
    await repository.flush()
    assert len(await repository.get_many_by_status(StoreType.HISTORY.value, "!one,!two")) == 1


@pytest.mark.asyncio
async def test_bulk_ids(repository: DownloadsRepository) -> None:
    item = make_item("https://example.test/bulk")
    await repository.enqueue_upsert(StoreType.HISTORY.value, item.to_download_model(StoreType.HISTORY.value))
    await repository.flush()
    assert await repository.bulk_delete(StoreType.HISTORY.value, [item._id, "missing"]) == 1


@pytest.mark.asyncio
async def test_shutdown_drains(repository: DownloadsRepository) -> None:
    item = make_item("https://example.test/shutdown")
    await repository.enqueue_upsert(StoreType.QUEUE.value, item.to_download_model(StoreType.QUEUE.value))
    await repository.shutdown()
    assert repository._queue is None


@pytest.mark.asyncio
async def test_unknown_operation(repository: DownloadsRepository) -> None:
    item = make_item("https://example.test/unknown")
    await repository.enqueue_upsert(StoreType.HISTORY.value, item.to_download_model(StoreType.HISTORY.value))
    await repository.flush()
    assert await repository.get_item(StoreType.HISTORY.value, url=("bad", item.url)) is not None


@pytest.mark.asyncio
async def test_empty_ids(repository: DownloadsRepository) -> None:
    assert await repository.get_many_by_ids(StoreType.HISTORY.value, []) == []
    assert await repository.bulk_delete(StoreType.HISTORY.value, []) == 0
