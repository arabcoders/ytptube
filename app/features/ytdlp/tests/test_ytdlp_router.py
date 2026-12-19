from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, Mock

import pytest

from app.features.conditions.service import Conditions
from app.features.ytdlp import router
from app.features.ytdlp.utils import arg_converter
from app.library.config import Config
from app.library.encoder import Encoder
from app.tests.helpers import url_for


class _Cache:
    def __init__(self, value: dict[str, Any] | None = None) -> None:
        self.keys: list[str] = []
        self.value = value
        self.key: str | None = None

    def hash(self, value: str) -> str:
        self.keys.append(value)
        return value

    def has(self, key: str) -> bool:
        return self.value is not None and (self.key is None or self.key == key)

    def get(self, _key: str) -> dict[str, Any] | None:
        return self.value

    def set(self, *, key: str, value: dict[str, Any], ttl: int) -> None:
        self.key = key
        self.value = value


class _Presets:
    def get(self, _name: str) -> bool:
        return True


class _Options:
    def __init__(self, wait: str | None = None, archive: str | None = None) -> None:
        self.wait = wait
        self.archive = archive
        self.cli = ""

    def preset(self, _name: str) -> _Options:
        return self

    def add_cli(self, cli: str, **_kwargs: Any) -> _Options:
        self.cli = cli
        return self

    def get_all(self) -> dict[str, Any]:
        opts: dict[str, Any] = {"noplaylist": True}
        opts.update(arg_converter(self.cli, level=True) if self.cli else {})
        if self.archive is not None:
            opts["download_archive"] = self.archive
        if self.wait is not None:
            opts["extractor_args"] = {"generic": {"wait": [self.wait]}}
        return opts


