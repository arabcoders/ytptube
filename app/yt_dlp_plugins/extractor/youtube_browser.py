from __future__ import annotations

import inspect
import json
import multiprocessing
import os
import time
from typing import Any, override

from yt_dlp import downloader
from yt_dlp.extractor.youtube import YoutubeIE
from yt_dlp.utils import traverse_obj

from .generic_browser import CdpDriver

HAS_SABR = "sabr" in getattr(downloader, "PROTOCOL_MAP", {})

PLAYER_JS = """({videoId, sabr}) => {
    const player = document.getElementById('movie_player')?.getPlayerResponse?.();
    if (player?.videoDetails?.videoId !== videoId || player.playabilityStatus?.status !== 'OK') {
        return false;
    }
    const streams = player.streamingData;
    if (!streams) return false;
    const formats = [...(streams.formats || []), ...(streams.adaptiveFormats || [])];
    if (streams.hlsManifestUrl || streams.dashManifestUrl || (sabr && streams.serverAbrStreamingUrl)
        || formats.some(f => f.url || f.signatureCipher)) {
        return player;
    }
    return false;
}"""


class YoutubeBrowserIE(YoutubeIE, plugin_name="browser"):
    @staticmethod
    def _bot_check(player: dict[str, Any]) -> bool:
        status = player.get("playabilityStatus") or {}
        return status.get("status") == "LOGIN_REQUIRED" and "not a bot" in str(status.get("reason")).lower()

    @staticmethod
    def _player_error(player: dict[str, Any], video_id: str) -> str | None:
        if not player:
            return "missing player response"
        status = traverse_obj(player, ("playabilityStatus", "status"))
        if status != "OK":
            return f"playability status {status or 'unknown'}"
        if traverse_obj(player, ("videoDetails", "videoId")) != video_id:
            return "video ID mismatch"

        streams = player.get("streamingData") or {}
        if streams.get("hlsManifestUrl") or streams.get("dashManifestUrl"):
            return None
        if any(
            fmt.get("url") or fmt.get("signatureCipher")
            for fmt in traverse_obj(streams, (("formats", "adaptiveFormats"), ..., {dict}))
        ):
            return None
        if streams.get("serverAbrStreamingUrl"):
            return None if HAS_SABR else "SABR only"
        return "no stream URLs or manifests"

    def _browser_page(self, endpoint: str, video_id: str) -> str | None:
        timeout = self.get_param("socket_timeout")
        timeout_ms = max(1, int(timeout * 1000)) if timeout and timeout > 0 else 30000
        reuse = bool(getattr(multiprocessing.current_process(), "_ytptube_extractor_worker", False))
        session = CdpDriver.connect(endpoint, timeout_ms, reuse=reuse)
        try:
            page = session.get_page()
            page.add_init_script("document.addEventListener('play', e => { e.target.muted = true; }, true)")
            deadline = time.monotonic() + timeout_ms / 1000
            status = session.goto(f"https://www.youtube.com/watch?v={video_id}", timeout=timeout_ms)
            if status != 200:
                self.report_warning(f"Browser watch page returned HTTP {status}.", video_id)
                return None

            html = session.response_text() or ""
            initial = self._search_json(
                self._YT_INITIAL_PLAYER_RESPONSE_RE, html, "browser player response", video_id, default={}
            )
            if not (reason := self._player_error(initial, video_id)):
                return html

            from playwright.sync_api import TimeoutError as PlaywrightTimeout

            self.write_debug(f"{video_id}: Initial browser response: {reason}. Waiting for the player.")
            remaining = max(1, int((deadline - time.monotonic()) * 1000))
            try:
                options = {"videoId": video_id, "sabr": HAS_SABR}
                player = page.wait_for_function(PLAYER_JS, arg=options, timeout=remaining).json_value()
            except PlaywrightTimeout:
                player = page.evaluate("() => document.getElementById('movie_player')?.getPlayerResponse?.() || {}")

            if error := self._player_error(player, video_id):
                self.report_warning(f"Browser extraction failed (initial: {reason}, player: {error}).", video_id)
                return None

            # yt-dlp reads the first assignment and uses the watch page for the web client configuration.
            return f"var ytInitialPlayerResponse = {json.dumps(player)};\n{html}"
        finally:
            session.close()

    @override
    def _extract_player_responses(self, *args: Any, **kwargs: Any) -> tuple[list[dict[str, Any]], dict[str, str]]:
        extract = super()._extract_player_responses
        original = extract(*args, **kwargs)
        endpoint = os.environ.get("YTP_BROWSER_URL", "").strip()
        if (
            not endpoint
            or any(value in {"0", "false", "no", "off"} for value in self._configuration_arg("browser"))
            or "-web" in self._configuration_arg("player_client")
            or "webpage" in self._configuration_arg("player_skip")
            or "player_response" in self._skipped_webpage_data
        ):
            return original

        # yt-dlp also includes a metadata-only copy of the initial response.
        players = [pr for pr in original[0] if pr.get("streamingData") is not None]
        if not players or not all(self._bot_check(pr) for pr in players):
            return original

        video_id = None
        try:
            # Preserve branch-specific arguments even when yt-dlp changes their order.
            call = inspect.signature(extract).bind(*args, **kwargs)
            video_id = call.arguments["video_id"]
            self.to_screen(f"{video_id}: Retrying the YouTube watch page in the configured browser")
            html = self._browser_page(endpoint, video_id)
            if not html:
                return original
            config = self.extract_ytcfg(video_id, html) or self._get_default_ytcfg("web")
            call.arguments.update(clients=["web"], webpage=html, webpage_client="web", webpage_ytcfg=config)
            return extract(*call.args, **call.kwargs)
        except Exception as exc:
            self.report_warning(f"YouTube browser fallback failed ({type(exc).__name__}).", video_id)
            return original


# Keep extractor-based presets and output templates working even when the plugin is installed.
YoutubeBrowserIE.IE_NAME = YoutubeIE.IE_NAME
