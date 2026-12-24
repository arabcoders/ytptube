import asyncio
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, Mock, patch

import pytest

from app.features.conditions.models import ConditionModel
from app.features.conditions.service import Conditions
from app.features.downloads.items import Item, ItemDTO
from app.features.downloads.runtime.core import Download
from app.features.downloads.runtime.item_adder import add
from app.features.downloads.runtime.monitors import check_retries
from app.features.downloads.runtime.playlist_processor import process_playlist
from app.features.downloads.runtime.queue_manager import DownloadQueue
from app.features.downloads.store import DataStore, StoreType
from app.features.presets.schemas import Preset
from app.features.retries.schemas import RetryDefaults, RetryRule
from app.features.retries.service import Policy, Retries


@pytest.fixture(autouse=True)
def reset_conditions_singleton():
    Conditions._reset_singleton()
    yield
    Conditions._reset_singleton()


@pytest.fixture
def url_conditions(monkeypatch: pytest.MonkeyPatch) -> Conditions:
    rule = SimpleNamespace(
        id=1,
        name="Proxy",
        enabled=True,
        priority=0,
        filter="extractor = example",
        cli="--geo-verification-proxy http://proxy.example:3128",
        extras={},
    )
    deferred = SimpleNamespace(
        id=2,
        name="Metadata",
        enabled=True,
        priority=10,
        filter="extractor = example & !duration",
        cli="",
        extras={},
    )
    service = Conditions.get_instance()
    service._repo = Mock(all=AsyncMock(return_value=[rule, deferred]))
    monkeypatch.setattr(
        "app.features.conditions.service.get_archive_id", lambda _url: {"id": "video", "ie_key": "Example"}
    )
    monkeypatch.setattr(
        "app.features.conditions.service.get_ytdlp", lambda: Mock(_ies={"Example": SimpleNamespace(IE_NAME="example")})
    )
    return service


@pytest.mark.asyncio
@pytest.mark.parametrize("ignored", [[], ["Proxy"], ["1"], ["*"]])
async def test_url_conditions(url_conditions: Conditions, ignored: list[str]) -> None:
    rule = await url_conditions.match_url("https://example.com/video", ignore_conditions=ignored)

    assert (rule.name if rule else None) == (None if ignored else "Proxy")
    rule = await url_conditions.match(info={"extractor": "example"})
    assert rule is not None
    assert rule.name == "Metadata"


@pytest.mark.asyncio
async def test_url_without_extractor(url_conditions: Conditions, monkeypatch: pytest.MonkeyPatch) -> None:
    rules = await url_conditions.get_all()
    rules[0].filter = "url ^= 'https://example.com/'"
    monkeypatch.setattr("app.features.conditions.service.get_archive_id", lambda _url: {})

    rule = await url_conditions.match_url("https://example.com/video")

    assert rule is not None
    assert rule.name == "Proxy"


