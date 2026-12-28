import asyncio
import json
import importlib
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.library.config import Config
from app.library.cache import Cache
from app.library.encoder import Encoder
from app.library.UpdateChecker import UpdateChecker
from app.routes.api.system import (
    check_updates,
    shutdown_system,
    system_config,
    system_diagnostics,
    system_folders,
    system_limits,
)
from app.routes.api import system
from app.library.router import ROUTES
from app.tests.helpers import set_test_env, url_for


@dataclass
class DummyInfo:
    extractor: str | None

    def get_extractor(self) -> str | None:
        return self.extractor


@dataclass
class DummyDownload:
    info: DummyInfo
    is_live: bool = False
    _started: bool = False

    def started(self) -> bool:
        return self._started


class DummyPool:
    def __init__(self, active: dict[str, DummyDownload] | None = None, paused: bool = False):
        self._active = active or {}
        self._paused = paused

    def get_active_downloads(self) -> dict[str, DummyDownload]:
        return self._active.copy()

    def is_paused(self) -> bool:
        return self._paused


class DummyStore:
    def __init__(self, items: dict[str, DummyDownload] | None = None):
        self._items = items or {}

    def items(self):
        return self._items.items()


class DummyQueue:
    def __init__(self, active: dict[str, DummyDownload] | None = None, queued: dict[str, DummyDownload] | None = None):
        self.pool = DummyPool(active=active)
        self.queue = DummyStore(items=queued)

    def is_paused(self) -> bool:
        return self.pool.is_paused()


class TestShutdownEndpoint:
    @pytest.mark.asyncio
    async def test_shutdown_schedules_exit(self) -> None:
        config = MagicMock(is_native=True)
        loop = MagicMock()

        with patch("app.routes.api.system.asyncio.get_running_loop", return_value=loop):
            response = await shutdown_system(config, Encoder())

        assert response.status == 200
        loop.call_later.assert_called_once()
        delay, callback = loop.call_later.call_args.args
        assert delay == 0.5
        with pytest.raises(system.GracefulExit):
            callback()


class TestCheckUpdatesEndpoint:
    def setup_method(self):
        if "system.check_updates" not in ROUTES.get("http", {}):
            importlib.reload(system)
        Config._reset_singleton()
        UpdateChecker._reset_singleton()

    @pytest.mark.asyncio
    async def test_check_updates_disabled(self, test_client):
        config = Config.get_instance()
        config.check_for_updates = False
        encoder = Encoder()
        update_checker = UpdateChecker.get_instance()

        async def handler(request):
            return await check_updates(config, encoder, update_checker)

        client = await test_client({"system.check_updates": handler})
        response = await client.post(url_for("system.check_updates"))

        assert 200 == response.status
        body = await response.read()
        assert b"disabled" in body.lower()

    @pytest.mark.asyncio
    async def test_updates_current(self, test_client):
        config = Config.get_instance()
        config.check_for_updates = True
        config.app_version = "v1.0.0"
        encoder = Encoder()
        update_checker = UpdateChecker.get_instance()

        with patch.object(update_checker, "check_for_updates", new_callable=AsyncMock) as mock_check:
            mock_check.return_value = (("up_to_date", None), ("up_to_date", None))

            async def handler(request):
                return await check_updates(config, encoder, update_checker)

            client = await test_client({"system.check_updates": handler})
            response = await client.post(url_for("system.check_updates"))

            assert 200 == response.status
            body = await response.text()
            assert "up_to_date" in body
            assert mock_check.called

    @pytest.mark.asyncio
    async def test_check_updates_update_available(self, test_client):
        config = Config.get_instance()
        config.check_for_updates = True
        config.app_version = "v1.0.0"
        encoder = Encoder()
        update_checker = UpdateChecker.get_instance()

        with patch.object(update_checker, "check_for_updates", new_callable=AsyncMock) as mock_check:
            mock_check.return_value = (("update_available", "v1.0.5"), ("up_to_date", None))

            async def handler(request):
                return await check_updates(config, encoder, update_checker)

            client = await test_client({"system.check_updates": handler})
            response = await client.post(url_for("system.check_updates"))

            assert 200 == response.status
            body = await response.text()
            assert "v1.0.5" in body
            assert "update_available" in body


