"""Social-account request/response schemas."""

import re
from datetime import datetime
from urllib.parse import urlparse

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.application.interfaces.social_account_repository import (
    SocialAccountWithContext,
)
from app.domain.entities.platform import (
    Platform,
    allowed_domains,
    platform_host_ok,
)

# Handles: letters, digits, dot, underscore, hyphen (after an optional @).
_USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")


def _validate_http_url(value: str) -> str:
    stripped = value.strip()
    parsed = urlparse(stripped)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(
            "Must be a valid http(s) URL, e.g. https://instagram.com/nike"
        )
    return stripped


def _validate_username(value: str) -> str:
    stripped = value.strip().lstrip("@")
    if not stripped:
        raise ValueError("Username is required")
    if not _USERNAME_RE.match(stripped):
        raise ValueError(
            "Username may contain only letters, numbers, dots, underscores, "
            "and hyphens (no spaces)"
        )
    return stripped


class SocialAccountCreate(BaseModel):
    """Request body for connecting a social account to a competitor."""

    competitor_id: int
    platform: Platform = Field(examples=["instagram"])
    username: str = Field(min_length=1, max_length=255, examples=["nike"])
    profile_url: str = Field(
        max_length=512, examples=["https://instagram.com/nike"]
    )
    profile_image: str | None = Field(default=None, max_length=512)

    @field_validator("username")
    @classmethod
    def _v_username(cls, v: str) -> str:
        return _validate_username(v)

    @field_validator("profile_url")
    @classmethod
    def _v_profile_url(cls, v: str) -> str:
        return _validate_http_url(v)

    @field_validator("profile_image")
    @classmethod
    def _v_profile_image(cls, v: str | None) -> str | None:
        return _validate_http_url(v) if v is not None else v

    @model_validator(mode="after")
    def _check_platform_url(self) -> "SocialAccountCreate":
        if not platform_host_ok(self.platform, self.profile_url):
            raise ValueError(
                f"{self.platform.value} profile URL must be on: "
                f"{allowed_domains(self.platform)}"
            )
        return self


class SocialAccountUpdate(BaseModel):
    """Request body for updating a social account (all fields optional).

    Metrics (followers/verified/last_sync) are managed by sync, not editable here.
    Platform is immutable (part of the uniqueness key).
    """

    username: str | None = Field(default=None, min_length=1, max_length=255)
    profile_url: str | None = Field(default=None, max_length=512)
    profile_image: str | None = Field(default=None, max_length=512)
    is_active: bool | None = None

    @field_validator("username")
    @classmethod
    def _v_username(cls, v: str | None) -> str | None:
        return _validate_username(v) if v is not None else v

    @field_validator("profile_url")
    @classmethod
    def _v_profile_url(cls, v: str | None) -> str | None:
        return _validate_http_url(v) if v is not None else v

    @field_validator("profile_image")
    @classmethod
    def _v_profile_image(cls, v: str | None) -> str | None:
        return _validate_http_url(v) if v is not None else v


class SocialAccountResponse(BaseModel):
    """Full social-account representation.

    ``competitor_name`` is populated for listing endpoints; it stays ``None`` for
    single-account responses (where the competitor is already in context).
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    competitor_id: int
    competitor_name: str | None = None
    platform: Platform
    username: str
    profile_url: str
    profile_image: str | None
    followers_count: int
    following_count: int
    posts_count: int
    verified: bool
    last_sync: datetime | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_context(
        cls, ctx: "SocialAccountWithContext"
    ) -> "SocialAccountResponse":
        resp = cls.model_validate(ctx.account)
        resp.competitor_name = ctx.competitor_name
        return resp


class SyncSummary(BaseModel):
    """Outcome of a sync run."""

    fetched: int
    new_posts: int
    duplicates: int


class SyncResultResponse(BaseModel):
    """Response for POST /social-accounts/{id}/sync."""

    account: SocialAccountResponse
    summary: SyncSummary
