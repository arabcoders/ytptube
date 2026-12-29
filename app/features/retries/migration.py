from __future__ import annotations

import re
import stat
import tempfile
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING

from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.features.core.deps import get_session
from app.features.core.migration import Migration as FeatureMigration
from app.features.retries.models import RetryRuleModel
from app.features.retries.schemas import RetryRule
from app.library.logging import get_logger

if TYPE_CHECKING:
    from app.library.config import Config

LOG = get_logger()


def _rule(value: object, field: str, scope: str, sequence: int) -> RetryRule:
    if isinstance(value, str):
        value = {"contains": value}
    if not isinstance(value, dict) or value.keys() - {"delay"} not in ({"regex"}, {"contains"}):
        msg = f"{field} must be a non-empty string or a table with either regex or contains and an optional delay"
        raise ValueError(msg)

    key = "regex" if "regex" in value else "contains"
    delay = value.get("delay", [])
    if "delay" in value and delay == []:
        msg = f"{field}.delay must be a non-empty array or a non-negative integer"
        raise ValueError(msg)

    try:
        return RetryRule.model_validate(
            {
                "name": f"{scope} #{sequence}",
                "extractor": "" if scope == "global" else scope,
                "enabled": bool(scope) and scope == scope.strip(),
                "pattern": value[key],
                "regex": key == "regex",
                "delays": delay if isinstance(delay, list) else [delay],
            }
        )
    except ValidationError as exc:
        error = exc.errors(include_input=False)[0]
        part = "delay" if error["loc"][0] == "delays" else key
        msg = f"Invalid {field}.{part}: {error['msg']}"
        raise ValueError(msg) from None


class Migration(FeatureMigration):
    name = "retries"

    def __init__(self, config: Config) -> None:
        super().__init__(config)
        self._source_file = Path(config.config_path) / "config.toml"

    async def should_run(self) -> bool:
        async with get_session() as session:
            return await session.scalar(text("SELECT 1 FROM retry_rule_imports WHERE source = 'config.toml'")) is None

    async def migrate(self) -> None:
        source = self._source_file
        content = source.read_text(encoding="utf-8", newline="") if source.exists() else ""
        data = tomllib.loads(content)
        downloads = data.get("downloads", {})
        rules = self._rules(downloads)
        try:
            async with get_session() as session, session.begin():
                marker = await session.scalar(
                    text(
                        "INSERT INTO retry_rule_imports (source) VALUES ('config.toml') "
                        "ON CONFLICT DO NOTHING RETURNING source"
                    )
                )
                if marker is None:
                    return

                session.add_all(RetryRuleModel(**rule.model_dump(exclude={"id"})) for rule in rules)
        except SQLAlchemyError:
            msg = "Failed to save retry rules or the import marker."
            raise RuntimeError(msg) from None

        LOG.info("Imported %d retry rules. Manage them in Retry Rules.", len(rules))
        if "retry_errors" in downloads:
            self._backup(content, data)

    def _backup(self, content: str, data: dict) -> None:
        source = self._source_file
        downloads = data["downloads"]
        if "retry_errors_backup" in downloads:
            LOG.warning("Kept config.toml unchanged because downloads.retry_errors_backup already exists.")
            return

        downloads["retry_errors_backup"] = downloads.pop("retry_errors")
        updated = re.sub(r"(?m)^([ \t]*\[[ \t]*downloads[ \t]*\.[ \t]*retry_errors)(?=[ \t]*\])", r"\1_backup", content)
        try:
            mode = stat.S_IMODE(source.stat().st_mode)
            if not mode & 0o222 or source.is_symlink() or tomllib.loads(updated) != data:
                LOG.warning("Could not safely rename [downloads.retry_errors]. Kept config.toml unchanged.")
                return
            with tempfile.NamedTemporaryFile(dir=source.parent, delete_on_close=False) as file:
                file.write(updated.encode("utf-8"))
                file.close()
                temporary = Path(file.name)
                temporary.chmod(mode)
                if source.read_text(encoding="utf-8", newline="") == content:
                    temporary.replace(source)
                else:
                    LOG.warning("Skipped the section rename because config.toml changed during import.")
        except (OSError, tomllib.TOMLDecodeError):
            LOG.warning("Imported retry rules, but could not rename [downloads.retry_errors] in config.toml.")

    @staticmethod
    def _rules(downloads: object) -> list[RetryRule]:
        if not isinstance(downloads, dict):
            msg = "downloads must be a table"
            raise ValueError(msg)
        entries = downloads.get("retry_errors", {})
        if not isinstance(entries, dict):
            msg = "downloads.retry_errors must be a table"
            raise ValueError(msg)

        rules = [
            RetryRule(name="HTTP errors", pattern=r"HTTP Error (403|410|416|522)\b", regex=True),
            RetryRule(name="bytes read", pattern="bytes read"),
        ]
        counts: dict[str, int] = {}
        for name, values in entries.items():
            field = f"downloads.retry_errors.{name}"
            if not isinstance(values, list):
                msg = f"{field} must be an array"
                raise ValueError(msg)
            scope = name.casefold()
            key = scope.strip()
            for index, value in enumerate(values):
                counts[key] = counts.get(key, 0) + 1
                rules.append(_rule(value, f"{field}[{index}]", scope, counts[key]))
        return rules
