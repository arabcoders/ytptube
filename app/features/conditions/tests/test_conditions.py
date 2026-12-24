from __future__ import annotations

import asyncio
from functools import partial
from unittest.mock import Mock

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.features.conditions import router
from app.features.conditions.repository import ConditionsRepository
from app.features.conditions.service import Conditions
from app.features.retries.models import ConditionRetryRule, RetryRuleModel
from app.library.encoder import Encoder
from app.library.sqlite_store import SqliteStore
from app.tests.helpers import make_in_memory_db_path, url_for


@pytest_asyncio.fixture
async def repo():
    Conditions._reset_singleton()
    ConditionsRepository._reset_singleton()
    SqliteStore._reset_singleton()

    store = SqliteStore(db_path=make_in_memory_db_path("conditions-repository"))
    try:
        async with asyncio.timeout(10):
            await store.get_connection()
        yield ConditionsRepository.get_instance()
    finally:
        async with asyncio.timeout(10):
            await store.close()
        Conditions._reset_singleton()
        ConditionsRepository._reset_singleton()
        SqliteStore._reset_singleton()


class TestConditionsRepository:
    @pytest.mark.asyncio
    async def test_create_condition(self, repo):
        data = {
            "name": "Test Condition",
            "filter": "duration > 60",
            "cli": "--format best",
            "enabled": True,
            "priority": 10,
            "description": "Test description",
            "extras": {"key": "value"},
        }

        model = await repo.create(data)

        assert model.id is not None
        assert model.name == "Test Condition"
        assert model.filter == "duration > 60"
        assert model.cli == "--format best"
        assert model.enabled is True
        assert model.priority == 10
        assert model.description == "Test description"
        assert model.extras == {"key": "value"}

    @pytest.mark.asyncio
    async def test_create_with_defaults(self, repo):
        data = {
            "name": "Minimal",
            "filter": "duration > 30",
        }

        model = await repo.create(data)

        assert model.cli == ""
        assert model.enabled is True
        assert model.priority == 0
        assert model.description == ""
        assert model.extras == {}

    @pytest.mark.asyncio
    async def test_get_by_id(self, repo):
        created = await repo.create({"name": "Get Test", "filter": "duration > 40"})

        retrieved = await repo.get(created.id)

        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.name == "Get Test"

    @pytest.mark.asyncio
    async def test_get_by_name(self, repo):
        await repo.create({"name": "Named Test", "filter": "duration > 50"})

        retrieved = await repo.get("Named Test")

        assert retrieved is not None
        assert retrieved.name == "Named Test"

    @pytest.mark.asyncio
    async def test_get_nonexistent(self, repo):
        result = await repo.get(99999)
        assert result is None

        result = await repo.get("nonexistent")
        assert result is None

    @pytest.mark.asyncio
    async def test_update_condition(self, repo):
        created = await repo.create({"name": "Update Test", "filter": "duration > 60"})

        updated = await repo.update(
            created.id,
            {
                "name": "Updated Name",
                "priority": 5,
                "extras": {"updated": True},
            },
        )

        assert updated.name == "Updated Name"
        assert updated.priority == 5
        assert updated.extras == {"updated": True}
        assert updated.filter == "duration > 60"

    @pytest.mark.asyncio
    async def test_update_nonexistent_raises(self, repo):
        with pytest.raises(KeyError):
            await repo.update(99999, {"name": "Should Fail"})

    @pytest.mark.asyncio
    async def test_delete_condition(self, repo):
        created = await repo.create({"name": "Delete Test", "filter": "duration > 70"})

        deleted = await repo.delete(created.id)

        assert deleted.id == created.id

        result = await repo.get(created.id)
        assert result is None, "Deleted condition should not be retrievable"

    @pytest.mark.asyncio
    async def test_delete_nonexistent_raises(self, repo):
        with pytest.raises(KeyError):
            await repo.delete(99999)

    @pytest.mark.asyncio
    async def test_list_paginated(self, repo):
        for i in range(5):
            await repo.create({"name": f"Item {i}", "filter": "duration > 10", "priority": i})

        items, total, page, total_pages = await repo.list_paginated(page=1, per_page=2)

        assert len(items) == 2
        assert total == 5
        assert page == 1
        assert total_pages == 3

    @pytest.mark.asyncio
    async def test_list_ordering(self, repo):
        await repo.create({"name": "B", "filter": "test", "priority": 1})
        await repo.create({"name": "A", "filter": "test", "priority": 1})
        await repo.create({"name": "C", "filter": "test", "priority": 2})

        items = await repo.all()

        assert items[0].name == "C", "Highest priority should be first"
        assert items[1].name == "A", "Same priority sorted alphabetically"
        assert items[2].name == "B", "Same priority sorted alphabetically"

    @pytest.mark.asyncio
    async def test_get_name_without_id(self, repo):
        first = await repo.create({"name": "Duplicate", "filter": "test"})

        result = await repo.get_by_name("Duplicate", exclude_id=first.id)
        assert result is None

        result = await repo.get_by_name("Duplicate", exclude_id=None)
        assert result is not None

    @pytest.mark.asyncio
    async def test_replace_all(self, repo):
        await repo.create({"name": "Old 1", "filter": "test"})
        await repo.create({"name": "Old 2", "filter": "test"})

        new_items = [
            {"name": "New 1", "filter": "duration > 10"},
            {"name": "New 2", "filter": "duration > 20"},
        ]

        result = await repo.replace_all(new_items)

        assert len(result) == 2

        all_items = await repo.all()
        assert len(all_items) == 2
        assert {item.name for item in all_items} == {"New 1", "New 2"}


