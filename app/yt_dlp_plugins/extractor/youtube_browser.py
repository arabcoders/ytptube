from __future__ import annotations

import multiprocessing
import os
from typing import Any, override

from yt_dlp.extractor.youtube import YoutubeIE
from yt_dlp.utils import traverse_obj

from .generic_browser import CdpDriver


class YoutubeBrowserIE(YoutubeIE, plugin_name="browser"):
    @staticmethod
    def _bot_check(player: dict[str, Any]) -> bool:
        status = player.get("playabilityStatus") or {}
        return status.get("status") == "LOGIN_REQUIRED" and "not a bot" in str(status.get("reason")).lower()

    @staticmethod
    def _usable_player(player: dict[str, Any], video_id: str) -> bool:
        if (
            traverse_obj(player, ("videoDetails", "videoId")) != video_id
            or traverse_obj(player, ("playabilityStatus", "status")) != "OK"
        ):
            return False

        streams = player.get("streamingData") or {}
        if streams.get("hlsManifestUrl") or streams.get("dashManifestUrl"):
            return True
        return any(
            fmt.get("url") or fmt.get("signatureCipher")
            for fmt in traverse_obj(streams, (("formats", "adaptiveFormats"), ..., {dict}))
        )

    def _browser_page(self, endpoint: str, video_id: str) -> str | None:
        timeout = self.get_param("socket_timeout")
        timeout_ms = int(timeout * 1000) if timeout and timeout > 0 else 30000
        reuse = bool(getattr(multiprocessing.current_process(), "_ytptube_extractor_worker", False))
        session = CdpDriver.connect(endpoint, timeout_ms, reuse=reuse)
        try:
            page = session.get_page()
            # The original document contains the player response. Avoid starting playback.
            page.route(
                "**/*", lambda route: route.continue_() if route.request.resource_type == "document" else route.abort()
            )
            if session.goto(f"https://www.youtube.com/watch?v={video_id}", timeout=timeout_ms) == 200:
                return session.response_text()
            return None
        finally:
            session.close()

    @override
    def _extract_player_responses(
        self,
        clients: list[str],
        video_id: str,
        webpage: str | None,
        webpage_client: str,
        webpage_ytcfg: dict[str, Any],
        is_premium_subscriber: bool,
    ) -> tuple[list[dict[str, Any]], dict[str, str]]:
        original = super()._extract_player_responses(
            clients, video_id, webpage, webpage_client, webpage_ytcfg, is_premium_subscriber
        )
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

        self.to_screen(f"{video_id}: Retrying the YouTube watch page in the configured browser")
        try:
            html = self._browser_page(endpoint, video_id)
            if not html:
                return original
            player = self._search_json(
                self._YT_INITIAL_PLAYER_RESPONSE_RE, html, "browser player response", video_id, default={}
            )
            if not self._usable_player(player, video_id):
                self.report_warning("The browser returned no usable player response for this video.", video_id)
                return original

            config = self.extract_ytcfg(video_id, html) or self._get_default_ytcfg("web")
            return super()._extract_player_responses(["web"], video_id, html, "web", config, is_premium_subscriber)
        except Exception as exc:
            self.report_warning(f"YouTube browser fallback failed ({type(exc).__name__}).", video_id)
            return original


# Keep extractor-based presets and output templates working even when the plugin is installed.
YoutubeBrowserIE.IE_NAME = YoutubeIE.IE_NAME
