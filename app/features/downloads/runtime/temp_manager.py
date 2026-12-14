"""Temporary file and directory management for downloads."""

import hashlib
import json
import logging
import re
import shutil
import time
from pathlib import Path
from typing import TYPE_CHECKING

from app.library.logging import get_logger
from app.library.Utils import delete_dir

from .utils import is_safe_to_delete_dir

if TYPE_CHECKING:
    from app.features.downloads.items import ItemDTO


LOG = get_logger()
MARKER = "ytptube.json"


def temp_name(info: "ItemDTO") -> str:
    # Flat hand-offs without an ID are queued with the string "None".
    key = f"D-{info.id}" if info.id and info.id != "None" else f"U-{info.url}"
    return hashlib.shake_256(key.encode()).hexdigest(5)


def read_marker(path: Path) -> dict | None:
    marker = path / MARKER
    try:
        if not re.fullmatch(r"[0-9a-f]{10}", path.name) or not path.is_dir(follow_symlinks=False):
            return None
        if not marker.is_file(follow_symlinks=False):
            return None
        data = json.loads(marker.read_bytes())
    except OSError:
        LOG.exception("Failed to read the download marker in '%s'.", path)
        return None
    except (ValueError, RecursionError):
        return None

    if (
        not isinstance(data, dict)
        or data.get("version") != 1
        or data.get("folder") != path.name
        or not isinstance(data.get("download_id"), str)
        or not data["download_id"]
        or not isinstance(data.get("created_at"), int)
    ):
        return None
    return data


def discard_temp(path: Path, owner: str, cutoff: float | None = None) -> None:
    marker = read_marker(path)
    if not marker or marker["download_id"] != owner:
        return

    try:
        if cutoff is not None:
            for directory, _, files in path.walk():
                if any((directory / name).lstat().st_mtime >= cutoff for name in files):
                    return
        shutil.rmtree(path)
        LOG.info("Removed temporary download folder '%s'.", path)
    except OSError:
        LOG.exception("Failed to remove temporary download folder '%s'.", path)


class TempManager:
    def __init__(
        self,
        info: "ItemDTO",
        temp_dir: str | None,
        temp_disabled: bool,
        temp_keep: bool,
        logger: logging.Logger,
    ):
        """
        Initialize temp manager.

        Args:
            info: Download information object
            temp_dir: Base temporary directory path
            temp_disabled: Whether temporary directory feature is disabled
            temp_keep: Whether to keep temp files after download
            logger: Logger instance

        """
        self.info = info
        self.temp_dir = temp_dir
        self.temp_disabled = temp_disabled
        self.temp_keep = temp_keep
        self.logger = logger
        self.temp_path: Path | None = None

    def create_temp_path(self) -> Path | None:
        """
        Create unique temporary directory for this download.

        Returns:
            Path to created temporary directory, or None if disabled

        """
        if self.temp_disabled or not self.temp_dir:
            return None

        path = Path(self.temp_dir) / temp_name(self.info)
        try:
            path.mkdir(parents=True)
        except FileExistsError:
            if not path.is_dir(follow_symlinks=False):
                raise
            previous = read_marker(path)
        else:
            previous = {}

        if previous is not None:
            self._write_marker(path, previous)
        self.temp_path = path
        return path

    def _write_marker(self, path: Path, previous: dict) -> None:
        data = {
            "version": 1,
            "folder": path.name,
            "download_id": self.info._id,
            "id": self.info.id if self.info.id and self.info.id not in ("None", self.info.url) else None,
            "extractor": self.info.archive_id.split(" ")[0] if self.info.archive_id else None,
            "title": self.info.title if self.info.title != self.info.url else None,
            "created_at": previous.get("created_at", int(time.time())),
        }
        try:
            (path / MARKER).write_text(json.dumps(data), encoding="utf-8")
        except OSError:
            self.logger.exception("Failed to write the download marker in '%s'.", path)

    def delete_temp(self, by_pass: bool = False) -> None:
        """
        Delete temporary directory if conditions are met.

        Temp directory is kept if:
        - temp_keep is enabled
        - temp_disabled is enabled
        - Download hasn't finished but has partial data (unless by_pass=True)

        Args:
            by_pass: Force deletion regardless of download state

        """
        if self.temp_disabled or self.temp_keep is True or not self.temp_path:
            return

        if (
            not by_pass
            and "finished" != self.info.status
            and self.info.downloaded_bytes
            and self.info.downloaded_bytes > 0
        ):
            self.logger.warning(
                "Keeping temp folder '%s' for unfinished download '%s'.",
                self.temp_path,
                self.info.title,
                extra={
                    "download": {
                        "download_id": self.info._id,
                        "item_id": self.info.id,
                        "title": self.info.title,
                        "temp_path": str(self.temp_path),
                        "status": self.info.status,
                    }
                },
            )
            return

        tmp_dir = Path(self.temp_path)

        if not tmp_dir.exists():
            return

        if not self.temp_dir or not is_safe_to_delete_dir(tmp_dir, self.temp_dir):
            self.logger.warning(
                "Refusing to delete temp folder '%s' for '%s' because it is not safe.",
                self.temp_path,
                self.info.title,
                extra={
                    "download": {
                        "download_id": self.info._id,
                        "item_id": self.info.id,
                        "title": self.info.title,
                        "temp_path": str(self.temp_path),
                        "temp_dir": self.temp_dir,
                    }
                },
            )
            return

        marker = read_marker(tmp_dir) if by_pass else None
        status: bool = delete_dir(tmp_dir)
        if by_pass:
            tmp_dir.mkdir(parents=True, exist_ok=True)
            if marker:
                self._write_marker(tmp_dir, marker)
            self.logger.info(
                "Emptied temp folder '%s' for '%s'.",
                self.temp_path,
                self.info.title,
                extra={
                    "download": {
                        "download_id": self.info._id,
                        "item_id": self.info.id,
                        "title": self.info.title,
                        "temp_path": str(self.temp_path),
                    }
                },
            )
        else:
            self.logger.info(
                "Deleted temp folder '%s' for '%s'." if status else "Failed to delete temp folder '%s' for '%s'.",
                self.temp_path,
                self.info.title,
                extra={
                    "download": {
                        "download_id": self.info._id,
                        "item_id": self.info.id,
                        "title": self.info.title,
                        "temp_path": str(self.temp_path),
                        "deleted": status,
                    }
                },
            )