class TestSystemConfigEndpoint:
    def setup_method(self):
        if "system.configuration" not in ROUTES.get("http", {}):
            importlib.reload(system)
        Config._reset_singleton()

    @pytest.mark.parametrize(
        ("state", "channel", "revision"),
        [
            (None, "", ""),
            ({"channel": "nightly", "version": "2026.12.12"}, "nightly", ""),
            ({"channel": "yt-dlp/yt-dlp@master", "revision": "abc12345"}, "yt-dlp/yt-dlp@master", "abc12345"),
        ],
    )
    def test_installed_channel(self, tmp_path, monkeypatch, state, channel, revision) -> None:
        monkeypatch.setenv("YTP_YTDLP_VERSION", "master")
        if state:
            (tmp_path / ".yt-dlp-channel.json").write_text(json.dumps(state))
        with patch("app.library.config.find_spec", return_value=MagicMock(origin=tmp_path / "yt_dlp" / "__init__.py")):
            app = Config.get_instance().frontend()

        assert app["ytdlp_channel"] == channel
        assert app["ytdlp_revision"] == revision

    @pytest.mark.asyncio
    async def test_excludes_queue(self, test_client) -> None:
        config = Config.get_instance()
        encoder = Encoder()
        queue = MagicMock()
        queue.is_paused.return_value = False
        queue.done.get_total_count = AsyncMock(return_value=0)

        with (
            patch("app.features.dl_fields.service.DLFields.get_instance") as mock_dlfields,
            patch("app.features.settings.service.Settings.get_instance") as settings,
            patch("app.features.presets.service.Presets.get_instance") as mock_presets,
        ):
            settings.return_value.get_group = AsyncMock(
                return_value={"values": {"attempts": 3, "delay": 1, "fresh": True}}
            )
            dl_fields = MagicMock()
            dl_fields.get_all_serialized = AsyncMock(return_value=[])
            mock_dlfields.return_value = dl_fields

            presets = MagicMock()
            presets.get_all.return_value = []
            mock_presets.return_value = presets

            async def handler(request):
                return await system_config(queue, config, encoder)

            client = await test_client({"system.configuration": handler})
            response = await client.get(url_for("system.configuration"))

        assert response.status == 200
        body = await response.json()
        assert "queue" not in body
        assert body["app"]["retry"] == 3
        assert body["app"]["retry_fresh"] is True
        queue.get.assert_not_called()


