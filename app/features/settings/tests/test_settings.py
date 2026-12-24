from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator
from datetime import UTC
from functools import partial
from pathlib import Path
from unittest.mock import Mock

import pytest
import pytest_asyncio
from pydantic import ValidationError
from sqlalchemy import select

from app.features.core.deps import get_session
from app.features.core.schemas import CEAction, CEFeature, ConfigEvent
from app.features.settings import router
from app.features.settings.models import SettingModel
from app.features.settings.service import Settings
from app.library.config import Config
from app.library.Events import EventBus, Events
from app.library.sqlite_store import SqliteStore
from app.tests.helpers import make_in_memory_db_path, set_test_env, url_for


@pytest_asyncio.fixture
async def settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Settings]:
    set_test_env(monkeypatch, {"config_path": tmp_path, "file_logging": False})
    Config._reset_singleton()
    Settings._reset_singleton()
    SqliteStore._reset_singleton()
    store = SqliteStore.get_instance(make_in_memory_db_path("settings"))
    try:
        await asyncio.wait_for(store.get_connection(), 5)
        yield Settings.get_instance()
    finally:
        await asyncio.wait_for(store.close(), 5)
        SqliteStore._reset_singleton()
        Settings._reset_singleton()
        Config._reset_singleton()


@pytest.mark.asyncio
async def test_setting_values(settings: Settings) -> None:
    assert await settings.get_group("retries") == {
        "values": {"attempts": 0, "delay": 0, "fresh": False},
        "sources": {"attempts": "default", "delay": "default", "fresh": "default"},
    }
    await settings.set("retries.attempts", 4)
    await settings.update_group("retries", {"delay": 30, "fresh": True})
    await settings.set("retries.delay", 0)
    assert await settings.get("retries.attempts") == 4
    assert await settings.get("retries.fresh") is True
    assert (await settings.get_group("retries"))["sources"] == dict.fromkeys(("attempts", "delay", "fresh"), "database")
    async with get_session() as session:
        rows = {row.key: row for row in await session.scalars(select(SettingModel))}
        assert rows["retries.fresh"].value is True
        assert rows["retries.delay"].value == 0 and type(rows["retries.delay"].value) is int
        assert all(row.updated_at.tzinfo is UTC for row in rows.values())


@pytest.mark.asyncio
@pytest.mark.parametrize("disabled", ["0", "-1"])
async def test_restart_overrides(
    settings: Settings, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, disabled: str
) -> None:
    await settings.update_group("retries", {"attempts": 4, "fresh": True})
    env = tmp_path / ".env"
    env.write_text("YTP_RETRY=8\nYTP_RETRY_FRESH=false\n", encoding="utf-8")
    monkeypatch.setenv("YTP_RETRY", disabled)
    Config._reset_singleton()
    try:
        assert await settings.update_group("retries", {"delay": 5}) == {
            "values": {"attempts": 0, "delay": 5, "fresh": False},
            "sources": {"attempts": "environment", "delay": "database", "fresh": "environment"},
        }
    finally:
        env.unlink()
        monkeypatch.delenv("YTP_RETRY")
        os.environ.pop("YTP_RETRY_FRESH", None)
    Config._reset_singleton()
    assert (await settings.get_group("retries"))["values"] == {"attempts": 4, "delay": 5, "fresh": True}


@pytest.mark.asyncio
async def test_large_delay(settings: Settings) -> None:
    await settings.set("retries.delay", 2**63 + 1)
    assert await settings.get("retries.delay") == 2**63 + 1


@pytest.mark.asyncio
@pytest.mark.parametrize("bad", [{"attempts": -1}, {"fresh": 1}, {"delay": False}, {"delay": 1.5}, {"delay": "5"}])
async def test_invalid_group(settings: Settings, bad: dict) -> None:
    saved = await settings.update_group("retries", {"attempts": 1, "fresh": False})
    with pytest.raises(ValidationError):
        await settings.update_group("retries", {"attempts": 3, "fresh": True, "delay": 10, **bad})
    assert await settings.get_group("retries") == saved


@pytest.mark.asyncio
async def test_settings_api(settings: Settings, monkeypatch: pytest.MonkeyPatch, test_client) -> None:
    monkeypatch.setenv("YTP_RETRY", "3")
    Config._reset_singleton()
    notify = Mock(spec=EventBus)

    async def list_groups(request):
        return await router.settings_list()

    client = await test_client(
        {"settings_list": list_groups, "settings_patch": partial(router.settings_patch, notify=notify)}
    )
    url = url_for("settings_get", group="retries")
    before = await (await client.get(url)).json()
    assert before["sources"] == {"attempts": "environment", "delay": "default", "fresh": "default"}
    assert (await client.get(url_for("settings_get", group="auth"))).status == 404
    assert (await client.patch(url_for("settings_patch", group="auth"), json={"external_user": "x"})).status == 404
    for field in ("attempts", "unknown"):
        response = await client.patch(url, json={field: 1, "delay": 30, "fresh": True})
        assert response.status == 400
        assert (await response.json())["detail"][0]["loc"] == [field]
        assert await settings.get_group("retries") == before
    notify.emit.assert_not_called()

    response = await client.patch(url, json={"delay": 30, "fresh": True})
    assert response.status == 200
    saved = await response.json()
    assert saved == {
        "values": {"attempts": 3, "delay": 30, "fresh": True},
        "sources": {"attempts": "environment", "delay": "database", "fresh": "database"},
    }
    notify.emit.assert_called_once_with(
        Events.CONFIG_UPDATE,
        data=ConfigEvent(feature=CEFeature.SETTINGS, action=CEAction.UPDATE, data={"group": "retries", **saved}),
    )
    assert await (await client.get(url_for("settings_list"))).json() == {"retries": saved}
    async with get_session() as session:
        assert await session.get(SettingModel, "retries.attempts") is None