@pytest.mark.asyncio
@pytest.mark.parametrize("ignored", [[], ["*"]])
async def test_extract_condition_proxy(tmp_path: Path, url_conditions: Conditions, ignored: list[str]) -> None:
    queue = Mock(config=Mock(temp_path=str(tmp_path), ignore_archived_items=False, ytdlp_debug=False))
    item = Item(url="https://example.com/video", preset="default", extras={"ignore_conditions": ignored})
    item.get_archive_id = Mock(return_value=None)
    item.get_archive_file = Mock(return_value=None)
    item.is_archived = Mock(return_value=False)
    entry = {"id": "video", "title": "Video", "extractor": "example", "duration": 60}

    with (
        patch(
            "app.features.downloads.runtime.item_adder.Presets.get_instance",
            return_value=Mock(get=Mock(return_value=None)),
        ),
        patch("app.features.downloads.runtime.item_adder.fetch_info", new=AsyncMock(return_value=(entry, []))) as fetch,
        patch("app.features.downloads.runtime.item_adder.ytdlp_reject", return_value=(True, "")),
        patch("app.features.downloads.runtime.item_adder.add_item", new=AsyncMock(return_value={"status": "ok"})),
    ):
        result = await add(queue=queue, item=item)

    assert result == {"status": "ok"}
    assert fetch.await_count == (1 if ignored else 2)
    assert all(
        call.kwargs["config"].get("geo_verification_proxy") == (None if ignored else "http://proxy.example:3128")
        for call in fetch.await_args_list
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("retry", [{}, {"fresh": True}, {"cli": "--proxy http://retry.example"}])
async def test_url_cli_merge(tmp_path: Path, url_conditions: Conditions, retry: dict) -> None:
    rule, _ = await url_conditions.get_all()
    rule.cli = f"--yes-playlist --cookies {tmp_path / 'condition.txt'}"
    item = Item(url="https://example.com/video", cli="--no-playlist", cookies="original", _retry=retry)
    queue = Mock(config=Mock(temp_path=str(tmp_path), ytdlp_debug=False))
    with (
        patch("app.features.downloads.runtime.item_adder.create_cookies_file", side_effect=lambda _, path: path),
        patch("app.features.downloads.runtime.item_adder.fetch_info", AsyncMock(return_value=(None, []))) as fetch,
    ):
        await asyncio.wait_for(add(queue, item), 5)
    params = fetch.await_args_list[0].kwargs["config"]
    assert params["noplaylist"] is True
    assert params["cookiefile"] == str(tmp_path / "condition.txt")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("automatic", "ignored"),
    [(True, []), (False, []), (True, ["Shorts"])],
    ids=["automatic", "history", "fresh-with-proxy"],
)
async def test_retry_conditions(
    tmp_path: Path, url_conditions: Conditions, *, automatic: bool, ignored: list[str]
) -> None:
    rules = await url_conditions.get_all()
    _, shorts = rules
    rules.append(
        ConditionModel(
            id=3,
            name="Retry connection",
            enabled=True,
            priority=20,
            retry_rules=[1],
            filter="retry_attempt = 1",
            cli="--proxy http://retry.example",
            extras={},
        )
    )
    shorts.name = "Shorts"
    shorts.filter = "duration & duration <= 120"
    shorts.extras = {"ignore_download": True}
    info = ItemDTO(
        id="video",
        title="Video",
        url="https://example.com/video",
        folder="",
        status="error",
        error="HTTP Error 403",
        extras={"ignore_conditions": ignored},
    )
    items = [(info._id, Download(info=info))]
    queue = Mock(
        config=Mock(temp_path=str(tmp_path), ytdlp_debug=False),
        _retry_lock=asyncio.Lock(),
        is_paused=Mock(return_value=False),
        clear=AsyncMock(return_value={info._id: "ok"}),
        get_item=AsyncMock(return_value=(None, None)),
        done=Mock(
            get_many_by_status=AsyncMock(return_value=items),
            get_by_id=AsyncMock(return_value=items[0][1]),
            put=AsyncMock(),
        ),
    )
    queue._retry_limit = asyncio.Semaphore(1)
    queue.add = DownloadQueue.add.__get__(queue)
    entry = {"id": info.id, "title": info.title, "extractor": "example", "duration": 26}
    policy = Policy(defaults=RetryDefaults(attempts=1, fresh=True), rules=[RetryRule(id=1, name="Test", pattern="403")])

    with (
        patch.object(Retries, "policy", AsyncMock(return_value=policy)),
        patch(
            "app.features.downloads.runtime.item_adder.Presets.get_instance",
            return_value=Mock(get=Mock(return_value=None)),
        ),
        patch("app.features.downloads.runtime.item_adder.fetch_info", new=AsyncMock(return_value=(entry, []))) as fetch,
        patch(
            "app.features.downloads.runtime.item_adder.add_item", new=AsyncMock(return_value={"status": "ok"})
        ) as enqueue,
    ):
        async with asyncio.timeout(5):
            if automatic:
                await check_retries(queue)
            else:
                await DownloadQueue._finish_retry(queue, items)

    assert fetch.await_args_list[0].kwargs["config"].get("proxy") == ("http://retry.example" if automatic else None)
    if ignored:
        enqueue.assert_awaited_once()
        params = enqueue.await_args_list[0].kwargs["yt_params"]
        assert params["geo_verification_proxy"] == "http://proxy.example:3128"
        assert params["continuedl"] is False
    else:
        enqueue.assert_not_awaited()
        queue.done.put.assert_awaited_once()
        skipped = queue.done.put.await_args.args[0].info
        assert skipped.status == "skip"
        assert skipped.extras["duration"] == 26
        assert "Shorts" in skipped.msg


