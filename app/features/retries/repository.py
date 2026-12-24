from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import func, select

from app.features.conditions.models import ConditionModel
from app.features.core.deps import get_session
from app.features.core.utils import build_pagination
from app.features.retries.models import ConditionRetryRule, RetryRuleModel
from app.features.retries.schemas import RetryRule

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class RuleInUseError(Exception):
    def __init__(self, conditions: list[dict]):
        self.conditions = conditions
        super().__init__("Unlink or reassign the conditions before deleting this rule.")


class RetriesRepository:
    async def enabled(self) -> list[RetryRule]:
        async with get_session() as session:
            rows = await session.scalars(select(RetryRuleModel).where(RetryRuleModel.enabled.is_(True)))
            return [RetryRule.model_validate(row) for row in rows]

    async def _serialize(self, session: AsyncSession, rows: list[RetryRuleModel]) -> list[dict]:
        if not rows:
            return []
        links: dict[int, list[dict]] = {row.id: [] for row in rows}
        query = (
            select(ConditionRetryRule.retry_rule_id, ConditionModel.id, ConditionModel.name)
            .join(ConditionModel, ConditionRetryRule.condition_id == ConditionModel.id)
            .where(ConditionRetryRule.retry_rule_id.in_(list(links)))
            .order_by(ConditionModel.priority.desc(), ConditionModel.name)
        )
        for rule_id, condition_id, name in await session.execute(query):
            links[rule_id].append({"id": condition_id, "name": name})
        return [{**RetryRule.model_validate(row).model_dump(), "conditions": links[row.id]} for row in rows]

    async def list_paginated(self, page: int, per_page: int) -> dict:
        async with get_session() as session:
            total = await session.scalar(select(func.count()).select_from(RetryRuleModel)) or 0
            pages = max(1, (total + per_page - 1) // per_page)
            page = min(page, pages)
            query = (
                select(RetryRuleModel)
                .order_by(RetryRuleModel.priority.desc(), RetryRuleModel.id)
                .limit(per_page)
                .offset((page - 1) * per_page)
            )
            items = await self._serialize(session, list(await session.scalars(query)))
            return {"items": items, "pagination": build_pagination(total, page, per_page, pages)}

    async def get(self, rule_id: int) -> dict | None:
        async with get_session() as session:
            row = await session.get(RetryRuleModel, rule_id)
            return (await self._serialize(session, [row]))[0] if row else None

    async def save(self, data: dict[str, Any], rule_id: int | None = None, *, partial: bool = False) -> dict | None:
        async with get_session() as session, session.begin():
            if rule_id is None:
                row = RetryRuleModel()
                session.add(row)
            else:
                row = await session.get(RetryRuleModel, rule_id)
                if row is None:
                    return None
                if partial:
                    data = {**RetryRule.model_validate(row).model_dump(), **data}

            rule = RetryRule.model_validate(data)
            for key, value in rule.model_dump(exclude={"id"}).items():
                setattr(row, key, value)
            await session.flush()
            return (await self._serialize(session, [row]))[0]

    async def delete(self, rule_id: int) -> dict | None:
        async with get_session() as session, session.begin():
            row = await session.get(RetryRuleModel, rule_id)
            if row is None:
                return None
            item = (await self._serialize(session, [row]))[0]
            if item["conditions"]:
                raise RuleInUseError(item["conditions"])
            await session.delete(row)
            return item
