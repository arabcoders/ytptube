from __future__ import annotations

import re
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, StringConstraints, ValidationInfo, field_validator

SQLITE_MAX = 2**63 - 1
RuleId = Annotated[int, Field(strict=True, gt=0, le=SQLITE_MAX)]


class RetryDefaults(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    attempts: NonNegativeInt = 0
    delay: NonNegativeInt = 0
    fresh: bool = False


class RetryPattern(BaseModel):
    model_config = ConfigDict(strict=True, from_attributes=True)

    extractor: str = ""
    regex: bool = False
    pattern: str

    @field_validator("extractor")
    @classmethod
    def _normalize_extractor(cls, value: str) -> str:
        return value.strip().casefold()

    @field_validator("pattern")
    @classmethod
    def _validate_pattern(cls, value: str, info: ValidationInfo) -> str:
        if not value.strip():
            msg = "Pattern cannot be blank."
            raise ValueError(msg)
        if info.data.get("regex"):
            try:
                re.compile(value, re.IGNORECASE)
            except (re.error, OverflowError, RecursionError) as exc:
                msg = "Invalid regular expression."
                raise ValueError(msg) from exc
        return value

    def matches(self, extractor: str, error: str) -> bool:
        if self.extractor and self.extractor != extractor.casefold():
            return False
        if self.regex:
            return re.search(self.pattern, error, re.IGNORECASE) is not None
        return self.pattern.casefold() in error.casefold()


class RetryRule(RetryPattern):
    id: RuleId | None = None
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    description: str = ""
    delays: list[NonNegativeInt] = Field(default_factory=list)
    attempts: Annotated[NonNegativeInt, Field(le=SQLITE_MAX)] | None = None
    fresh: bool | None = None
    priority: int = Field(default=0, ge=-SQLITE_MAX - 1, le=SQLITE_MAX)
    enabled: bool = True


class Sample(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    extractor: str = ""
    error: str = Field(min_length=1)


class PatternTest(Sample):
    match: RetryPattern


class Preview(Sample):
    attempt: int = Field(default=1, ge=1)
    rule: RetryRule | None = None