class TestSystemLimitsEndpoint:
    def setup_method(self):
        if "system.limits" not in ROUTES.get("http", {}):
            importlib.reload(system)
        Config._reset_singleton()

    @pytest.mark.asyncio
    async def test_system_limits_public(self, test_client):
        config = Config.get_instance()
        config.max_workers = 10
        config.max_workers_per_extractor = 3
        config.extract_info_concurrency = 4
        config.extract_info_timeout = 70
        config.download_info_expires = 10800
        config.prevent_live_premiere = True
        config.live_premiere_buffer = 7
        config.default_pagination = 50

        active = {
            "a": DummyDownload(info=DummyInfo("youtube"), is_live=False, _started=True),
            "b": DummyDownload(info=DummyInfo("youtube"), is_live=False, _started=True),
            "c": DummyDownload(info=DummyInfo("twitch"), is_live=True, _started=True),
        }
        queued = {
            "q1": DummyDownload(info=DummyInfo("youtube"), is_live=False, _started=False),
            "q2": DummyDownload(info=DummyInfo("vimeo"), is_live=False, _started=False),
        }
        queue = DummyQueue(active=active, queued=queued)
        encoder = Encoder()

        with patch.dict("os.environ", {"YTP_MAX_WORKERS_FOR_YOUTUBE": "2"}, clear=False):

            async def handler(request):
                return await system_limits(queue, config, encoder)

            client = await test_client({"system.limits": handler})
            response = await client.get(url_for("system.limits"))

        assert 200 == response.status

        body = await response.json()
        assert body["downloads"]["paused"] is False
        assert body["downloads"]["global"] == {
            "limit": 10,
            "active": 2,
            "available": 8,
            "live_active": 1,
            "queued": 2,
        }
        assert body["extraction"] == {
            "concurrency": 4,
            "timeout_seconds": 70,
            "info_cache_ttl_seconds": 10800,
        }
        assert body["live"] == {
            "prevent_premiere": True,
            "premiere_buffer_minutes": 7,
        }

        per_extractor = {item["name"]: item for item in body["downloads"]["per_extractor"]["items"]}
        assert body["downloads"]["per_extractor"]["default_limit"] == 3
        assert per_extractor["youtube"] == {
            "name": "youtube",
            "limit": 2,
            "source": "env_override",
            "active": 2,
            "queued": 1,
            "available": 0,
        }
        assert per_extractor["vimeo"] == {
            "name": "vimeo",
            "limit": 3,
            "source": "default",
            "active": 0,
            "queued": 1,
            "available": 3,
        }

    def test_config_reads_live_premiere(self, monkeypatch: pytest.MonkeyPatch):
        set_test_env(monkeypatch, {"prevent_live_premiere": False, "file_logging": False})
        Config._reset_singleton()
        config = Config.get_instance()

        assert config.prevent_live_premiere is False


