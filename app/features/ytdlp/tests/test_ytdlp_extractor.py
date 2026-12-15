import asyncio
import logging
import pickle
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.features.ytdlp.extractor import (
    ExtractorBatch,
    ExtractorConfig,
    ExtractorPool,
    REEXTRACT_INFO_KEY,
    _LogCapture,
    _get_process_pool_kwargs,
    _init_extractor_worker,
    _process_safe_info,
    _ytdlp_logger,
    extract_info_sync,
    fetch_info,
)
from app.features.ytdlp.utils import LogWrapper
from app.features.ytdlp.ytdlp import YTDLP


class TestProcessPoolConfiguration:
    def setup_method(self):
        ExtractorPool._reset_singleton()

    def test_fork_context_frozen_linux(self, monkeypatch):
        monkeypatch.setattr("app.features.ytdlp.extractor.sys.platform", "linux")
        monkeypatch.setattr("app.features.ytdlp.extractor.sys.frozen", True, raising=False)

        context = object()
        get_context = MagicMock(return_value=context)
        monkeypatch.setattr("app.features.ytdlp.extractor.multiprocessing.get_context", get_context)

        kwargs = _get_process_pool_kwargs()

        assert kwargs == {"mp_context": context}
        get_context.assert_called_once_with("fork")

    def test_default_context_linux(self, monkeypatch):
        monkeypatch.setattr("app.features.ytdlp.extractor.sys.platform", "linux")
        monkeypatch.delattr("app.features.ytdlp.extractor.sys.frozen", raising=False)

        get_context = MagicMock()
        monkeypatch.setattr("app.features.ytdlp.extractor.multiprocessing.get_context", get_context)

        assert _get_process_pool_kwargs() == {}
        get_context.assert_not_called()

    def test_does_not_spawn_pool(self, monkeypatch):
        executor_cls = MagicMock()
        monkeypatch.setattr("app.features.ytdlp.extractor.ProcessPoolExecutor", executor_cls)

        pool = ExtractorPool.get_instance()
        semaphore = pool.get_semaphore(ExtractorConfig(concurrency=3))

        assert semaphore is pool.get_semaphore(ExtractorConfig(concurrency=3))
        executor_cls.assert_not_called()

    def test_keep_alive_pool_kwargs(self, monkeypatch):
        context = object()
        monkeypatch.setattr("app.features.ytdlp.extractor._get_process_pool_kwargs", lambda: {"mp_context": context})

        executor = MagicMock()
        executor_cls = MagicMock(return_value=executor)
        monkeypatch.setattr("app.features.ytdlp.extractor.ProcessPoolExecutor", executor_cls)

        pool = ExtractorPool.get_instance()
        result = pool.get_pool(ExtractorConfig(concurrency=3, keep_alive=True))

        executor_cls.assert_called_once_with(max_workers=3, initializer=_init_extractor_worker, mp_context=context)
        assert result is executor
        assert pool.get_pool(ExtractorConfig(concurrency=3, keep_alive=True)) is executor

    def test_one_shot_pool(self, monkeypatch):
        context = object()
        monkeypatch.setattr("app.features.ytdlp.extractor._get_process_pool_kwargs", lambda: {"mp_context": context})

        executor = MagicMock()
        executor_cls = MagicMock(return_value=executor)
        monkeypatch.setattr("app.features.ytdlp.extractor.ProcessPoolExecutor", executor_cls)

        pool = ExtractorPool.get_instance()
        result = pool.get_pool(ExtractorConfig(concurrency=3))
        pool.release_pool(result)

        executor_cls.assert_called_once_with(max_workers=1, initializer=_init_extractor_worker, mp_context=context)
        executor.shutdown.assert_called_once_with(wait=False, cancel_futures=True)

    def test_parallel_pool(self, monkeypatch):
        executor = MagicMock()
        executor_cls = MagicMock(return_value=executor)
        monkeypatch.setattr("app.features.ytdlp.extractor.ProcessPoolExecutor", executor_cls)

        pool = ExtractorPool.get_instance()
        pool.get_pool(ExtractorConfig(concurrency=3), parallel=True)

        executor_cls.assert_called_once_with(max_workers=3, initializer=_init_extractor_worker)


