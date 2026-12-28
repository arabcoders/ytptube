from __future__ import annotations

import json
from typing import Any
from unittest.mock import Mock

import pytest
from playwright.sync_api import TimeoutError as PlaywrightTimeout
from yt_dlp import YoutubeDL
from yt_dlp.extractor.youtube import YoutubeIE

from app.yt_dlp_plugins.extractor import youtube_browser
from app.yt_dlp_plugins.extractor.youtube_browser import CdpDriver, YoutubeBrowserIE

VIDEO_ID = "DWvWBd4ZOCQ"
BOT = {"status": "LOGIN_REQUIRED", "reason": "Sign in to confirm you’re not a bot"}


def _player(streams: dict[str, Any], video_id: str = VIDEO_ID, status: str = "OK") -> dict[str, Any]:
    return {
        "videoDetails": {"videoId": video_id},
        "playabilityStatus": {"status": status},
        "streamingData": streams,
    }


def _page(streams: dict[str, Any], video_id: str = VIDEO_ID, status: str = "OK") -> str:
    return f"<script>var ytInitialPlayerResponse = {json.dumps(_player(streams, video_id, status))};</script>"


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
        ie._download_initial_webpage = Mock(return_value=_page({}))
        ie._download_initial_data = Mock(return_value={})
        ie._download_ytcfg = Mock(return_value={})
        ie.fetch_po_token = Mock(return_value=None)
        ie._extract_player_response = Mock(return_value={"playabilityStatus": BOT})
        ie.report_warning = Mock()
        yield ie, connect


def _extract(ie: Any, clients: list[str] | None = None) -> list[dict[str, Any]]:
    url = f"https://www.youtube.com/watch?v={VIDEO_ID}"
    ie._get_requested_clients = Mock(return_value=clients or ["visionos"])
    *_, players, _ = ie._initial_extract(url, {}, url, "web", VIDEO_ID)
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
    session.get_page.return_value.wait_for_function.assert_not_called()
    session.close.assert_called_once_with()
    assert ie._extract_player_response.call_count == 1
    assert players[-1]["streamingData"]["__yt_dlp_client"] == "web"
    assert players[-1]["playabilityStatus"]["status"] == "OK"
    assert ie.ie_key() == "Youtube"
    assert ie.IE_NAME == "youtube"


def test_branch_arguments(browser, monkeypatch: pytest.MonkeyPatch) -> None:
    ie, connect = browser
    calls = []

    def extract(self, clients, video_id, token, webpage, webpage_client, webpage_ytcfg, *, premium):
        calls.append((clients, video_id, token, webpage, webpage_client, webpage_ytcfg, premium))
        if clients == ["web"]:
            return [{"playabilityStatus": {"status": "OK"}}], {}
        return [{"playabilityStatus": BOT, "streamingData": {}}], {}

    monkeypatch.setattr(YoutubeIE, "_extract_player_responses", extract)
    ie.extract_ytcfg = Mock(return_value={"client": "web"})
    players, _ = ie._extract_player_responses(["visionos"], VIDEO_ID, "token", None, "tv", {}, premium=True)

    assert players[-1]["playabilityStatus"]["status"] == "OK"
    assert calls == [
        (["visionos"], VIDEO_ID, "token", None, "tv", {}, True),
        (["web"], VIDEO_ID, "token", connect.return_value.response_text.return_value, "web", {"client": "web"}, True),
    ]


def test_sabr_page(browser, monkeypatch: pytest.MonkeyPatch) -> None:
    ie, connect = browser
    monkeypatch.setattr(youtube_browser, "HAS_SABR", True)
    streams = {"serverAbrStreamingUrl": "https://example.com/sabr", "adaptiveFormats": [{"itag": 137}]}
    connect.return_value.response_text.return_value = _page(streams)

    assert _extract(ie)[-1]["streamingData"]["serverAbrStreamingUrl"] == streams["serverAbrStreamingUrl"]
    connect.return_value.get_page.return_value.wait_for_function.assert_not_called()


@pytest.mark.parametrize("sabr", [True, False])
def test_running_player(browser, monkeypatch: pytest.MonkeyPatch, sabr: bool) -> None:
    ie, connect = browser
    monkeypatch.setattr(youtube_browser, "HAS_SABR", sabr)
    session = connect.return_value
    session.response_text.return_value = _page({}, status="LOGIN_REQUIRED")
    page = session.get_page.return_value
    streams = (
        {"serverAbrStreamingUrl": "https://example.com/sabr"}
        if sabr
        else {"formats": [{"itag": 18, "url": "https://example.com/video.mp4"}]}
    )
    page.wait_for_function.return_value.json_value.return_value = _player(streams)
    clock = Mock()
    clock.monotonic.side_effect = [100.0, 101.25]
    monkeypatch.setattr("app.yt_dlp_plugins.extractor.youtube_browser.time", clock)

    players = _extract(ie)

    assert page.wait_for_function.call_args.kwargs == {"arg": {"videoId": VIDEO_ID, "sabr": sabr}, "timeout": 3750}
    if sabr:
        assert players[-1]["streamingData"]["serverAbrStreamingUrl"] == "https://example.com/sabr"
    else:
        assert players[-1]["streamingData"]["formats"][0]["url"] == "https://example.com/video.mp4"
    assert players[-1]["streamingData"]["__yt_dlp_client"] == "web"
    assert ie._extract_player_response.call_count == 1
    session.close.assert_called_once_with()


def test_wrong_video(browser) -> None:
    ie, connect = browser
    session = connect.return_value
    session.response_text.return_value = "<html></html>"
    page = session.get_page.return_value
    page.wait_for_function.return_value.json_value.return_value = _player(
        {"hlsManifestUrl": "https://example.com/other.m3u8"}, video_id="other"
    )

    assert _extract(ie)[-1]["playabilityStatus"] == BOT
    assert "video ID mismatch" in ie.report_warning.call_args.args[0]
    session.close.assert_called_once_with()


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
    ("html", "reason"),
    [
        (_page({"hlsManifestUrl": "https://example.com/live.m3u8"}, video_id="other"), "video ID mismatch"),
        (_page({}, status="LOGIN_REQUIRED"), "playability status LOGIN_REQUIRED"),
        (_page({"serverAbrStreamingUrl": "https://example.com/sabr", "adaptiveFormats": [{"itag": 137}]}), "SABR only"),
        ("<html>Sign in</html>", "missing player response"),
    ],
)
def test_rejected_page(browser, html, reason, monkeypatch: pytest.MonkeyPatch) -> None:
    ie, connect = browser
    monkeypatch.setattr(youtube_browser, "HAS_SABR", False)
    connect.return_value.response_text.return_value = html
    page = connect.return_value.get_page.return_value
    page.wait_for_function.side_effect = PlaywrightTimeout("private endpoint")
    page.evaluate.return_value = _player({})
    assert _extract(ie)[-1]["playabilityStatus"] == BOT
    assert f"initial: {reason}, player: no stream URLs or manifests" in ie.report_warning.call_args.args[0]
    connect.return_value.close.assert_called_once_with()


def test_browser_timeout(browser) -> None:
    ie, connect = browser
    connect.return_value.goto.side_effect = TimeoutError("private endpoint")
    assert _extract(ie)[-1]["playabilityStatus"] == BOT
    connect.return_value.close.assert_called_once_with()
    assert "private endpoint" not in str(ie.report_warning.call_args)