@pytest.mark.asyncio
async def test_link_updates(repo: ConditionsRepository, test_client) -> None:
    notify = Mock()
    encoder = Encoder()
    async with asyncio.timeout(10):
        async with repo.session() as session:
            session.add_all([RetryRuleModel(id=i, name=str(i), pattern="403") for i in (1, 2)])
            await session.commit()

        client = await test_client(
            {
                "condition_add": partial(router.conditions_add, encoder=encoder, notify=notify),
                "condition_patch": partial(router.conditions_update, encoder=encoder, notify=notify),
                "condition_update": partial(router.conditions_update, encoder=encoder, notify=notify),
            }
        )
        payload = {"name": "One", "filter": "retry_attempt = 1", "extras": {"set_preset": "backup"}}
        created = await client.post(url_for("condition_add"), json={**payload, "retry_rules": [2, 1]})
        assert created.status == 200
        item = await created.json()
        assert item["retry_rules"] == [1, 2]
        page, *_ = await repo.list_paginated(1, 5)
        assert page[0].retry_rules == [1, 2]
        path = url_for("condition_patch", id=str(item["id"]))
        edited = await client.patch(path, json={"priority": 9})
        assert (await edited.json())["retry_rules"] == [1, 2]
        for invalid in ([1, 99], [1, 1], [True], [-1], ["2"], None):
            rejected = await client.patch(path, json={"retry_rules": invalid, "name": "Rejected"})
            assert rejected.status == 400
            assert "retry_rules" in str((await rejected.json())["detail"])
        assert notify.emit.call_count == 2
        saved = await repo.get(item["id"])
        assert saved and saved.name == "One" and saved.retry_rules == [1, 2]
        edited = await client.patch(path, json={"retry_rules": [2]})
        assert (await edited.json())["retry_rules"] == [2]
        replaced = await client.put(path, json=payload)
        assert (await replaced.json())["retry_rules"] == [2]
        saved = await client.post(url_for("condition_add"), json={**payload, "id": item["id"]})
        assert (await saved.json())["retry_rules"] == [2]
        replaced = await client.put(path, json={**payload, "retry_rules": []})
        assert (await replaced.json())["retry_rules"] == []
        await repo.update(item["id"], {"retry_rules": [1]})
        deleted = await repo.delete(item["id"])
        assert deleted.retry_rules == [1]
        async with repo.session() as session:
            assert not (await session.scalars(select(ConditionRetryRule))).all()


@pytest.mark.asyncio
async def test_retry_matching(repo: ConditionsRepository) -> None:
    async with asyncio.timeout(10):
        async with repo.session() as session:
            session.add(RetryRuleModel(id=1, name="Network", pattern="403"))
            await session.commit()

        await repo.create({"name": "Ordinary", "filter": "duration > 20"})
        await repo.create({"name": "No context", "filter": "retry_attempt", "priority": 10})
        linked = {"retry_rules": [1], "priority": 20}
        first = await repo.create({**linked, "name": "First", "filter": "retry_attempt = 1"})
        await repo.create({**linked, "name": "Later", "filter": "retry_attempt >= 2"})
        await repo.create({**linked, "name": "Deferred", "filter": "!title", "priority": 30})
        service = Conditions.get_instance()
        info = {"duration": 30, "retry_attempt": 1}
        ordinary = await service.match(info)
        assert ordinary and ordinary.name == "Ordinary"
        assert await service.single_match(first.id, info) is None
        assert await service.match(info, retry_rule_id=2, incomplete=True) is None
        for ignored in ([first.id], ["First"], ["*"]):
            assert await service.match(info, ignore_conditions=ignored, retry_rule_id=1, incomplete=True) is None
        for attempt, name in [(1, "First"), (2, "Later")]:
            info["retry_attempt"] = attempt
            match = await service.match(info, retry_rule_id=1, incomplete=True)
            assert match and match.name == name


@pytest.mark.asyncio
async def test_retry_sample(test_client) -> None:
    async with asyncio.timeout(10):
        handler = partial(router.conditions_test, encoder=Encoder(), cache=None, config=None)
        client = await test_client({"condition_test": handler})
        sample = {
            "condition": "retry_attempt = 2 & retry_limit = 3 & retry_error *= 'HTTP Error 403' & retry_rule = Network",
            "retry_attempt": 2,
            "retry_limit": 3,
            "retry_error": "HTTP Error 403 sensitive details",
            "retry_rule": "Network",
        }
        response = await client.post(url_for("condition_test"), json=sample)
        result = await response.json()
        assert result["status"] is True
        assert "sensitive" not in str(result)
        sample["condition"] = "extractor = example & extractor_key = Example & url ^= 'https://example.com/'"
        sample["extractor"] = "Example"
        sample["url"] = "https://example.com/video?token=sensitive"
        response = await client.post(url_for("condition_test"), json=sample)
        result = await response.json()
        assert result["status"] is True
        assert "sensitive" not in str(result)
        sample["condition"] = "extractor = example & !duration"
        response = await client.post(url_for("condition_test"), json=sample)
        assert (await response.json())["status"] is False
        sample["retry_attempt"] = 0
        response = await client.post(url_for("condition_test"), json=sample)
        assert response.status == 400