@pytest.fixture(autouse=True)
def url_matcher(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    matcher = AsyncMock(return_value=None)
    monkeypatch.setattr(Conditions, "get_instance", lambda: Mock(match_url=matcher))
    return matcher


@pytest.mark.asyncio
async def test_command_without_console(monkeypatch: pytest.MonkeyPatch, test_client) -> None:
    config = Config.get_instance()
    monkeypatch.setattr(config, "console_enabled", False)
    monkeypatch.setattr(router.YTDLPCli, "_get_presets", staticmethod(dict))

    async def handler(request):
        return await router.make_command(request, config, Encoder())

    client = await test_client({"make_command": handler})
    data = {"url": "https://example.com/video", "cli": "--write-subs"}
    response = await client.post(url_for("make_command"), json=data)
    assert response.status == 200
    command = (await response.json())["command"]
    assert "--write-subs" in command
    assert data["url"] in command

    preview = await client.post(url_for("make_command", query={"full": "true"}), json=data)
    assert preview.status == 200
    result = await preview.json()
    assert result["command"] == command
    assert result["ytdlp"]["writesubtitles"] is True


@pytest.mark.asyncio
async def test_info_condition_proxy(monkeypatch: pytest.MonkeyPatch, test_client, url_matcher: AsyncMock) -> None:
    rule = SimpleNamespace(cli="--geo-verification-proxy http://proxy.example:3128")
    url_matcher.return_value = rule
    fetch = AsyncMock(return_value=({"id": "video", "title": "Video"}, []))
    cache = _Cache()
    monkeypatch.setattr(router, "validate_url", lambda *_args: True)
    monkeypatch.setattr(router.Presets, "get_instance", lambda: _Presets())
    monkeypatch.setattr(router.YTDLPOpts, "get_instance", _Options)
    monkeypatch.setattr(router, "fetch_info", fetch)

    async def handler(request):
        return await router.get_info(request, cache, SimpleNamespace(default_preset="default"))

    client = await test_client({"get_info": handler})
    query = {"url": "https://example.com/video"}
    response = await client.get(url_for("get_info", query=query))
    assert response.status == 200
    first_key = (await response.json())["_cached"]["key"]
    assert fetch.await_args is not None
    assert fetch.await_args.kwargs["config"]["geo_verification_proxy"] == "http://proxy.example:3128"

    rule.cli = "--geo-verification-proxy http://other-proxy.example:3128"
    response = await client.get(url_for("get_info", query=query))
    assert response.status == 200
    assert (await response.json())["_cached"]["key"] != first_key
    assert fetch.await_count == 2
    assert fetch.await_args.kwargs["config"]["geo_verification_proxy"] == "http://other-proxy.example:3128"


@pytest.mark.parametrize(
    ("target", "valid"),
    [
        ("ytsearch:cats", True),
        ("scsearch10:foo, bar", True),
        ("ytsearch:   ", False),
        ("ytsearch01:cats", False),
        ("ytsearch0:cats", False),
        ("ytsearch100:cats", True),
        ("ytsearch101:cats", False),
        ("ytsearchall:cats", False),
        ("unknownsearch:cats", False),
    ],
)
def test_search_target_validation(monkeypatch: pytest.MonkeyPatch, target: str, valid: bool) -> None:
    monkeypatch.setattr(router, "_search_keys", lambda: frozenset({"ytsearch", "scsearch"}))

    if valid:
        router._validate_search_target(target)
    else:
        with pytest.raises(ValueError):
            router._validate_search_target(target)


@pytest.mark.asyncio
async def test_info_preserves_entries(monkeypatch: pytest.MonkeyPatch, test_client) -> None:
    info = {
        "_type": "playlist",
        "title": "Playlist",
        "entries": [{"url": "https://example.com/video", "title": "Video"}],
    }
    fetch = AsyncMock(return_value=(info, []))
    cache = _Cache()
    config = SimpleNamespace(default_preset="default")

    monkeypatch.setattr(router, "validate_url", lambda *_args: True)
    monkeypatch.setattr(router.Presets, "get_instance", lambda: _Presets())
    monkeypatch.setattr(router.YTDLPOpts, "get_instance", lambda: _Options(archive="archive.txt"))
    monkeypatch.setattr(router, "fetch_info", fetch)

    async def handler(request):
        return await router.get_info(request, cache, config)

    client = await test_client({"get_info": handler})
    response = await client.get(url_for("get_info", query={"url": "https://example.com/playlist", "entries": "true"}))

    assert response.status == 200
    entries = (await response.json())["entries"]
    assert entries[0]["url"] == info["entries"][0]["url"]
    assert entries[0]["is_archived"] is False
    call = fetch.await_args
    assert call is not None
    assert call.kwargs["sanitize_info"] is False
    assert "noplaylist" not in call.kwargs["config"]
    assert call.kwargs["config"]["extract_flat"] == "in_playlist"
    assert call.kwargs["config"]["skip_download"] is True
    assert call.kwargs["config"]["extractor_args"]["generic"]["wait"] == ["10"]
    assert cache.keys[0].endswith(":entries")


@pytest.mark.asyncio
async def test_info_accepts_search(monkeypatch: pytest.MonkeyPatch, test_client) -> None:
    fetch = AsyncMock(return_value=({"title": "Search result"}, []))
    config = SimpleNamespace(default_preset="default")

    def reject_http(url: str) -> None:
        raise ValueError(f"invalid URL: {url}")

    monkeypatch.setattr(router, "validate_url", reject_http)
    monkeypatch.setattr(router, "_search_keys", lambda: frozenset({"pluginsearch"}))
    monkeypatch.setattr(router.Presets, "get_instance", lambda: _Presets())
    monkeypatch.setattr(router.YTDLPOpts, "get_instance", lambda: _Options())
    monkeypatch.setattr(router, "fetch_info", fetch)

    async def handler(request):
        return await router.get_info(request, _Cache(), config)

    client = await test_client({"get_info": handler})
    response = await client.get(url_for("get_info", query={"url": "pluginsearch2:cats"}))

    assert response.status == 200
    assert fetch.await_args is not None
    assert fetch.await_args.kwargs["url"] == "pluginsearch2:cats"


@pytest.mark.asyncio
async def test_info_refreshes_archive(monkeypatch: pytest.MonkeyPatch, test_client) -> None:
    cached = {
        "entries": [{"id": "abc", "ie_key": "YouTube", "url": "https://example.com/video"}],
        "_cached": {"ttl": 300, "expires": 9999999999},
    }
    cache = _Cache(cached)
    config = SimpleNamespace(default_preset="default")

    monkeypatch.setattr(router, "validate_url", lambda *_args: True)
    monkeypatch.setattr(router.Presets, "get_instance", lambda: _Presets())
    monkeypatch.setattr(router.YTDLPOpts, "get_instance", lambda: _Options(archive="archive.txt"))
    monkeypatch.setattr(router, "archive_read", lambda _file, ids: ids)

    async def handler(request):
        return await router.get_info(request, cache, config)

    client = await test_client({"get_info": handler})
    response = await client.get(url_for("get_info", query={"url": "https://example.com/playlist", "entries": "true"}))

    entry = (await response.json())["entries"][0]
    assert entry["archive_id"] == "youtube abc"
    assert entry["is_archived"] is True
    assert cached["entries"][0].get("is_archived") is None


@pytest.mark.asyncio
@pytest.mark.parametrize(("wait", "expected"), [("3", "3"), ("30", "10")])
async def test_info_caps_browser_wait(
    monkeypatch: pytest.MonkeyPatch,
    wait: str,
    expected: str,
    test_client,
) -> None:
    fetch = AsyncMock(return_value=({"title": "Playlist", "entries": []}, []))
    config = SimpleNamespace(default_preset="default")

    monkeypatch.setattr(router, "validate_url", lambda *_args: True)
    monkeypatch.setattr(router.Presets, "get_instance", lambda: _Presets())
    monkeypatch.setattr(router.YTDLPOpts, "get_instance", lambda: _Options(wait))
    monkeypatch.setattr(router, "fetch_info", fetch)

    async def handler(request):
        return await router.get_info(request, _Cache(), config)

    client = await test_client({"get_info": handler})
    response = await client.get(url_for("get_info", query={"url": "https://example.com/playlist", "entries": "true"}))

    assert response.status == 200
    call = fetch.await_args
    assert call is not None
    assert call.kwargs["config"]["extractor_args"]["generic"]["wait"] == [expected]