@pytest.mark.asyncio
async def test_retry_overrides(tmp_path: Path, url_conditions: Conditions) -> None:
    rules = await url_conditions.get_all()
    for attempt in (1, 2):
        rules.append(
            ConditionModel(
                id=attempt + 2,
                retry_rules=[7],
                name=f"Connection {attempt}",
                filter=f"retry_attempt = {attempt} & retry_limit = 3",
                priority=20,
                enabled=True,
                cli="--proxy http://retry1.example" if attempt == 1 else "",
                extras={"set_cookies": "cookies-1"} if attempt == 1 else {"set_preset": "backup"},
            )
        )
    info = ItemDTO(
        url="https://example.com/video",
        title="Video",
        id="video",
        folder="",
        status="error",
        error="Interrupted",
        cli="--proxy http://original.example",
        cookies="original",
    )
    queue = Mock(
        config=Mock(
            temp_path=str(tmp_path),
            download_path=str(tmp_path),
            ytdlp_debug=False,
            output_template="%(title)s.%(ext)s",
            output_template_chapter="%(title)s.%(ext)s",
        ),
        _retry_lock=asyncio.Lock(),
        is_paused=Mock(return_value=False),
        clear=AsyncMock(),
        done=Mock(get=AsyncMock(side_effect=KeyError), get_many_by_status=AsyncMock(), put=AsyncMock()),
        queue=Mock(get=AsyncMock(side_effect=KeyError), put=AsyncMock(side_effect=lambda item: item)),
    )
    queue.add = DownloadQueue.add.__get__(queue)
    entry = {
        "id": info.id,
        "title": info.title,
        "webpage_url": info.url,
        "extractor": "example",
        "duration": 240,
        "formats": [{"format_id": "18"}],
    }
    policy = Policy(
        defaults=RetryDefaults(attempts=3, fresh=True), rules=[RetryRule(id=7, name="Network", pattern="Interrupted")]
    )
    backup = Preset(
        name="backup",
        cli="--proxy http://retry2.example",
        cookies="cookies-2",
        folder="alternate",
        template="%(id)s.%(ext)s",
    )
    with (
        patch.object(Retries, "policy", AsyncMock(return_value=policy)),
        patch(
            "app.features.downloads.runtime.item_adder.Presets.get_instance",
            return_value=Mock(get=Mock(side_effect=lambda name: backup if name == "backup" else None)),
        ),
        patch(
            "app.features.downloads.runtime.item_adder.create_cookies_file", side_effect=lambda _, path: path
        ) as cookies,
        patch("app.features.downloads.runtime.item_adder.fetch_info", new=AsyncMock(return_value=(entry, []))) as fetch,
    ):
        for attempt in (1, 2, 3):
            download = Download(info=info)
            queue.done.get_many_by_status.return_value = [(info._id, download)]
            queue.done.get_by_id = AsyncMock(return_value=download)
            queue.clear.return_value = {info._id: "ok"}
            await asyncio.wait_for(check_retries(queue), 5)
            assert queue.queue.put.await_count == attempt
            queued = queue.queue.put.await_args.args[0].info
            assert queued.extras["retry_attempt"] == attempt
            assert queued.cookies == "original"
            assert f"retry{attempt}.example" not in queued.json()
            assert "cookies-" not in queued.json()
            assert fetch.await_count == 2 * attempt
            assert cookies.call_args.args[0] == (f"cookies-{attempt}" if attempt < 3 else "original")
            restored = queued.to_download_model("queue").to_item()
            for opts in [
                *(call.kwargs["config"] for call in fetch.await_args_list[-2:]),
                restored.get_ytdlp_opts().get_all(),
            ]:
                assert opts.get("proxy") == (f"http://retry{attempt}.example" if attempt < 3 else None)
                assert (opts.get("continuedl") is False) == (attempt == 3)
                if attempt == 2:
                    assert opts["paths"]["home"] == str(tmp_path / "alternate")
                    assert opts["outtmpl"]["default"] == backup.template
            worker = Download(info=restored)
            assert worker.download_dir == str(tmp_path / "alternate" if attempt == 2 else tmp_path)
            assert worker.template == (backup.template if attempt == 2 else queue.config.output_template)
            restored.status = "error"
            restored.error = "Interrupted"
            await asyncio.wait_for(DataStore(StoreType.HISTORY, AsyncMock()).put(worker), 5)
            info = restored.to_download_model("done").to_item()
            assert not info._retry
            assert info.folder == ""
            assert info.template == queue.config.output_template


