from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from app.features.core.models import utcnow
from app.features.settings.models import SettingModel

if TYPE_CHECKING:
    from collections.abc import Iterable

    from sqlalchemy.ext.asyncio import AsyncSession


class SettingsRepository:
    async def read(self, session: AsyncSession, group: str, fields: Iterable[str]) -> dict[str, object]:
        keys = [f"{group}.{field}" for field in fields]
        rows = await session.scalars(select(SettingModel).where(SettingModel.key.in_(keys)))
        return {row.key.removeprefix(f"{group}."): row.value for row in rows}

    async def save(self, session: AsyncSession, group: str, values: dict[str, object]) -> None:
        stmt = insert(SettingModel).values([{"key": f"{group}.{key}", "value": value} for key, value in values.items()])
        await session.execute(
            stmt.on_conflict_do_update(
                index_elements=[SettingModel.key], set_={"value": stmt.excluded.value, "updated_at": utcnow()}
            )
        )
