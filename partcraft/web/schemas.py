"""Web request schemas."""

from __future__ import annotations

from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class CreateRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    messages: list[ChatMessage] = Field(min_length=1, max_length=50)
    parent_run_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{32}$")
    slice: bool = False
    reasoning_effort: str | None = Field(default=None, max_length=16)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    messages: list[ChatMessage] = Field(min_length=1, max_length=50)
    parent_run_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{32}$")
    reasoning_effort: str | None = Field(default=None, max_length=16)


def _validate_base_url(value: str) -> str:
    value = value.strip().rstrip("/")
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("enter an http(s) endpoint without credentials, query, or fragment")
    return value


class ModelEndpointRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    base_url: str = Field(min_length=1, max_length=2048)
    model: str = Field(default="", max_length=200)
    api_key: str | None = Field(default=None, max_length=4096)

    @field_validator("base_url")
    @classmethod
    def valid_base_url(cls, value: str) -> str:
        return _validate_base_url(value)

    @field_validator("api_key")
    @classmethod
    def clean_api_key(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class ModelSettingsRequest(ModelEndpointRequest):
    model: str = Field(min_length=1, max_length=200)

    @field_validator("model")
    @classmethod
    def clean_model(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("model id is required")
        return value
