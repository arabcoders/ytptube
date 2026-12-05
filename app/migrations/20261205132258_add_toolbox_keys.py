from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import text

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncConnection


async def _rebuild(c: AsyncConnection, *, upgrade: bool) -> None:
    # SQLite's transaction mode needs a write before it can roll back DDL.
    await c.execute(text("UPDATE toolbox_definitions SET name = name WHERE 0"))
    sequence = await c.scalar(text("SELECT seq FROM sqlite_sequence WHERE name = 'toolbox_definitions'"))
    key_column = "key TEXT UNIQUE," if upgrade else ""
    extension = "TEXT" if upgrade else "TEXT NOT NULL"
    await c.execute(text("ALTER TABLE toolbox_definitions RENAME TO toolbox_definitions_previous"))
    await c.execute(
        text(f"""
        CREATE TABLE toolbox_definitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            default_key TEXT UNIQUE,
            {key_column}
            name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            output_extension {extension},
            supports_overwrite BOOLEAN NOT NULL DEFAULT 0,
            command JSON NOT NULL DEFAULT '[]',
            env JSON NOT NULL DEFAULT '{{}}',
            params JSON NOT NULL DEFAULT '{{}}',
            extras JSON NOT NULL DEFAULT '{{}}'
        )
        """)
    )
    await c.execute(
        text("""
        INSERT INTO toolbox_definitions
            (id, default_key, name, description, output_extension, supports_overwrite, command, env, params, extras)
        SELECT id, default_key, name, description, output_extension, supports_overwrite, command, env, params, extras
        FROM toolbox_definitions_previous
        """)
    )
    await c.execute(text("DROP TABLE toolbox_definitions_previous"))
    if sequence is not None:
        await c.execute(text("DELETE FROM sqlite_sequence WHERE name = 'toolbox_definitions'"))
        await c.execute(
            text("INSERT INTO sqlite_sequence (name, seq) VALUES ('toolbox_definitions', :sequence)"),
            {"sequence": sequence},
        )


async def upgrade(c: AsyncConnection) -> None:
    await _rebuild(c, upgrade=True)


async def downgrade(c: AsyncConnection) -> None:
    if await c.scalar(text("SELECT 1 FROM toolbox_definitions WHERE output_extension IS NULL LIMIT 1")):
        msg = "Remove Toolbox definitions with no managed output before downgrading."
        raise ValueError(msg)
    await _rebuild(c, upgrade=False)
