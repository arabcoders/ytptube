from __future__ import annotations

import os
from typing import Any

from pydantic import ValidationError

from app.features.core.deps import get_session
from app.features.retries.schemas import RetryDefaults
from app.features.settings.deps import get_settings_repo
from app.features.settings.schemas import EffectiveSettings, Group
from app.library.config import Config
from app.library.Singleton import Singleton

GROUPS = {
    "retries": Group(
        schema=RetryDefaults,
        environment={"attempts": "YTP_RETRY", "delay": "YTP_RETRY_DELAY", "fresh": "YTP_RETRY_FRESH"},
    ),
}


class Settings(metaclass=Singleton):
    def __init__(self) -> None:
        self._repo = get_settings_repo()

    @staticmethod
    def get_instance() -> Settings:
        return Settings()

    async def get_all(self) -> dict[str, EffectiveSettings]:
        return {name: await self.get_group(name) for name in GROUPS}

    async def get(self, key: str) -> Any:
        name, _, field = key.partition(".")
        return (await self.get_group(name))["values"][field]

    async def set(self, key: str, value: object) -> Any:
        name, _, field = key.partition(".")
        return (await self.update_group(name, {field: value}))["values"][field]

    async def get_group(self, name: str) -> EffectiveSettings:
        return await self._resolve(name, {})

    async def update_group(self, name: str, changes: dict[str, Any]) -> EffectiveSettings:
        return await self._resolve(name, changes)

    async def _resolve(self, name: str, changes: dict[str, Any]) -> EffectiveSettings:
        group = GROUPS[name]
        config = Config.get_instance()
        overrides = {
            key: getattr(config, variable.removeprefix("YTP_").lower())
            for key, variable in group.environment.items()
            if variable in os.environ
        }
        if locked := changes.keys() & overrides.keys():
            raise ValidationError.from_exception_data(
                name,
                [
                    {
                        "type": "value_error",
                        "loc": (key,),
                        "input": changes[key],
                        "ctx": {"error": ValueError("Managed by environment.")},
                    }
                    for key in sorted(locked)
                ],
            )

        async with get_session() as session, session.begin():
            saved = await self._repo.read(session, name, group.schema.model_fields)
            values = group.schema.model_validate(saved | changes | overrides, extra="forbid").model_dump(mode="json")
            if changes:
                await self._repo.save(session, name, {key: values[key] for key in changes})

        return {
            "values": values,
            "sources": {
                key: "environment" if key in overrides else "database" if key in saved or key in changes else "default"
                for key in values
            },
        }