class TestSystemDiagnosticsEndpoint:
    def setup_method(self):
        if "system.diagnostics" not in ROUTES.get("http", {}):
            importlib.reload(system)
        Config._reset_singleton()
        Cache.get_instance().clear()

    @pytest.mark.asyncio
    async def test_command_timeout_kills(self, monkeypatch: pytest.MonkeyPatch):
        from app.library import diagnostics

        class HangingProcess:
            returncode = None
            killed = False

            def kill(self) -> None:
                self.killed = True

            async def communicate(self):
                if not self.killed:
                    await asyncio.Event().wait()
                return b"", b""

        proc = HangingProcess()
        monkeypatch.setattr(diagnostics.asyncio, "create_subprocess_exec", AsyncMock(return_value=proc))

        with pytest.raises(TimeoutError):
            await diagnostics._run_command("test", wait_seconds=0.001)
        assert proc.killed is True

    @pytest.mark.asyncio
    async def test_diagnostics_always_200(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, test_client):
        config = Config.get_instance()
        monkeypatch.delenv("YTP_BROWSER_URL", raising=False)
        config.config_path = str(tmp_path / "config")
        config.download_path = str(tmp_path / "downloads")
        config.temp_path = str(tmp_path / "tmp")
        config.db_file = str(tmp_path / "config" / "ytptube.db")
        config.console_enabled = False

        Path(config.config_path).mkdir(parents=True)
        Path(config.download_path).mkdir(parents=True)
        Path(config.temp_path).mkdir(parents=True)
        Path(config.db_file).touch()

        encoder = Encoder()

        with (
            patch("app.library.diagnostics.Config._ytdlp_version", return_value="2026.01.01"),
            patch("app.library.diagnostics.shutil.which") as mock_which,
            patch("app.library.diagnostics._run_command", new_callable=AsyncMock) as mock_run,
        ):
            mock_which.side_effect = lambda cmd: f"/usr/bin/{cmd}" if cmd in {"ffmpeg", "ffprobe", "deno"} else None
            mock_run.side_effect = [
                (0, "ffmpeg version 7.0", ""),
                (0, "ffprobe version 7.0", ""),
                (0, "deno 2.3.0", ""),
            ]

            async def handler(request):
                return await system_diagnostics(config, encoder)

            client = await test_client({"system.diagnostics": handler})
            response = await client.get(url_for("system.diagnostics"))

        assert 200 == response.status
        body = await response.json()
        assert body["status"] == "ok"
        assert body["summary"]["required_failed"] == 0

        checks = {item["id"]: item for item in body["checks"]}
        assert checks["deno"]["status"] == "pass"
        assert checks["deno"]["details"]["version"] == "2.3.0"
        assert checks["yt_dlp_cli"]["status"] == "skip"
        assert body["runtime"]["open_files"]["soft_limit"] is not None
        assert body["runtime"]["open_files"]["hard_limit"] is not None

    @pytest.mark.asyncio
    async def test_diagnostics_error_payload(self, test_client):
        config = Config.get_instance()
        encoder = Encoder()

        with patch("app.routes.api.system.collect_diagnostics", new_callable=AsyncMock) as mock_collect:
            mock_collect.side_effect = RuntimeError("boom")

            async def handler(request):
                return await system_diagnostics(config, encoder)

            client = await test_client({"system.diagnostics": handler})
            response = await client.get(url_for("system.diagnostics"))

        assert 200 == response.status
        body = await response.json()
        assert body["status"] == "error"
        assert body["summary"]["required_failed"] >= 1
        assert len(body["checks"]) == 1
        assert body["checks"][0]["status"] == "fail"

    def test_distribution_package_detection(self):
        from app.library.diagnostics import _check_pot_provider_package

        with patch("app.library.diagnostics._package_version", return_value="1.3.1"):
            check = _check_pot_provider_package()

        assert check.status == "pass"
        assert check.details["version"] == "1.3.1"
        assert "description" not in check.details

    def test_bundled_package_detection(self, tmp_path: Path):
        from app.library.diagnostics import _check_apprise_package, _check_pot_provider_package

        config = Config.get_instance()
        config.apprise_config = str(tmp_path / "apprise.yml")

        with (
            patch("app.library.diagnostics._package_version", return_value=None),
            patch("app.library.diagnostics._module_available", return_value=True),
        ):
            apprise_check = _check_apprise_package(config)
            pot_check = _check_pot_provider_package()

        assert apprise_check.status == "pass"
        assert pot_check.status == "pass"

    def test_curl_check_reports_base_package(self):
        from app.library.diagnostics import _check_curl_transport

        def package_version(name: str) -> str:
            return {"curl-cffi": "0.14.0", "httpx-curl-cffi": "0.1.5"}[name]

        with (
            patch("app.library.diagnostics.resolve_curl_transport", return_value=True),
            patch("app.library.diagnostics._module_available", return_value=True),
            patch("app.library.diagnostics._package_version", side_effect=package_version),
        ):
            check = _check_curl_transport()

        assert check.status == "pass"
        assert check.details["package"] == "curl-cffi"
        assert check.details["version"] == "0.14.0"
        assert check.details["transport_package"] == "httpx-curl-cffi"
        assert check.details["transport_version"] == "0.1.5"

    def test_safe_details(self):
        from app.library.diagnostics import _safe_url

        assert _safe_url("https://user:pass@example.test/token/path?x=1#frag") == (
            "https://***:***@example.test/***?***#***"
        )

    def test_stats_disabled(self):
        from app.library.diagnostics import _stats

        config = Config.get_instance()
        config.monitor_enabled = False

        assert _stats(config) == {"enabled": False}

    def test_stats_enabled(self):
        from app.library.diagnostics import _stats

        config = Config.get_instance()
        config.monitor_enabled = True
        tracker = MagicMock()
        tracker.snapshot.return_value = [
            {"ts": 1, "process_cpu_percent": 12, "system_cpu_percent": 22, "memory_percent": 33},
            {"ts": 2, "process_cpu_percent": 18, "system_cpu_percent": 28, "memory_percent": 43},
        ]

        with patch("app.library.diagnostics.ResourceTracker.get_instance", return_value=tracker):
            result = _stats(config)

        assert result["enabled"] is True
        assert result["window_seconds"] == 3600
        assert result["sample_count"] == 2
        assert result["summary"]["averages"]["process_cpu_percent"] == 15
        assert result["summary"]["max"]["memory_percent"] == 43
        assert result["bottlenecks"]["status"] == "ok"

    @pytest.mark.asyncio
    async def test_binary_timeout(self):
        from app.library.diagnostics import _check_binary

        with (
            patch("app.library.diagnostics.shutil.which", return_value="/usr/local/bin/deno"),
            patch("app.library.diagnostics._run_command", new_callable=AsyncMock) as mock_run,
        ):
            mock_run.side_effect = TimeoutError

            check = await _check_binary("deno", check_id="deno", label="deno", required=True)

        assert check.status == "fail"
        assert check.details["command"] == "deno"

    @pytest.mark.asyncio
    async def test_diagnostics_marks_required_missing(self, tmp_path: Path, test_client):
        config = Config.get_instance()
        config.config_path = str(tmp_path / "config")
        config.download_path = str(tmp_path / "downloads")
        config.temp_path = str(tmp_path / "tmp")
        config.db_file = str(tmp_path / "config" / "ytptube.db")
        config.console_enabled = True

        Path(config.config_path).mkdir(parents=True)
        Path(config.download_path).mkdir(parents=True)
        Path(config.temp_path).mkdir(parents=True)
        Path(config.db_file).touch()

        encoder = Encoder()

        with (
            patch("app.library.diagnostics.Config._ytdlp_version", return_value="2026.01.01"),
            patch("app.library.diagnostics.shutil.which") as mock_which,
            patch("app.library.diagnostics._run_command", new_callable=AsyncMock) as mock_run,
        ):
            mock_which.side_effect = lambda cmd: (
                "/usr/bin/ffprobe" if cmd == "ffprobe" else "/usr/bin/yt-dlp" if cmd == "yt-dlp" else None
            )
            mock_run.side_effect = [
                (0, "ffprobe version 7.0", ""),
                (0, "yt-dlp 2026.01.01", ""),
            ]

            async def handler(request):
                return await system_diagnostics(config, encoder)

            client = await test_client({"system.diagnostics": handler})
            response = await client.get(url_for("system.diagnostics"))

        assert 200 == response.status
        body = await response.json()
        assert body["status"] == "error"
        assert body["summary"]["required_failed"] >= 1

        checks = {item["id"]: item for item in body["checks"]}
        assert checks["ffmpeg"]["status"] == "fail"
        assert checks["deno"]["status"] == "fail"
        assert checks["yt_dlp_cli"]["status"] == "pass"
        assert checks["aria2c"]["status"] == "skip"
        assert checks["mkvpropedit"]["status"] == "skip"
        assert checks["mkvextract"]["status"] == "skip"
        assert checks["mp4box"]["status"] == "skip"

    @pytest.mark.asyncio
    async def test_alias_fallback_mp4box(self):
        from app.library.diagnostics import _check_binary

        with (
            patch("app.library.diagnostics.shutil.which") as mock_which,
            patch("app.library.diagnostics._run_command", new_callable=AsyncMock) as mock_run,
        ):
            mock_which.side_effect = lambda cmd: "/usr/bin/mp4box" if cmd == "mp4box" else None
            mock_run.return_value = (0, "MP4Box 2.2.1", "")

            check = await _check_binary(
                "MP4Box",
                check_id="mp4box",
                label="MP4Box",
                required=False,
                missing_status="skip",
                aliases=("mp4box",),
            )

        assert check.status == "pass"
        assert check.details["command"] == "mp4box"
        assert check.details["version"] == "MP4Box 2.2.1"

    @pytest.mark.asyncio
    async def test_optional_binary_present(self):
        from app.library.diagnostics import _check_binary

        with (
            patch("app.library.diagnostics.shutil.which", return_value="/usr/bin/aria2c"),
            patch("app.library.diagnostics._run_command", new_callable=AsyncMock) as mock_run,
        ):
            mock_run.return_value = (0, "aria2 version 1.37.0", "")

            check = await _check_binary(
                "aria2c",
                check_id="aria2c",
                label="aria2c",
                required=False,
                missing_status="skip",
            )

        assert check.status == "pass"
        assert check.details["version"] == "1.37.0"

    @pytest.mark.asyncio
    async def test_optional_binary_missing_skip(self):
        from app.library.diagnostics import _check_binary

        with patch("app.library.diagnostics.shutil.which", return_value=None):
            check = await _check_binary(
                "mkvpropedit",
                check_id="mkvpropedit",
                label="mkvpropedit",
                required=False,
                missing_status="skip",
            )

        assert check.status == "skip"


