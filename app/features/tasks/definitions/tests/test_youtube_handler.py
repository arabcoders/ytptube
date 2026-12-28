from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest

from app.features.tasks.definitions.handlers.youtube import YoutubeHandler
from app.features.tasks.definitions.results import HandleTask, TaskFailure, TaskResult


class DummyOpts:
    def __init__(self, data):
        self._data = data

    def get_all(self):
        return self._data


@pytest.mark.parametrize(("url", "expected"), YoutubeHandler.tests())
@pytest.mark.asyncio
async def test_can_handle(url: str, expected: bool) -> None:
    task = HandleTask(id=1, name="Test", url=url, preset="default")
    assert await YoutubeHandler.can_handle(task) is expected


@pytest.mark.parametrize(
    ("path", "query"),
    [
        ("channel/UCabcdefghijklmnopqrstuv", "channel_id=UCabcdefghijklmnopqrstuv"),
        ("channel/UCabcdefghijklmnopqrstuv/videos", "playlist_id=UULFabcdefghijklmnopqrstuv"),
        ("channel/UCabcdefghijklmnopqrstuv/shorts/", "playlist_id=UUSHabcdefghijklmnopqrstuv"),
        ("channel/UCabcdefghijklmnopqrstuv/streams?view=2#live", "playlist_id=UULVabcdefghijklmnopqrstuv"),
        ("playlist?list=PLabc_123-xyz&index=3", "playlist_id=PLabc_123-xyz"),
        ("watch?v=abc123&list=PLabc_123-xyz&index=3", "playlist_id=PLabc_123-xyz"),
    ],
)
@pytest.mark.asyncio
async def test_feed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, path: str, query: str) -> None:
    feed = """
    <feed xmlns='http://www.w3.org/2005/Atom' xmlns:yt='http://www.youtube.com/xml/schemas/2015' xmlns:media='http://search.yahoo.com/mrss/'>
      <entry>
        <yt:videoId>abc123</yt:videoId>
        <title>First Video</title>
        <media:group><media:description>YouTube description</media:description></media:group>
        <published>2024-01-01T00:00:00Z</published>
      </entry>
      <entry>
        <yt:videoId>def456</yt:videoId>
        <title>Second Video</title>
        <published>2024-01-02T00:00:00Z</published>
      </entry>
    </feed>
    """.strip()

    feed_url = f"https://www.youtube.com/feeds/videos.xml?{query}"
    request = AsyncMock(return_value=httpx.Response(200, text=feed, request=httpx.Request("GET", feed_url)))
    opts = {"download_archive": str(tmp_path / "archive.txt")}
    monkeypatch.setattr(YoutubeHandler, "request", request)
    monkeypatch.setattr(HandleTask, "get_ytdlp_opts", lambda _: DummyOpts(opts))

    task = HandleTask(
        id=1,
        name="Inspect",
        url=f"https://www.youtube.com/{path}",
        preset="default",
    )

    result = await YoutubeHandler.inspect(task)

    assert isinstance(result, TaskResult)
    request.assert_awaited_once_with(url=feed_url, ytdlp_opts=opts)
    assert result.metadata["feed_url"] == feed_url
    assert len(result.items) == 2
    first = result.items[0]
    assert first.url == "https://www.youtube.com/watch?v=abc123"
    assert first.title == "First Video"
    assert first.description == "YouTube description"
    assert first.metadata.get("published") == "2024-01-01T00:00:00Z"
    assert result.metadata.get("entry_count") == 2


@pytest.mark.asyncio
async def test_missing_tab(monkeypatch: pytest.MonkeyPatch) -> None:
    task = HandleTask(id=1, name="Streams", url="https://youtube.com/channel/UCabcdefghijklmnopqrstuv/streams")
    feed_url = "https://www.youtube.com/feeds/videos.xml?playlist_id=UULVabcdefghijklmnopqrstuv"
    request = AsyncMock(return_value=httpx.Response(404, request=httpx.Request("GET", feed_url)))
    monkeypatch.setattr(YoutubeHandler, "request", request)
    monkeypatch.setattr(HandleTask, "get_ytdlp_opts", lambda _: DummyOpts({}))

    result = await YoutubeHandler.inspect(task)

    assert isinstance(result, TaskFailure)
    assert "streams" in result.message
    assert "404" in result.message
    request.assert_awaited_once_with(url=feed_url, ytdlp_opts={})