@pytest.mark.asyncio
@pytest.mark.parametrize("archive", ["alternate.txt", ""])
async def test_retry_history(tmp_path: Path, archive: str) -> None:
    override = f"--download-archive {tmp_path / archive}" if archive else "--no-download-archive"
    with patch("app.features.downloads.items.archive_read", return_value=["example video"]):
        info = ItemDTO(
            id="video",
            archive_id="example video",
            title="Video",
            url="https://example.com/video",
            folder="original",
            cli=f"--download-archive {tmp_path / 'original.txt'}",
            extras={"retry_attempt": 1},
            _retry={"folder": "alternate", "download_dir": str(tmp_path / "alternate"), "cli": override},
        )
        info.status = "finished"
        await asyncio.wait_for(DataStore(StoreType.HISTORY, AsyncMock()).put(Download(info)), 5)
        saved = info.to_download_model("done").to_item()
        assert saved.folder == "alternate"
        assert saved.download_dir == str(tmp_path / "alternate")
        assert saved.is_archived is bool(archive)
        assert saved.get_archive_file() == (str(tmp_path / archive) if archive else "")
        assert saved.retry_item().get_archive_file() == str(tmp_path / "original.txt")


class TestConditionIgnoreMatching:
    @pytest.mark.asyncio
    async def test_match_skip_name(self) -> None:
        first = SimpleNamespace(id=1, name="Primary", enabled=True, filter="duration > 0", priority=20)
        second = SimpleNamespace(id=2, name="Fallback", enabled=True, filter="duration > 0", priority=10)

        service = Conditions.get_instance()
        service._repo = Mock(all=AsyncMock(return_value=[first, second]))

        matched = await service.match(info={"duration": 60}, ignore_conditions=["Primary"])

        assert matched is second

    @pytest.mark.asyncio
    async def test_match_skip_id(self) -> None:
        first = SimpleNamespace(id=123, name="Primary", enabled=True, filter="duration > 0", priority=20)
        second = SimpleNamespace(id=124, name="Fallback", enabled=True, filter="duration > 0", priority=10)

        service = Conditions.get_instance()
        service._repo = Mock(all=AsyncMock(return_value=[first, second]))

        matched = await service.match(info={"duration": 60}, ignore_conditions=["123"])

        assert matched is second

    @pytest.mark.asyncio
    async def test_match_coerce_ids(self) -> None:
        first = SimpleNamespace(id=123, name="Primary", enabled=True, filter="duration > 0", priority=20)
        second = SimpleNamespace(id=124, name="Fallback", enabled=True, filter="duration > 0", priority=10)

        service = Conditions.get_instance()
        service._repo = Mock(all=AsyncMock(return_value=[first, second]))

        matched = await service.match(info={"duration": 60}, ignore_conditions=[123])

        assert matched is second

    @pytest.mark.asyncio
    async def test_match_wildcard(self) -> None:
        first = SimpleNamespace(id=1, name="Primary", enabled=True, filter="duration > 0", priority=20)

        service = Conditions.get_instance()
        service._repo = Mock(all=AsyncMock(return_value=[first]))

        matched = await service.match(info={"duration": 60}, ignore_conditions=["*"])

        assert matched is None