class TestExtractInfo:
    @patch("app.features.ytdlp.extractor.YTDLP")
    def test_extract_info_basic(self, mock_ytdlp_class):
        mock_ytdlp = MagicMock()
        mock_ytdlp.extract_info.return_value = {"title": "Test Video", "id": "test123"}
        mock_ytdlp_class.return_value = mock_ytdlp

        config = {"quiet": True}
        url = "https://example.com/video"

        (result, logs) = extract_info_sync(config, url)
        assert isinstance(result, dict), "Result should be a dictionary"
        assert isinstance(logs, list), "Logs should be a list"
        mock_ytdlp.extract_info.assert_called_once()
        mock_ytdlp.close.assert_called_once_with()

    def test_cleanup_on_error(self, tmp_path: Path) -> None:
        cookies = tmp_path / "cookies.txt"
        original = "# Netscape HTTP Cookie File\n# Shared cookies\n"
        cookies.write_text(original, encoding="utf-8")
        config = {"cookiefile": str(cookies)}
        ytdlp = YTDLP(params=config, auto_init=False)
        closed = MagicMock()
        ytdlp.add_close_hook(closed)

        with (
            patch("app.features.ytdlp.extractor.YTDLP", return_value=ytdlp),
            patch.object(ytdlp, "extract_info", side_effect=RuntimeError("extraction failed")),
            pytest.raises(RuntimeError, match="extraction failed"),
        ):
            extract_info_sync(config, "https://example.com/video")

        closed.assert_called_once_with()
        assert cookies.read_text(encoding="utf-8") == original

    @patch("app.features.ytdlp.extractor.YTDLP")
    def test_generic_engine_forced(self, mock_ytdlp_class):
        mock_ytdlp = MagicMock()
        mock_ytdlp.extract_info.return_value = {"id": "item", "extractor_key": "Generic"}
        mock_ytdlp_class.return_value = mock_ytdlp

        result, _ = extract_info_sync(
            {},
            "https://example.com/item",
            generic_args={"http": "true"},
        )

        assert result is not None
        assert mock_ytdlp_class.call_args.kwargs["params"]["extractor_args"]["generic"]["http"] == ["true"]
        mock_ytdlp.extract_info.assert_called_once_with("https://example.com/item", download=False, ie_key="Generic")

    @patch("app.features.ytdlp.extractor.YTDLP")
    def test_no_log_capture(self, mock_ytdlp_class):
        def fake_extract_info(url, download=False):  # noqa: ARG001
            logger = mock_ytdlp_class.call_args.kwargs["params"]["logger"]
            logger.warning("hidden warning")
            logger.error("browser connection failed")
            return None

        mock_ytdlp = MagicMock()
        mock_ytdlp.extract_info.side_effect = fake_extract_info
        mock_ytdlp_class.return_value = mock_ytdlp

        result, logs = extract_info_sync(
            {},
            "https://example.com/video",
            no_log=True,
            capture_logs=logging.ERROR,
        )

        assert result is None

    @patch("app.features.ytdlp.extractor.YTDLP")
    def test_info_mirrors_debug_console(self, mock_ytdlp_class):
        seen: list[tuple[int, str]] = []

        def fake_extract_info(url, download=False):  # noqa: ARG001
            logger = mock_ytdlp_class.call_args.kwargs["params"]["logger"]
            logger.debug("[generic_browser] Using remote browser for https://example.com/video")
            logger.debug("[debug] [generic_browser] Loading page https://example.com/video")
            logger.warning("[generic_browser] Browser fallback warning")
            return {"title": "Test Video", "id": "test123"}

        mock_ytdlp = MagicMock()
        mock_ytdlp.extract_info.side_effect = fake_extract_info
        mock_ytdlp_class.return_value = mock_ytdlp

        logger = logging.getLogger("yt-dlp.extract_info")
        with patch.object(
            logger, "info", side_effect=lambda msg, *a, **k: seen.append((logging.INFO, msg % a if a else msg))
        ):
            with patch.object(
                logger,
                "debug",
                side_effect=lambda msg, *a, **k: seen.append((logging.DEBUG, msg % a if a else msg)),
            ):
                with patch.object(
                    logger,
                    "log",
                    side_effect=lambda level, msg, *a, **k: seen.append((level, msg % a if a else msg)),
                ):
                    (result, logs) = extract_info_sync(
                        {}, "https://example.com/video", debug=True, capture_logs=logging.WARNING
                    )

        assert result is not None
        assert result["id"] == "test123"
        assert len(logs) == 1
        assert (logging.INFO, "[generic_browser] Using remote browser for https://example.com/video") in seen
        assert (logging.DEBUG, "[generic_browser] Loading page https://example.com/video") in seen
        assert (logging.WARNING, "[generic_browser] Browser fallback warning") in seen

    @patch("app.features.ytdlp.extractor.YTDLP")
    def test_screen_logs_without_debug(self, mock_ytdlp_class):
        seen: list[tuple[int, str]] = []

        def fake_extract_info(url, download=False):  # noqa: ARG001
            logger = mock_ytdlp_class.call_args.kwargs["params"]["logger"]
            logger.debug("[generic_browser] Using remote browser for https://example.com/video")
            logger.warning("[generic_browser] Browser fallback warning")
            return {"title": "Test Video", "id": "test123"}

        mock_ytdlp = MagicMock()
        mock_ytdlp.extract_info.side_effect = fake_extract_info
        mock_ytdlp_class.return_value = mock_ytdlp

        logger = logging.getLogger("yt-dlp.extract_info")
        with patch.object(
            logger, "info", side_effect=lambda msg, *a, **k: seen.append((logging.INFO, msg % a if a else msg))
        ):
            with patch.object(
                logger,
                "log",
                side_effect=lambda level, msg, *a, **k: seen.append((level, msg % a if a else msg)),
            ):
                (result, logs) = extract_info_sync(
                    {}, "https://example.com/video", debug=False, capture_logs=logging.WARNING
                )

        assert result is not None
        assert result["id"] == "test123"
        assert len(logs) == 1
        assert (logging.INFO, "[generic_browser] Using remote browser for https://example.com/video") in seen
        assert (logging.WARNING, "[generic_browser] Browser fallback warning") in seen

    @patch("app.features.ytdlp.extractor.YTDLP")
    def test_redirect_reuses_logs(self, mock_ytdlp_class):
        def fake_extract_info(url, download=False):  # noqa: ARG001
            logger = mock_ytdlp_class.call_args.kwargs["params"]["logger"]
            logger.warning("visited %s", url)
            if url == "https://example.com/redirect":
                return {"_type": "url", "url": "https://example.com/video"}
            return {"title": "Test Video", "id": "test123"}

        mock_ytdlp = MagicMock()
        mock_ytdlp.extract_info.side_effect = fake_extract_info
        mock_ytdlp_class.return_value = mock_ytdlp

        (result, logs) = extract_info_sync(
            {}, "https://example.com/redirect", follow_redirect=True, capture_logs=logging.WARNING
        )

        assert result is not None
        assert result["id"] == "test123"
        assert len(logs) == 2

    def test_process_safe_live(self) -> None:
        data = {
            "id": "live-id",
            "is_live": True,
            "formats": [{"format_id": "dash", "fragments": ({"url": "https://example.test/sq/1"} for _ in range(1))}],
            "requested_formats": [{"format_id": "dash"}],
        }

        result = _process_safe_info(data)

        assert result[REEXTRACT_INFO_KEY] is True
        assert "formats" not in result
        assert "requested_formats" not in result
        pickle.dumps(result)

    def test_process_safe_post_live(self) -> None:
        data = {
            "id": "post-live-id",
            "live_status": "post_live",
            "formats": [{"format_id": "dash", "fragments": ({"url": "https://example.test/sq/1"} for _ in range(1))}],
        }

        result = _process_safe_info(data)

        assert result[REEXTRACT_INFO_KEY] is True
        assert "formats" not in result
        pickle.dumps(result)

    def test_process_safe_lazy(self) -> None:
        from yt_dlp.utils import LazyList

        data = {"id": "video-id", "formats": LazyList({"format_id": str(i)} for i in range(2))}

        result = _process_safe_info(data)

        assert result["formats"] == [{"format_id": "0"}, {"format_id": "1"}]
        pickle.dumps(result)

    @pytest.mark.asyncio
    async def test_batch_lifecycle(self, monkeypatch):
        pool = ExtractorPool.get_instance()
        executor = MagicMock()
        release = MagicMock()
        get_pool = MagicMock(return_value=executor)
        monkeypatch.setattr(pool, "get_pool", get_pool)
        monkeypatch.setattr(pool, "release_pool", release)

        async def run_in_executor(*_args, **_kwargs):
            return {"id": "video-id"}, []

        loop = asyncio.get_running_loop()
        monkeypatch.setattr(loop, "run_in_executor", run_in_executor)

        async with ExtractorBatch(ExtractorConfig()) as batch:
            await fetch_info({}, "https://example.com/one", batch=batch)
            await fetch_info({}, "https://example.com/two", batch=batch)

        get_pool.assert_called_once()
        release.assert_called_once_with(executor)

    @pytest.mark.asyncio
    async def test_parallel_keeps_workers(self, monkeypatch):
        pool = ExtractorPool.get_instance()
        executor = MagicMock()
        monkeypatch.setattr(pool, "get_pool", MagicMock(return_value=executor))
        release = MagicMock()
        monkeypatch.setattr(pool, "release_pool", release)

        loop = asyncio.get_running_loop()
        calls = 0

        async def run_in_executor(*_args, **_kwargs):
            nonlocal calls
            calls += 1
            if calls == 1:
                raise RuntimeError("worker failed")
            return {"id": "video-id"}, []

        monkeypatch.setattr(loop, "run_in_executor", run_in_executor)

        async with ExtractorBatch(ExtractorConfig(), parallel=True) as batch:
            await fetch_info({}, "https://example.com/one", batch=batch)
            await fetch_info({}, "https://example.com/two", batch=batch)

        release.assert_called_once_with(executor)


class TestYtdlpLogger:
    def test_debug_prefix_uses_debug(self) -> None:
        logger = MagicMock()

        _ytdlp_logger(logger)(logging.DEBUG, "[debug] hello")

        logger.debug.assert_called_once_with("hello", stacklevel=4)

    def test_style_debug_uses_info(self) -> None:
        logger = MagicMock()

        _ytdlp_logger(logger)(logging.DEBUG, "screen line")

        logger.info.assert_called_once_with("screen line", stacklevel=4)

    def test_targets_are_picklable(self) -> None:
        logs: list[str] = []
        wrapper = LogWrapper()
        wrapper.add_target(_ytdlp_logger(logging.getLogger("yt-dlp.test")), level=logging.DEBUG, name="yt-dlp.test")
        wrapper.add_target(_LogCapture(logs), level=logging.WARNING, name="log-capture")

        pickle.dumps(wrapper)

    def test_capture_formats_args(self) -> None:
        logs: list[str] = []

        _LogCapture(logs)(logging.WARNING, "hello %s", "world")

        assert logs == ["hello world"]
