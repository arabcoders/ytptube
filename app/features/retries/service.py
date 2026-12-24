from __future__ import annotations

import re
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from app.features.conditions.service import Conditions
from app.features.retries.migration import Migration
from app.features.retries.repository import RetriesRepository
from app.features.retries.schemas import RetryDefaults, RetryRule
from app.features.settings.service import Settings
from app.library.config import Config
from app.library.Singleton import Singleton
from app.library.sqlite_store import SqliteStore

if TYPE_CHECKING:
    from aiohttp import web

    from app.features.conditions.models import ConditionModel
    from app.features.downloads.items import ItemDTO


@dataclass(kw_only=True)
class Decision:
    rule: RetryRule | None
    status: str
    attempt: int
    limit: int
    delay: int = 0
    fresh: bool = False
    retry_at: str | None = None

    def summary(self) -> dict:
        return {
            "rule": {"id": self.rule.id, "name": self.rule.name} if self.rule else None,
            "status": self.status,
            "attempt": self.attempt,
            "limit": self.limit,
            "delay": self.delay,
            "fresh": self.fresh,
            "retry_at": self.retry_at,
        }

    async def condition(
        self, extractor: str, error: str, info: dict | None = None, ignored: list[str] | None = None
    ) -> ConditionModel | None:
        if not self.rule or self.rule.id is None or self.status != "eligible":
            return None
        return await Conditions.get_instance().match(
            info={
                **(info or {}),
                "extractor": extractor.casefold(),
                "extractor_key": extractor,
                "ie_key": extractor,
                "retry_attempt": self.attempt,
                "retry_limit": self.limit,
                "retry_error": error,
                "retry_rule": self.rule.name,
            },
            ignore_conditions=ignored,
            incomplete=True,
            retry_rule_id=self.rule.id,
        )


@dataclass(kw_only=True)
class Policy:
    defaults: RetryDefaults
    rules: list[RetryRule]

    def match(self, extractor: str, error: str, attempt: int) -> Decision:
        enabled = self.defaults.attempts > 0
        result = Decision(
            rule=None, status="unmatched" if enabled else "disabled", attempt=attempt, limit=self.defaults.attempts
        )
        if not error or attempt < 1:
            return result

        winner = None
        text = error.casefold()
        for rule in self.rules:
            if not rule.enabled or (rule.extractor and rule.extractor.casefold() != extractor.casefold()):
                continue
            if rule.regex:
                if not re.search(rule.pattern, error, re.IGNORECASE):
                    continue
            elif rule.pattern.casefold() not in text:
                continue
            delay = rule.delays[min(attempt, len(rule.delays)) - 1] if rule.delays else self.defaults.delay
            rank = (rule.priority, delay, -rule.id if rule.id is not None else -float("inf"))
            if winner is None or rank > winner:
                winner = rank
                result.rule = rule
                result.delay = delay

        rule = result.rule
        if not rule:
            return result

        result.limit = self.defaults.attempts if rule.attempts is None else rule.attempts
        if not enabled or not result.limit:
            result.status = "disabled"
        elif attempt > result.limit:
            result.status = "exhausted"
        else:
            result.status = "eligible"
            result.fresh = attempt == result.limit and (self.defaults.fresh if rule.fresh is None else rule.fresh)
        return result

    def for_item(self, info: ItemDTO) -> Decision:
        used = info.extras.get("retry_attempt", 0) if isinstance(info.extras, dict) else None
        attempt = used + 1 if type(used) is int and used >= 0 else 0
        result = self.match(info.get_extractor() or "", info.error or "", attempt)
        if result.status == "eligible":
            try:
                due = info.failure_time() + result.delay
                result.retry_at = datetime.fromtimestamp(due, UTC).isoformat()
                if result.delay and time.time() < due:
                    result.status = "waiting"
            except (TypeError, ValueError, OverflowError, OSError):
                # An unrepresentable deadline must not trigger an immediate retry.
                result.status = "waiting"
        return result


class Retries(metaclass=Singleton):
    def __init__(self) -> None:
        self.repo = RetriesRepository()

    @staticmethod
    def get_instance() -> Retries:
        return Retries()

    def attach(self, app: web.Application) -> None:
        app.on_startup.append(self.start)

    async def start(self, _: web.Application | None = None) -> None:
        await SqliteStore.get_instance().get_connection()
        migration = Migration(Config.get_instance())
        if not await migration.run() and await migration.should_run():
            msg = "Failed to import retry rules from config.toml."
            raise RuntimeError(msg)

    async def policy(self) -> Policy:
        group = await Settings.get_instance().get_group("retries")
        return Policy(defaults=RetryDefaults.model_validate(group["values"]), rules=await self.repo.enabled())
