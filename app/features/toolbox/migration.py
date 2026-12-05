from __future__ import annotations

from sqlalchemy import case, func, select, update

from app.features.core.deps import get_session
from app.features.core.migration import Migration as FeatureMigration
from app.features.toolbox.models import ToolboxDefinitionModel


class Migration(FeatureMigration):
    name = "toolbox_keys"

    async def should_run(self) -> bool:
        async with get_session() as session:
            query = select(ToolboxDefinitionModel.id).where(ToolboxDefinitionModel.key.is_(None)).limit(1)
            return await session.scalar(query) is not None

    async def migrate(self) -> None:
        model = ToolboxDefinitionModel
        suffix = case(
            (model.default_key.is_not(None), model.default_key),
            else_=func.lower(func.hex(func.randomblob(16))),
        )
        async with get_session() as session:
            await session.execute(update(model).where(model.key.is_(None)).values(key="tool." + suffix))
            await session.commit()
