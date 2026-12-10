from __future__ import annotations

import asyncio
import math
import os
import signal
import time
from collections import deque
from contextlib import suppress
from pathlib import Path
from secrets import token_urlsafe
from typing import TYPE_CHECKING, NoReturn

import anyio

from app.features.streaming.library.ffprobe import ffmpeg_bin
from app.features.streaming.types import StreamingError
from app.features.streaming.utils import (
    CLEANUP_TIMEOUT,
    ENCODE_AHEAD,
    SEGMENT_DURATION,
    SEGMENT_MAX_BYTES,
    PreparationBusyError,
    ProcessExitError,
    SegmentIndexError,
    Segments,
    binary_key,
    encoder_fallback_chain,
    release,
    select_encoder,
    settle,
    spawn,
)
from app.library.config import Config
from app.library.logging import get_logger

if TYPE_CHECKING:
    from asyncio.subprocess import Process

    from app.features.streaming.service import Artifact, PlayerManager, Resource

IDLE_TIMEOUT = 30.0
READ_BYTES = 65536
SEGMENT_TIMEOUT = SEGMENT_DURATION * 4 + 60
PLAYLIST_SIZE = 2 * ENCODE_AHEAD + 1
LOG = get_logger()


async def read_ranges(reader: asyncio.StreamReader, ranges: asyncio.Queue[tuple[int, str] | None]) -> None:
    duration = None
    extent = None
    emitted = 0
    while line := await reader.readline():
        text = line.decode("utf-8", errors="replace").strip()
        if text == "#EXTM3U":
            duration = extent = None
        elif text.startswith("#EXTINF:"):
            duration = text.partition(":")[2].rstrip(",")
        elif text.startswith("#EXT-X-BYTERANGE:"):
            length, offset = text.partition(":")[2].split("@")
            extent = (int(offset), int(length))
        elif text == "pipe:1" and extent is not None and duration is not None:
            offset, length = extent
            if offset + length <= emitted:
                continue
            seconds = float(duration)
            if offset != emitted or length <= 0 or not math.isfinite(seconds) or seconds <= 0:
                msg = "Invalid playback muxer range."
                raise ValueError(msg)
            await ranges.put((length, duration))
            emitted += length
        elif text == "#EXT-X-ENDLIST":
            await ranges.put(None)
            return


def _resume(proc: Process) -> None:
    if os.name != "nt" and proc.returncode is None:
        with suppress(ProcessLookupError):
            proc.send_signal(signal.SIGCONT)