class TestConditionIgnorePropagation:
    @pytest.mark.asyncio
    async def test_add_sets_condition_cookies(self, tmp_path: Path) -> None:
        queue = Mock()
        queue.config = Mock(temp_path=str(tmp_path), ignore_archived_items=False, ytdlp_debug=False)
        queue._notify = Mock()

        item = Item(url="https://example.com/watch?v=test", preset="default")
        item.get_ytdlp_opts = Mock(return_value=Mock(get_all=Mock(return_value={})))
        item.get_archive_id = Mock(return_value=None)
        item.get_archive_file = Mock(return_value=None)
        item.is_archived = Mock(return_value=False)

        cookies = "# Netscape HTTP Cookie File\n.example.com\tTRUE\t/\tTRUE\t0\tsession\tvalue\n"
        condition = SimpleNamespace(
            name="Authenticated",
            cli="",
            extras={"set_cookies": cookies},
        )
        matcher = Mock(match=AsyncMock(return_value=condition))
        requeued: dict[str, Any] = {}

        async def capture_requeue(*, item: Item, **_kwargs: Any) -> dict[str, str]:
            requeued["item"] = item
            return {"status": "ok"}

        original_add = add
        with (
            patch(
                "app.features.downloads.runtime.item_adder.Presets.get_instance",
                return_value=Mock(get=Mock(return_value=None)),
            ),
            patch("app.features.downloads.runtime.item_adder.Conditions.get_instance", return_value=matcher),
            patch("app.features.downloads.runtime.item_adder.add", new=capture_requeue),
        ):
            result = await original_add(
                queue=queue,
                item=item,
                entry={"id": "video-1", "duration": 60},
            )

        assert result == {"status": "ok"}
        assert requeued["item"].cookies == cookies
        assert requeued["item"].requeued is True

    @pytest.mark.asyncio
    async def test_condition_replaces_options(self, tmp_path: Path) -> None:
        queue = Mock()
        queue.config = Mock(temp_path=str(tmp_path), ignore_archived_items=False, ytdlp_debug=False)
        queue._notify = Mock()

        item = Item(url="https://example.com/watch?v=test", preset="original", cli="--format worst")
        item.get_ytdlp_opts = Mock(return_value=Mock(get_all=Mock(return_value={})))
        item.get_archive_id = Mock(return_value=None)
        item.get_archive_file = Mock(return_value=None)
        item.is_archived = Mock(return_value=False)

        condition = SimpleNamespace(
            name="Preferred",
            cli="--format best",
            extras={"set_preset": "replacement", "set_cookies": "replacement cookies"},
        )
        matcher = Mock(match=AsyncMock(return_value=condition))
        presets = Mock(
            get=Mock(return_value=SimpleNamespace(folder="", template="")),
            has=Mock(return_value=True),
        )
        requeued: dict[str, Any] = {}

        async def capture_requeue(*, item: Item, **_kwargs: Any) -> dict[str, str]:
            requeued["item"] = item
            return {"status": "ok"}

        original_add = add
        with (
            patch("app.features.downloads.runtime.item_adder.Presets.get_instance", return_value=presets),
            patch("app.features.downloads.runtime.item_adder.Conditions.get_instance", return_value=matcher),
            patch("app.features.downloads.runtime.item_adder.add", new=capture_requeue),
        ):
            result = await original_add(queue=queue, item=item, entry={"id": "video-1", "duration": 60})

        assert result == {"status": "ok"}
        assert requeued["item"].preset == "replacement"
        assert requeued["item"].cli == "--format best"
        assert requeued["item"].cookies == "replacement cookies"
        assert requeued["item"].requeued is True

    @pytest.mark.asyncio
    async def test_add_passes_ignore(self, tmp_path: Path) -> None:
        queue = Mock()
        queue.config = Mock(temp_path=str(tmp_path), ignore_archived_items=False, ytdlp_debug=False)
        queue._notify = Mock()

        item = Item(
            url="https://example.com/watch?v=test",
            preset="default",
            extras={"ignore_conditions": [" 123 ", "Primary", "", " * "]},
        )
        mock_item: Any = item
        mock_item.get_ytdlp_opts = Mock(return_value=Mock(get_all=Mock(return_value={})))
        mock_item.get_archive_id = Mock(return_value=None)
        mock_item.get_archive_file = Mock(return_value=None)
        mock_item.is_archived = Mock(return_value=False)

        matcher = Mock(match=AsyncMock(return_value=None))
        entry = {"id": "video-1", "duration": 60}

        with (
            patch(
                "app.features.downloads.runtime.item_adder.Presets.get_instance",
                return_value=Mock(get=Mock(return_value=None)),
            ),
            patch("app.features.downloads.runtime.item_adder.Conditions.get_instance", return_value=matcher),
            patch("app.features.downloads.runtime.item_adder.ytdlp_reject", return_value=(True, "")),
            patch(
                "app.features.downloads.runtime.item_adder.add_item", new=AsyncMock(return_value={"status": "ok"})
            ) as add_item_mock,
        ):
            result = await add(queue=queue, item=item, entry=entry)

        matcher.match.assert_awaited_once_with(info=entry, ignore_conditions=["123", "Primary", "*"])
        add_item_mock.assert_awaited_once()
        assert result == {"status": "ok"}

    @pytest.mark.asyncio
    async def test_add_coerces_ignore(self, tmp_path: Path) -> None:
        queue = Mock()
        queue.config = Mock(temp_path=str(tmp_path), ignore_archived_items=False, ytdlp_debug=False)
        queue._notify = Mock()

        item = Item(
            url="https://example.com/watch?v=test",
            preset="default",
            extras={"ignore_conditions": [123, "Primary", True, " * "]},
        )
        mock_item: Any = item
        mock_item.get_ytdlp_opts = Mock(return_value=Mock(get_all=Mock(return_value={})))
        mock_item.get_archive_id = Mock(return_value=None)
        mock_item.get_archive_file = Mock(return_value=None)
        mock_item.is_archived = Mock(return_value=False)

        matcher = Mock(match=AsyncMock(return_value=None))
        entry = {"id": "video-1", "duration": 60}

        with (
            patch(
                "app.features.downloads.runtime.item_adder.Presets.get_instance",
                return_value=Mock(get=Mock(return_value=None)),
            ),
            patch("app.features.downloads.runtime.item_adder.Conditions.get_instance", return_value=matcher),
            patch("app.features.downloads.runtime.item_adder.ytdlp_reject", return_value=(True, "")),
            patch("app.features.downloads.runtime.item_adder.add_item", new=AsyncMock(return_value={"status": "ok"})),
        ):
            await add(queue=queue, item=item, entry=entry)

        matcher.match.assert_awaited_once_with(info=entry, ignore_conditions=["123", "Primary", "*"])

    @pytest.mark.asyncio
    async def test_playlist_keeps_parent_ignore(self) -> None:
        captured: dict[str, Any] = {}

        class FakeItem:
            def __init__(self) -> None:
                self.extras = {"ignore_conditions": ["*", "Primary"], "source_name": "Manual"}

            def get_ytdlp_opts(self):
                return Mock(get_all=Mock(return_value={}))

            def new_with(self, **kwargs):
                captured.update(kwargs)
                return SimpleNamespace(extras=kwargs["extras"], url=kwargs["url"])

        queue = Mock(add=AsyncMock(return_value={"status": "ok"}))
        entry = {
            "_type": "playlist",
            "id": "playlist-1",
            "title": "Playlist",
            "extractor": "youtube",
            "entries": [{"_type": "video", "id": "video-1", "title": "Video 1", "url": "https://example.com/v/1"}],
        }

        with patch("app.features.downloads.runtime.playlist_processor.ytdlp_reject", return_value=(True, "")):
            fake: Any = FakeItem()
            result = await process_playlist(queue=queue, entry=entry, item=fake)

        assert result == {"status": "ok"}
        assert captured["url"] == "https://example.com/v/1"
        assert captured["extras"]["ignore_conditions"] == ["*", "Primary"]
        assert captured["extras"]["playlist"] == "Playlist"
        assert "source_name" not in captured["extras"]
        queue.add.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_playlist_keeps_child_urls(self) -> None:
        class FakeItem:
            def __init__(self) -> None:
                self.extras = {}

            def get_ytdlp_opts(self):
                return Mock(get_all=Mock(return_value={}))

            def new_with(self, **kwargs):
                return SimpleNamespace(extras=kwargs["extras"], url=kwargs["url"])

        queue = Mock(add=AsyncMock(return_value={"status": "ok"}))
        entry = {
            "_type": "playlist",
            "id": "playlist-1",
            "title": "Playlist",
            "webpage_url": "https://example.com/page",
            "original_url": "https://example.com/page",
            "entries": [
                {
                    "_type": "video",
                    "id": "video-1",
                    "title": "Video 1",
                    "url": "https://cdn.example/1.mp3",
                    "webpage_url": "https://cdn.example/1.mp3",
                    "original_url": "https://cdn.example/1.mp3",
                    "formats": [{"url": "https://cdn.example/1.mp3", "ext": "mp3"}],
                },
                {
                    "_type": "video",
                    "id": "video-2",
                    "title": "Video 2",
                    "url": "https://cdn.example/2.mp3",
                    "webpage_url": "https://cdn.example/2.mp3",
                    "original_url": "https://cdn.example/2.mp3",
                    "formats": [{"url": "https://cdn.example/2.mp3", "ext": "mp3"}],
                },
            ],
        }

        with patch("app.features.downloads.runtime.playlist_processor.ytdlp_reject", return_value=(True, "")):
            fake: Any = FakeItem()
            result = await process_playlist(queue=queue, entry=entry, item=fake)

        assert result == {"status": "ok"}
        assert queue.add.await_count == 2
        assert [call.kwargs["item"].url for call in queue.add.await_args_list] == [
            "https://cdn.example/1.mp3",
            "https://cdn.example/2.mp3",
        ]
        assert [call.kwargs["entry"]["webpage_url"] for call in queue.add.await_args_list] == [
            "https://cdn.example/1.mp3",
            "https://cdn.example/2.mp3",
        ]
        assert [call.kwargs["entry"]["original_url"] for call in queue.add.await_args_list] == [
            "https://cdn.example/1.mp3",
            "https://cdn.example/2.mp3",
        ]

    @pytest.mark.asyncio
    async def test_playlist_keeps_transparent_entries(self) -> None:
        class FakeItem:
            def __init__(self) -> None:
                self.extras = {}

            def get_ytdlp_opts(self):
                return Mock(get_all=Mock(return_value={}))

            def new_with(self, **kwargs):
                return SimpleNamespace(extras=kwargs["extras"], url=kwargs["url"])

        queue = Mock(add=AsyncMock(return_value={"status": "ok"}))
        transparent = {
            "_type": "url_transparent",
            "ie_key": "VHXEmbed",
            "id": "738153",
            "title": "Yes or No",
            "url": "https://embed.vhx.tv/videos/738153?auth-user-token=short-lived",
            "webpage_url": "https://watch.dropout.tv/game-changer/season:2/videos/yes-or-no",
            "series": "Game Changer",
            "season_number": 2,
            "episode_number": 6,
            "episode": "Yes or No",
        }
        entry = {
            "_type": "playlist",
            "id": "playlist-1",
            "title": "Playlist",
            "entries": [transparent],
        }

        with patch("app.features.downloads.runtime.playlist_processor.ytdlp_reject", return_value=(True, "")):
            fake: Any = FakeItem()
            result = await process_playlist(queue=queue, entry=entry, item=fake)

        assert result == {"status": "ok"}
        queue.add.assert_awaited_once()
        call = queue.add.await_args
        assert call.kwargs["item"].url == "https://watch.dropout.tv/game-changer/season:2/videos/yes-or-no"
        assert call.kwargs["item"].extras["playlist"] == "Playlist"
        assert call.kwargs["entry"] is transparent
