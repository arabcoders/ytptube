from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal, TypedDict

if TYPE_CHECKING:
    from pydantic import BaseModel


@dataclass(frozen=True, kw_only=True)
class Group:
    schema: type[BaseModel]
    environment: dict[str, str]


class EffectiveSettings(TypedDict):
    values: dict[str, Any]
    sources: dict[str, Literal["environment", "database", "default"]]