class Encoding:
    def __init__(
        self, manager: PlayerManager, resource: Resource, audio: int | None, subtitle: int | None, start: float = 0
    ):
        self.manager = manager
        self.resource = resource
        self.audio = audio
        self.subtitle = subtitle
        self.start = start
        self.id = token_urlsafe(18)
        self.changed = asyncio.Event()
        self.demanded = asyncio.Event()
        self.task: asyncio.Task[None] | None = None
        self.error: Exception | None = None
        self.window: deque[tuple[str, Artifact]] = deque()
        self.demand = 0
        self.next_index = 0
        self.target_duration = 0
        self.complete = False
        self.closed = False

    async def playlist(self, query: str) -> str:
        self.check_open()
        if self.task is None:
            self.task = asyncio.create_task(self.run())
        while True:
            self.changed.clear()
            self.check_open()
            if self.error is not None:
                raise self.error
            if self.complete or len(self.window) > ENCODE_AHEAD:
                break
            await self.changed.wait()
        if any(not artifact.file.is_file() for _, artifact in self.window):
            self.scratch_removed()
        first = self.next_index - len(self.window)
        if not self.target_duration:
            self.target_duration = max(1, *(int(float(duration) + 0.5) for duration, _ in self.window))
        lines = [
            "#EXTM3U",
            "#EXT-X-VERSION:6",
            f"#EXT-X-TARGETDURATION:{self.target_duration}",
            f"#EXT-X-MEDIA-SEQUENCE:{first}",
            "#EXT-X-INDEPENDENT-SEGMENTS",
        ]
        if first == 0:
            lines.append("#EXT-X-START:TIME-OFFSET=0,PRECISE=YES")
        for index, (duration, _) in enumerate(self.window, first):
            lines += [f"#EXTINF:{duration},", f"segments/{index}.ts?{query}"]
        if self.complete:
            lines.append("#EXT-X-ENDLIST")
        return "\n".join(lines) + "\n"

    def demand_segment(self, index: int) -> tuple:
        self.check_open()
        key = self._key(index)
        artifact = self.resource.artifacts.get(key)
        if artifact is None:
            raise SegmentIndexError
        if not artifact.file.is_file():
            self.scratch_removed()
        self.demand = max(index, self.demand)
        self.demanded.set()
        return key

    async def run(self) -> None:
        try:
            self.check_open()
            from app.features.streaming.service import MAX_JOBS

            binary = self._begin(MAX_JOBS)
            self.manager.jobs += 1
            released = True
            try:
                await self._encode(binary)
            except ProcessExitError:
                # An unconfirmed child keeps its process slot, matching the spawn helper.
                released = False
                self.manager.closed = True
                raise
            finally:
                if released:
                    self.manager.jobs -= 1
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            self.error = exc
            self.release_window()
        finally:
            self.changed.set()

    def _begin(self, max_jobs: int) -> str:
        if self.manager.jobs >= max_jobs:
            msg = "Media preparation is busy."
            raise PreparationBusyError(msg)
        binary = ffmpeg_bin()
        if binary is None:
            msg = "ffmpeg is unavailable."
            raise StreamingError(msg)
        return binary

    async def _encode(self, binary: str) -> None:
        from app.features.streaming.service import PlayerError

        config = Config.get_instance()
        key = (binary_key(binary) if Path(binary).exists() else (binary,), config.streamer_vcodec, config.vaapi_device)
        cached = Segments._encoders.get(key)
        selected = (
            cached[0] if cached and cached[1] > time.monotonic() else await select_encoder(config.streamer_vcodec)
        )
        for codec in list(dict.fromkeys([selected, *encoder_fallback_chain(selected)])):
            try:
                await self.encode(binary, codec)
            except ProcessExitError:
                raise
            except PreparationBusyError:
                raise
            except PlayerError:
                raise
            except (OSError, TimeoutError, StreamingError) as exc:
                LOG.warning("Segment encoder '%s' failed: %s", codec, type(exc).__name__)
                if self.next_index:
                    raise
                continue
            if len(Segments._encoders) >= 16:
                Segments._encoders.clear()
            Segments._encoders[key] = (codec, time.monotonic() + 300)
            return
        msg = "Unable to prepare the media segment."
        raise StreamingError(msg)

    async def encode(self, binary: str, codec: str) -> None:
        from app.features.streaming.service import Artifact, PlayerError

        args = await Segments(
            self.start,
            probe=self.resource.probe,
            audio=self.audio,
            subtitle=self.subtitle,
        ).build_ffmpeg_args(self.resource.file, codec)
        proc = await spawn(binary, args)
        assert proc.stdout is not None
        assert proc.stderr is not None
        stdout, stderr = proc.stdout, proc.stderr
        ranges: asyncio.Queue[tuple[int, str] | None] = asyncio.Queue(maxsize=4)
        metadata = asyncio.create_task(read_ranges(stderr, ranges))
        reading = asyncio.create_task(stdout.read(READ_BYTES))
        boundary = asyncio.create_task(ranges.get())
        buffer = bytearray()
        extent: tuple[int, str] | None = None
        artifact_file: Path | None = None
        eof = False
        endlist = False
        unreaped = False
        loop = asyncio.get_running_loop()
        deadline = loop.time() + SEGMENT_TIMEOUT
        try:
            while True:
                if extent is not None and len(buffer) >= extent[0]:
                    length, duration = extent
                    if not self.resource.players or not self.manager._valid(self.resource):
                        msg = "Media changed or playback was closed."
                        raise PlayerError(msg, 409)
                    data = bytes(buffer[:length])
                    del buffer[:length]
                    if len(self.window) == PLAYLIST_SIZE:
                        self.window.popleft()[1].pins -= 1
                    self.manager._evict(SEGMENT_MAX_BYTES)
                    artifact_file = self.manager.scratch_file("segment-", ".ts")
                    async with await anyio.open_file(artifact_file, "wb") as output:
                        await output.write(data)
                    key = self._key(self.next_index)
                    artifact = Artifact(
                        file=artifact_file, content_type="video/mp2t", size=len(data), touched=time.monotonic(), pins=1
                    )
                    self.resource.artifacts[key] = artifact
                    self.window.append((duration, artifact))
                    artifact_file = None
                    self.next_index += 1
                    self.changed.set()
                    deadline = loop.time() + SEGMENT_TIMEOUT
                    extent = None
                    boundary = asyncio.create_task(ranges.get())
                    if self.next_index > self.demand + ENCODE_AHEAD:
                        self.demanded.clear()
                        if os.name != "nt" and proc.returncode is None:
                            with suppress(ProcessLookupError):
                                proc.send_signal(signal.SIGSTOP)
                        try:
                            async with asyncio.timeout(IDLE_TIMEOUT):
                                await self.demanded.wait()
                        except TimeoutError as exc:
                            msg = "Playback preparation expired."
                            raise PlayerError(msg, 410) from exc
                        finally:
                            _resume(proc)
                        deadline = loop.time() + SEGMENT_TIMEOUT
                    continue
                if not endlist and boundary.done() and extent is None:
                    extent = boundary.result()
                    if extent is None:
                        endlist = True
                    elif extent[0] > SEGMENT_MAX_BYTES:
                        msg = "Prepared output exceeds the size limit."
                        raise StreamingError(msg)
                    continue
                if len(buffer) > SEGMENT_MAX_BYTES + READ_BYTES:
                    msg = "Prepared output exceeds the size limit."
                    raise StreamingError(msg)
                if metadata.done():
                    if metadata.exception() is not None:
                        msg = "Invalid playback muxer metadata."
                        raise StreamingError(msg) from metadata.exception()
                    if eof and ranges.empty():
                        async with asyncio.timeout(max(0, deadline - loop.time())):
                            code = await proc.wait()
                        if buffer or extent is not None or not endlist or code != 0 or not self.window:
                            msg = "Unable to prepare the media segment."
                            raise StreamingError(msg)
                        self.complete = True
                        return
                if reading.done() and not eof:
                    chunk = reading.result()
                    if chunk:
                        buffer.extend(chunk)
                        reading = asyncio.create_task(stdout.read(READ_BYTES))
                    else:
                        eof = True
                    continue
                waiting = [task for task in (reading, boundary, metadata) if not task.done()]
                if not waiting:
                    msg = "Incomplete media segment."
                    raise StreamingError(msg)
                done, _ = await asyncio.wait(
                    waiting, timeout=max(0, deadline - loop.time()), return_when=asyncio.FIRST_COMPLETED
                )
                if not done:
                    raise TimeoutError
        except ProcessExitError:
            unreaped = True
            raise
        finally:

            async def cleanup() -> None:
                for task in (reading, boundary, metadata):
                    task.cancel()
                try:
                    await asyncio.wait_for(
                        asyncio.gather(reading, boundary, metadata, return_exceptions=True), CLEANUP_TIMEOUT
                    )
                finally:
                    _resume(proc)
                    await release(proc)

            try:
                await settle(asyncio.create_task(cleanup()))
            except ProcessExitError:
                unreaped = True
                raise
            finally:
                if artifact_file is not None and not unreaped:
                    artifact_file.unlink(missing_ok=True)

    async def close(self) -> None:
        self.closed = True
        self.changed.set()
        self.release_window()
        task = self.task
        if task is not None:
            if not task.done():
                task.cancel()
            try:
                await settle(task)
            except asyncio.CancelledError:
                if not task.cancelled():
                    raise
            if self.task is task:
                self.task = None
        if isinstance(self.error, ProcessExitError):
            raise self.error

    def release_window(self) -> None:
        while self.window:
            self.window.popleft()[1].pins -= 1

    def scratch_removed(self) -> NoReturn:
        from app.features.streaming.service import PlayerError

        self.error = PlayerError("Playback scratch files were removed.", 410)
        if self.task is not None and not self.task.done():
            self.task.cancel()
        self.release_window()
        self.changed.set()
        raise self.error

    def check_open(self) -> None:
        if self.closed:
            from app.features.streaming.service import PlayerError

            msg = "Media preparation was closed."
            raise PlayerError(msg, 409)

    def _key(self, index: int) -> tuple:
        return ("segment", index, self.id)
