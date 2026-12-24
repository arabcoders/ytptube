from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import text

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncConnection


async def upgrade(c: AsyncConnection) -> None:
    # SQLite gives JSON columns numeric affinity, which rounds large JSON integers.
    await c.execute(
        text("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY NOT NULL,
            value TEXT NOT NULL,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """)
    )


async def downgrade(c: AsyncConnection) -> None:
    await c.execute(text("DROP TABLE IF EXISTS settings"))
