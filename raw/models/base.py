"""Shared model contract and typed identifiers."""
from __future__ import annotations
import re
from datetime import datetime, timezone
from typing import Any, ClassVar
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

def new_id(prefix: str) -> str:
    from uuid import uuid4
    return f"{prefix}_{uuid4().hex}"

class RelationRef(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    target_id: str = Field(min_length=1)
    type: str = Field(min_length=1)

class BaseEntity(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)
    KIND: ClassVar[str]
    ID_PREFIX: ClassVar[str]
    id: str = ""
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    version: int = Field(default=1, ge=1)
    status: str = Field(default="draft", min_length=1)
    provenance: Any = Field(default_factory=dict)
    relations: list[RelationRef] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def assign_typed_id(cls, value: Any) -> Any:
        if isinstance(value, dict) and not value.get("id"):
            value = dict(value)
            value["id"] = new_id(cls.ID_PREFIX)
        return value

    @field_validator("id")
    @classmethod
    def validate_typed_id(cls, value: str) -> str:
        if not re.fullmatch(rf"^{re.escape(cls.ID_PREFIX)}_[0-9a-f]{{32}}$", value):
            raise ValueError(f"id must match {cls.ID_PREFIX}_<32 lowercase hex characters>")
        return value

    @field_validator("created_at", "updated_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamps must be timezone-aware")
        return value
