from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.features.conditions.models import ConditionModel
from app.features.core.deps import get_session
from app.features.retries.migration import Migration
from app.features.retries.models import ConditionRetryRule, RetryRuleModel
from app.features.retries.service import Retries
from app.features.settings.models import SettingModel
from app.library import migrate as schema
from app.library.config import Config
from app.library.sqlite_store import SqliteStore
from app.tests.helpers import set_test_env


@pytest_asyncio.fixture
async def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[SqliteStore]:
    set_test_env(monkeypatch, {"config_path": tmp_path, "file_logging": False})
    Config._reset_singleton()
    SqliteStore._reset_singleton()
    db = SqliteStore.get_instance(str(tmp_path / "test.db"))
    try:
        await asyncio.wait_for(db.get_connection(), 5)
        yield db
    finally:
        await asyncio.wait_for(db.close(), 5)
        SqliteStore._reset_singleton()
        Config._reset_singleton()


@pytest.mark.asyncio
async def test_clean_install(store: SqliteStore, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("YTP_RETRY", "2")
    monkeypatch.setenv("YTP_RETRY_DELAY", "60")
    monkeypatch.setenv("YTP_RETRY_FRESH", "true")
    await Retries.get_instance().start()
    assert not await Migration(Config.get_instance()).should_run()
    policy = await Retries.get_instance().policy()
    rules = {rule.name: rule for rule in policy.rules}
    assert rules.keys() == {"HTTP errors", "bytes read"}
    assert all(not rule.extractor and not rule.delays for rule in policy.rules)
    for code in (403, 410, 416, 522):
        assert policy.match("Example", f"http error {code}: failed", 1).rule == rules["HTTP errors"]
    assert policy.match("Example", "HTTP Error 4030", 1).rule is None
    assert policy.match("Example", "10 bytes read", 1).rule == rules["bytes read"]
    decision = policy.match("YouTube", "http error 403", 2)
    assert (decision.limit, decision.delay, decision.fresh) == (2, 60, True)
    async with get_session() as session, session.begin():
        assert await session.scalar(select(SettingModel)) is None
        await session.execute(delete(RetryRuleModel))
        await session.execute(delete(SettingModel))

    await asyncio.wait_for(store.close(), 5)
    await asyncio.wait_for(Retries.get_instance().start(), 5)
    assert not (await Retries.get_instance().policy()).rules


@pytest.mark.asyncio
async def test_import_overlaps(store: SqliteStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("YTP_RETRY", "5")
    monkeypatch.setenv("YTP_RETRY_DELAY", "60")
    source = tmp_path / "config.toml"
    content = """# [downloads.retry_errors]
[auth]
external_user = 'owner'
[downloads.retry_errors] # keep this
global = [' reset ', { regex = 'HTTP Error 50[234]\\b' }]
YouTube = [{ contains = 'HTTP Error', delay = 1800 }]
youtube = [{ regex = 'temporary', delay = [0, 900, 7200] }]
[other]
value = "[downloads.retry_errors]"
"""
    source.write_text(content, encoding="utf-8", newline="\r\n")
    source.chmod(0o640)
    before = source.read_bytes()
    await Retries.get_instance().start()
    Config._reset_singleton()
    assert Config.get_instance().external_auth.external_user == "owner"
    assert source.read_bytes() == before.replace(b"\n[downloads.retry_errors]", b"\n[downloads.retry_errors_backup]")
    assert source.stat().st_mode & 0o777 == 0o640
    policy = await Retries.get_instance().policy()
    assert len({rule.name for rule in policy.rules}) == 6
    assert {rule.priority for rule in policy.rules} == {0}
    assert {rule.extractor for rule in policy.rules} == {"", "youtube"}
    assert any(rule.pattern == " reset " and not rule.regex for rule in policy.rules)
    assert policy.match("Other", "http error 502", 1).delay == 60
    error = "TEMPORARY: HTTP ERROR 403"
    assert [policy.match("YouTube", error, n).delay for n in range(1, 6)] == [1800, 1800, 7200, 7200, 7200]
    assert [policy.match("youtube", "temporary", n).delay for n in range(1, 4)] == [0, 900, 7200]
    assert policy.match("Other", error, 3).delay == 60
    assert not await store.fetch_raw("SELECT * FROM condition_retry_rules")

    Config._reset_singleton()
    source.write_text("[downloads.retry_errors]\nglobal = [403]\n", encoding="utf-8")
    await Retries.get_instance().start()
    assert len((await Retries.get_instance().policy()).rules) == 6


@pytest.mark.asyncio
@pytest.mark.parametrize("reason", ["readonly", "existing", "multiline"])
async def test_backup_conflicts(store: SqliteStore, tmp_path: Path, reason: str) -> None:
    source = tmp_path / "config.toml"
    content = "[downloads.retry_errors]\nglobal = ['temporary']\n"
    if reason == "existing":
        content += "[downloads.retry_errors_backup]\nglobal = ['previous']\n"
    if reason == "multiline":
        content += "notes = ['''example\n[downloads.retry_errors]\n''']\n"
    source.write_text(content, encoding="utf-8")
    if reason == "readonly":
        source.chmod(0o444)

    await Retries.get_instance().start()
    assert source.read_text(encoding="utf-8") == content
    assert len(await store.fetch_raw("SELECT * FROM retry_rules WHERE pattern = 'temporary'")) == 1
    await store.execute_raw("DELETE FROM retry_rules")
    await Retries.get_instance().start()
    assert not await store.fetch_raw("SELECT * FROM retry_rules")


@pytest.mark.asyncio
async def test_inactive_scopes(store: SqliteStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("YTP_RETRY", "2")
    (tmp_path / "config.toml").write_text(
        '[downloads.retry_errors]\n"" = ["timeout"]\n" global " = ["reset"]\n" youtube " = ["busy"]\n',
        encoding="utf-8",
    )
    await Retries.get_instance().start()
    policy = await Retries.get_instance().policy()
    assert policy.match("youtube", "timeout reset busy", 1).status == "unmatched"
    assert len(await store.fetch_raw("SELECT * FROM retry_rules WHERE enabled = 0")) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("delay", ["-1", "true", "1.5", "'60'", "[]", "[0, -1]", "[60, false]"])
async def test_invalid_delay(store: SqliteStore, tmp_path: Path, delay: str) -> None:
    (tmp_path / "config.toml").write_text(
        f"[downloads.retry_errors]\nyoutube = [{{ contains = 'temporary', delay = {delay} }}]\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match=r"downloads\.retry_errors\.youtube\[0\]\.delay"):
        await Migration(Config.get_instance()).migrate()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "content",
    [
        "[downloads]\nretry_errors = ['Connection reset by peer']\n",
        "[downloads.retry_errors]\nglobal = 'Connection reset by peer'\n",
        "[downloads.retry_errors]\nyoutube = ['  ']\n",
        "[downloads.retry_errors]\nyoutube = [403]\n",
        "[downloads.retry_errors]\nyoutube = [{ regex = '  ' }]\n",
        "[downloads.retry_errors]\nyoutube = [{ regex = 403 }]\n",
        "[downloads.retry_errors]\nyoutube = [{ contains = '  ' }]\n",
        "[downloads.retry_errors]\nyoutube = [{ contains = 'temporary', regex = '403' }]\n",
        "[downloads.retry_errors]\nyoutube = [{ pattern = 'HTTP Error 50[234]' }]\n",
    ],
)
async def test_invalid_rules(store: SqliteStore, tmp_path: Path, content: str) -> None:
    (tmp_path / "config.toml").write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match=r"downloads\.retry_errors"):
        await Migration(Config.get_instance()).migrate()
    assert not await store.fetch_raw("SELECT * FROM retry_rules")


@pytest.mark.asyncio
async def test_import_rollback(store: SqliteStore, tmp_path: Path) -> None:
    source = tmp_path / "config.toml"
    source.write_text("[downloads.retry_errors]\nyoutube = ['literal', { regex = '[private' }]\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"downloads\.retry_errors\.youtube\[1\]\.regex") as exc:
        await Migration(Config.get_instance()).migrate()
    assert "private" not in str(exc.value)
    assert "[downloads.retry_errors]" in source.read_text(encoding="utf-8")

    Config._reset_singleton()
    source.write_text("[downloads.retry_errors]\nyoutube = ['private']\n", encoding="utf-8")
    await store.execute_raw("""
        CREATE TRIGGER interrupt BEFORE INSERT ON retry_rules WHEN new.pattern = 'private'
        BEGIN SELECT RAISE(ABORT, 'interrupted'); END
    """)
    with pytest.raises(RuntimeError, match="retry rules") as failure:
        await Retries.get_instance().start()
    assert "private" not in str(failure.value)
    assert "[downloads.retry_errors]" in source.read_text(encoding="utf-8")
    assert not await store.fetch_raw("SELECT * FROM retry_rules")
    await store.execute_raw("DROP TRIGGER interrupt")
    await Retries.get_instance().start()
    assert "[downloads.retry_errors_backup]" in source.read_text(encoding="utf-8")
    assert len(await store.fetch_raw("SELECT * FROM retry_rules")) == 3


@pytest.mark.asyncio
async def test_upgrade_links(store: SqliteStore) -> None:
    from app.main import ROOT_PATH

    conn = await store.get_connection()
    await schema.downgrade(conn, ROOT_PATH / "migrations", "20261205132258")
    await store.execute_raw("INSERT INTO conditions (name, filter) VALUES ('existing', 'duration > 10')")
    await schema.upgrade(conn, ROOT_PATH / "migrations")
    await Retries.get_instance().start()
    async with get_session() as session, session.begin():
        condition = (await session.scalars(select(ConditionModel))).one()
        assert condition.retry_rules == []
        rule = (await session.scalars(select(RetryRuleModel))).first()
        assert rule is not None
        condition.retry_rules = [rule.id]

    async with get_session() as session:
        with pytest.raises(IntegrityError):
            await session.execute(delete(RetryRuleModel))

    async with get_session() as session, session.begin():
        await session.execute(delete(ConditionModel))
        assert await session.scalar(select(ConditionRetryRule)) is None
