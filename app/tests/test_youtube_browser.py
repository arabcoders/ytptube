from __future__ import annotations

import json
from typing import Any
from unittest.mock import Mock

import pytest
from yt_dlp import YoutubeDL

from app.yt_dlp_plugins.extractor.youtube_browser import CdpDriver, YoutubeBrowserIE

VIDEO_ID = "DWvWBd4ZOCQ"
BOT = {"status": "LOGIN_REQUIRED", "reason": "Sign in to confirm you’re not a bot"}


def _page(streams: dict[str, Any], video_id: str = VIDEO_ID, status: str = "OK") -> str:
    player = {
        "videoDetails": {"videoId": video_id},
        "playabilityStatus": {"status": status},
        "streamingData": streams,
    }
    return f"<script>var ytInitialPlayerResponse = {json.dumps(player)};</script>"


@pytest.fixture
def browser(monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setenv("YTP_BROWSER_URL", "http://browser:9222")
    connect = Mock()
    monkeypatch.setattr(CdpDriver, "connect", connect)
    session = connect.return_value
    session.goto.return_value = 200
    session.response_text.return_value = _page({"hlsManifestUrl": "https://example.com/live.m3u8"})

    with YoutubeDL({"quiet": True, "socket_timeout": 5}, auto_init=False) as ydl:
        ie: Any = YoutubeBrowserIE(ydl)
        ie._jsc_director = Mock(providers={})
        ie._download_ytcfg = Mock(return_value={})
        ie.fetch_po_token = Mock(return_value=None)
        ie._extract_player_response = Mock(return_value={"playabilityStatus": BOT})
        ie.report_warning = Mock()
        yield ie, connect


def _extract(ie: Any, clients: list[str] | None = None) -> list[dict[str, Any]]:
    players, _ = ie._extract_player_responses(clients or ["visionos"], VIDEO_ID, _page({}), "web", {}, False)
    return players


@pytest.mark.parametrize(
    "streams",
    [
        {"hlsManifestUrl": "https://example.com/live.m3u8"},
        {"adaptiveFormats": [{"url": "https://example.com/video"}]},
    ],
)
def test_browser_retry(browser, streams) -> None:
    ie, connect = browser
    session = connect.return_value
    session.response_text.return_value = _page(streams)
    players = _extract(ie)

    session.goto.assert_called_once_with(f"https://www.youtube.com/watch?v={VIDEO_ID}", timeout=5000)
    session.close.assert_called_once_with()
    assert ie._extract_player_response.call_count == 1
    assert players[-1]["streamingData"]["__yt_dlp_client"] == "web"
    assert players[-1]["playabilityStatus"]["status"] == "OK"
    assert ie.ie_key() == "Youtube"
    assert ie.IE_NAME == "youtube"


@pytest.mark.parametrize(
    "options",
    [{"browser": ["0"]}, {"browser": ["false"]}, {"player_client": ["-web"]}, {"webpage_skip": ["player_response"]}],
)
def test_browser_disabled(browser, options) -> None:
    ie, connect = browser
    ie._downloader.params["extractor_args"] = {"youtube": options}
    assert _extract(ie)[-1]["playabilityStatus"] == BOT
    connect.assert_not_called()


@pytest.mark.parametrize("endpoint", [None, "  "])
def test_missing_endpoint(browser, monkeypatch, endpoint) -> None:
    ie, connect = browser
    if endpoint is None:
        monkeypatch.delenv("YTP_BROWSER_URL")
    else:
        monkeypatch.setenv("YTP_BROWSER_URL", endpoint)

    assert _extract(ie)[-1]["playabilityStatus"] == BOT
    connect.assert_not_called()
    ie.report_warning.assert_not_called()


@pytest.mark.parametrize("status", [{"status": "OK"}, {"status": "LOGIN_REQUIRED", "reason": "Confirm your age"}])
def test_other_clients(browser, status) -> None:
    ie, connect = browser
    ie._extract_player_response.side_effect = [{"playabilityStatus": BOT}, {"playabilityStatus": status}]
    assert _extract(ie, ["visionos", "android"])[-1]["playabilityStatus"] == status
    connect.assert_not_called()


@pytest.mark.parametrize(
    "html",
    [
        _page({"hlsManifestUrl": "https://example.com/live.m3u8"}, video_id="other"),
        _page({"hlsManifestUrl": "https://example.com/live.m3u8"}, status="LOGIN_REQUIRED"),
        _page({"serverAbrStreamingUrl": "https://example.com/sabr", "adaptiveFormats": [{"itag": 137}]}),
        "<html>Sign in</html>",
    ],
)
def test_rejected_page(browser, html) -> None:
    ie, connect = browser
    connect.return_value.response_text.return_value = html
    assert _extract(ie)[-1]["playabilityStatus"] == BOT
    connect.return_value.close.assert_called_once_with()


def test_browser_timeout(browser) -> None:
    ie, connect = browser
    connect.return_value.goto.side_effect = TimeoutError("private endpoint")
    assert _extract(ie)[-1]["playabilityStatus"] == BOT
    connect.return_value.close.assert_called_once_with()
    assert "private endpoint" not in str(ie.report_warning.call_args)
