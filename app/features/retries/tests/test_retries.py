from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, Mock

import pytest
import pytest_asyncio
from sqlalchemy import text

from app.features.conditions.repository import ConditionsRepository
from app.features.retries import router
from app.features.retries.schemas import RetryDefaults, RetryRule
from app.features.retries.service import Policy
from app.features.settings.service import Settings
from app.library.sqlite_store import SqliteStore

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from pathlib import Path

    from aiohttp.test_utils import TestClient


def test_rule_precedence() -> None:
    defaults = RetryDefaults(attempts=3, delay=120, fresh=True)
    first = RetryRule(id=1, name="First", pattern="error", attempts=1, fresh=False)
    second = RetryRule(id=2, name="Second", pattern="error", delays=[120, 600])
    policy = Policy(defaults=defaults, rules=[second, first])
    assert policy.match("", "Error", 1).rule == first
    assert policy.match("", "Error", 2).rule == second
    assert policy.match("", "Error", 3).fresh
    first.priority = 1
    assert not policy.match("", "Error", 1).fresh
    assert policy.match("", "Error", 2).status == "exhausted"
    first.attempts = 0
    assert policy.match("", "Error", 1).status == "disabled"
    first.enabled = False
    assert policy.match("", "Error", 1).rule == second
    defaults.attempts = 0
    second.attempts = 2
    assert policy.match("", "Error", 1).status == "disabled"


@pytest_asyncio.fixture
async def client(tmp_path: Path, test_client, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[TestClient]:
    SqliteStore._reset_singleton()
    store = SqliteStore.get_instance(db_path=str(tmp_path / "rules.db"))
    group = {"values": {"attempts": 2, "delay": 0, "fresh": True}}
    monkeypatch.setattr(Settings, "get_group", AsyncMock(return_value=group))
    notify = Mock()

    async def write(request):
        return await router.retry_write(request, notify)

    try:
        await asyncio.wait_for(store.get_connection(), 10)
        yield await test_client(dict.fromkeys(["retry_add", "retry_patch", "retry_update", "retry_delete"], write))
    finally:
        await asyncio.wait_for(store.close(), 5)
        SqliteStore._reset_singleton()


@pytest.mark.asyncio
async def test_pattern_only(client: TestClient) -> None:
    async with asyncio.timeout(10):
        await client.post("/api/retries/", json={"name": "Other", "pattern": "timeout"})
        match = {"pattern": r"(?P<code>50[23])", "extractor": "Example", "regex": True}
        sample = {"match": match, "extractor": "example", "error": "timeout 503"}
        path = "/api/retries/test"
        assert await (await client.post(path, json=sample)).json() == {"status": True}
        assert await (await client.post(path, json={**sample, "extractor": "other"})).json() == {"status": False}
        match["regex"] = False
        assert await (await client.post(path, json=sample)).json() == {"status": False}
        match.update(pattern="[", regex=True)
        assert (await client.post(path, json=sample)).status == 400


@pytest.mark.asyncio
async def test_rule_edits(client: TestClient) -> None:
    async with asyncio.timeout(10):
        payload = {"name": "Transient", "pattern": "HTTP Error 50[234]", "regex": True, "delays": [10, 30]}
        response = await client.post("/api/retries/", json=payload)
        assert response.status == 200
        rule = await response.json()
        path = f"/api/retries/{rule['id']}"
        assert (await client.post("/api/retries/", json=payload)).status == 409
        assert (await client.patch(path, json={"pattern": "["})).status == 400
        assert (await client.patch(path, json={"delays": [False]})).status == 400
        assert (await client.patch(path, json={"priority": 2**63})).status == 400
        assert (await client.get(f"/api/retries/{2**63}")).status == 404
        assert await (await client.get(path)).json() == rule
        renamed = await (await client.patch(path, json={"name": "Renamed"})).json()
        assert renamed == {**rule, "name": "Renamed"}
        page = await (await client.get("/api/retries/?per_page=1")).json()
        assert page["items"] == [renamed]
        assert page["pagination"]["total"] == 1
        replaced = await (await client.put(path, json={"name": "Literal", "pattern": "["})).json()
        assert replaced["regex"] is False
        assert replaced["delays"] == []
        assert await (await client.delete(path)).json() == replaced
        assert (await client.get(path)).status == 404


@pytest.mark.asyncio
async def test_linked_preview(client: TestClient) -> None:
    async with asyncio.timeout(10):
        payload = {"name": "Transient", "pattern": "timeout", "delays": [30, 60]}
        rule = await (await client.post("/api/retries/", json=payload)).json()
        path = f"/api/retries/{rule['id']}"
        repo = ConditionsRepository.get_instance()
        linked = await repo.create(
            {
                "name": "Fallback",
                "filter": "retry_attempt = 2",
                "retry_rules": [rule["id"]],
                "cli": "--proxy http://example.org",
            }
        )
        async with SqliteStore.get_instance().sessionmaker()() as session:
            assert await session.scalar(text("PRAGMA foreign_keys")) == 1
        conflict = await client.delete(path)
        assert conflict.status == 409
        summary = {"id": linked.id, "name": linked.name}
        assert (await conflict.json())["conditions"] == [summary]

        sample = {"error": "Timeout", "attempt": 2}
        preview = await (await client.post("/api/retries/test", json=sample)).json()
        assert preview["condition"] == summary
        assert preview["delay"] == 60
        assert preview["fresh"] is True
        assert "proxy" not in str(preview)
        sample["rule"] = {**payload, "id": rule["id"], "enabled": False}
        draft = await (await client.post("/api/retries/test", json=sample)).json()
        assert draft["status"] == "unmatched"
        assert (await (await client.get(path)).json())["enabled"] is True
        await repo.delete(linked.id)
        assert (await client.delete(path)).status == 200
