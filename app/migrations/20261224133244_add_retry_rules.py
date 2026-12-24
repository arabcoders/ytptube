from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import text

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncConnection


async def upgrade(c: AsyncConnection) -> None:
    await c.execute(
        text("""
        CREATE TABLE IF NOT EXISTS retry_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL DEFAULT '',
            extractor TEXT NOT NULL DEFAULT '',
            pattern TEXT NOT NULL,
            regex BOOLEAN NOT NULL DEFAULT 0,
            delays JSON NOT NULL DEFAULT '[]',
            attempts INTEGER,
            fresh BOOLEAN,
            priority INTEGER NOT NULL DEFAULT 0,
            enabled BOOLEAN NOT NULL DEFAULT 1,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """)
    )
    await c.execute(
        text("""
        CREATE TABLE IF NOT EXISTS condition_retry_rules (
            condition_id INTEGER NOT NULL REFERENCES conditions(id) ON DELETE CASCADE,
            retry_rule_id INTEGER NOT NULL REFERENCES retry_rules(id) ON DELETE RESTRICT,
            PRIMARY KEY (condition_id, retry_rule_id)
        )
        """)
    )
    await c.execute(
        text("CREATE INDEX IF NOT EXISTS ix_condition_retry_rules_rule ON condition_retry_rules (retry_rule_id)")
    )
    await c.execute(text("CREATE TABLE IF NOT EXISTS retry_rule_imports (source TEXT PRIMARY KEY NOT NULL)"))


async def downgrade(c: AsyncConnection) -> None:
    await c.execute(text("DROP TABLE IF EXISTS retry_rule_imports"))
    await c.execute(text("DROP TABLE IF EXISTS condition_retry_rules"))
    await c.execute(text("DROP TABLE IF EXISTS retry_rules"))
