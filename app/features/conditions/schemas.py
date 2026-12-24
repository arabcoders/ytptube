from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.features.core.schemas import Pagination
from app.features.core.utils import parse_int
from app.features.retries.schemas import RuleId
from app.features.ytdlp.mini_filter import match_str


class RetrySample(BaseModel):
    condition: str = Field(min_length=1)
    url: str = ""
    retry_attempt: int = Field(default=1, strict=True, ge=1)
    retry_limit: int = Field(default=1, strict=True, ge=0)
    retry_error: str = ""
    retry_rule: str = ""
    extractor: str = ""


class Condition(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, from_attributes=True)

    id: int | None = None
    name: str = Field(min_length=1)
    filter: str = ""
    cli: str = ""
    extras: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True
    priority: int = 0
    description: str = ""
    retry_rules: list[RuleId] = Field(default_factory=list)

    @field_validator("filter")
    @classmethod
    def _validate_filter(cls, value: str) -> str:
        try:
            match_str(value, {})
        except Exception as exc:
            msg: str = f"Invalid filter. '{exc!s}'."
            raise ValueError(msg) from exc
        return value

    @field_validator("cli")
    @classmethod
    def _validate_cli(cls, value: str) -> str:
        if not value:
            return ""
        try:
            from app.features.ytdlp.utils import arg_converter

            arg_converter(args=value)
        except ModuleNotFoundError:
            return value
        except Exception as exc:
            msg: str = f"Invalid command options for yt-dlp. '{exc!s}'."
            raise ValueError(msg) from exc
        return value

    @field_validator("priority", mode="before")
    @classmethod
    def _normalize_priority(cls, value: Any) -> int:
        return parse_int(value, field="Priority", minimum=0)

    @field_validator("enabled", mode="before")
    @classmethod
    def _validate_enabled(cls, value: Any) -> bool:
        if not isinstance(value, bool):
            msg: str = "Enabled must be a boolean."
            raise ValueError(msg)
        return value

    @model_validator(mode="after")
    def _validate_cli_or_extras(self) -> Condition:
        if not self.cli and not self.extras:
            msg: str = "Either cli or extras must be set."
            raise ValueError(msg)
        return self


class ConditionPatch(BaseModel):
    """
    Model for patching Condition fields. All fields are optional.
    """

    model_config = ConfigDict(str_strip_whitespace=True, from_attributes=True)

    id: int | None = None
    name: str | None = None
    filter: str | None = None
    cli: str | None = None
    extras: dict[str, Any] | None = None
    enabled: bool | None = None
    priority: int | None = None
    description: str | None = None
    retry_rules: list[RuleId] = Field(default_factory=list)

    _validate_filter = field_validator("filter")(Condition._validate_filter)
    _validate_cli = field_validator("cli")(Condition._validate_cli)
    _normalize_priority = field_validator("priority", mode="before")(Condition._normalize_priority)
    _validate_enabled = field_validator("enabled", mode="before")(Condition._validate_enabled)


class ConditionList(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    items: list[Condition] = Field(default_factory=list)
    pagination: Pagination