class TestSystemFoldersEndpoint:
    def setup_method(self):
        if "system.folders" not in ROUTES.get("http", {}):
            importlib.reload(system)
        Config._reset_singleton()
        Cache.get_instance().clear()

    @pytest.mark.asyncio
    async def test_returns_root_children(self, tmp_path: Path, test_client) -> None:
        (tmp_path / "videos").mkdir()
        (tmp_path / "music").mkdir()
        (tmp_path / "file.txt").touch()

        config = Config.get_instance()
        config.download_path = str(tmp_path)
        encoder = Encoder()
        cache = Cache.get_instance()

        async def handler(request):
            return await system_folders(request, config, encoder, cache)

        client = await test_client({"system.folders": handler})
        response = await client.get(url_for("system.folders"))

        assert response.status == 200
        data = await response.json()
        assert data["path"] == ""
        assert sorted(data["folders"]) == ["music", "videos"]

    @pytest.mark.asyncio
    async def test_returns_subdir_children(self, tmp_path: Path, test_client) -> None:
        (tmp_path / "videos" / "archive").mkdir(parents=True)
        (tmp_path / "videos" / "shorts").mkdir()

        config = Config.get_instance()
        config.download_path = str(tmp_path)
        encoder = Encoder()
        cache = Cache.get_instance()

        async def handler(request):
            return await system_folders(request, config, encoder, cache)

        client = await test_client({"system.folders": handler})
        response = await client.get(url_for("system.folders", query={"path": "videos"}))

        assert response.status == 200
        data = await response.json()
        assert data["path"] == "videos"
        assert sorted(data["folders"]) == ["archive", "shorts"]

    @pytest.mark.asyncio
    async def test_rejects_path_traversal(self, tmp_path: Path, test_client) -> None:
        config = Config.get_instance()
        config.download_path = str(tmp_path)
        encoder = Encoder()
        cache = Cache.get_instance()

        async def handler(request):
            return await system_folders(request, config, encoder, cache)

        client = await test_client({"system.folders": handler})
        response = await client.get(url_for("system.folders", query={"path": "../../etc"}))

        assert response.status == 200
        data = await response.json()
        assert data["folders"] == []

    @pytest.mark.asyncio
    async def test_nonexistent_path_returns_empty(self, tmp_path: Path, test_client) -> None:
        config = Config.get_instance()
        config.download_path = str(tmp_path)
        encoder = Encoder()
        cache = Cache.get_instance()

        async def handler(request):
            return await system_folders(request, config, encoder, cache)

        client = await test_client({"system.folders": handler})
        response = await client.get(url_for("system.folders", query={"path": "no_such_dir"}))

        assert response.status == 200
        data = await response.json()
        assert data["folders"] == []

    @pytest.mark.asyncio
    async def test_caches_result(self, tmp_path: Path, test_client) -> None:
        (tmp_path / "a").mkdir()

        config = Config.get_instance()
        config.download_path = str(tmp_path)
        encoder = Encoder()
        cache = Cache.get_instance()

        async def handler(request):
            return await system_folders(request, config, encoder, cache)

        client = await test_client({"system.folders": handler})
        await client.get(url_for("system.folders"))
        (tmp_path / "b").mkdir()
        response = await client.get(url_for("system.folders"))

        data = await response.json()
        assert "b" not in data["folders"]
