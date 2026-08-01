"""Competitor request/response schemas."""

from datetime import datetime
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator


def _validate_http_url(value: str) -> str:
    """Ensure the value is a well-formed http(s) URL."""
    stripped = value.strip()
    parsed = urlparse(stripped)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Must be a valid http(s) URL, e.g. https://example.com")
    return stripped


def _require_non_empty(value: str, label: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{label} is required")
    return stripped


class CompetitorCreate(BaseModel):
    """Request body for creating a competitor."""

    company_name: str = Field(min_length=1, max_length=255, examples=["Acme Inc"])
    website: str = Field(max_length=512, examples=["https://acme.com"])
    industry: str = Field(min_length=1, max_length=120, examples=["SaaS"])
    description: str | None = Field(default=None, max_length=2000)
    logo_url: str | None = Field(
        default=None, max_length=512, examples=["https://acme.com/logo.png"]
    )
    country: str | None = Field(default=None, max_length=100, examples=["USA"])
    notes: str | None = Field(default=None, max_length=5000)

    @field_validator("company_name")
    @classmethod
    def _v_company_name(cls, v: str) -> str:
        return _require_non_empty(v, "Company name")

    @field_validator("industry")
    @classmethod
    def _v_industry(cls, v: str) -> str:
        return _require_non_empty(v, "Industry")

    @field_validator("website")
    @classmethod
    def _v_website(cls, v: str) -> str:
        return _validate_http_url(v)

    @field_validator("logo_url")
    @classmethod
    def _v_logo_url(cls, v: str | None) -> str | None:
        return _validate_http_url(v) if v is not None else v


class CompetitorUpdate(BaseModel):
    """Request body for updating a competitor (all fields optional)."""

    company_name: str | None = Field(default=None, min_length=1, max_length=255)
    website: str | None = Field(default=None, max_length=512)
    industry: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    logo_url: str | None = Field(default=None, max_length=512)
    country: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=5000)
    is_active: bool | None = None

    @field_validator("company_name")
    @classmethod
    def _v_company_name(cls, v: str | None) -> str | None:
        return _require_non_empty(v, "Company name") if v is not None else v

    @field_validator("industry")
    @classmethod
    def _v_industry(cls, v: str | None) -> str | None:
        return _require_non_empty(v, "Industry") if v is not None else v

    @field_validator("website")
    @classmethod
    def _v_website(cls, v: str | None) -> str | None:
        return _validate_http_url(v) if v is not None else v

    @field_validator("logo_url")
    @classmethod
    def _v_logo_url(cls, v: str | None) -> str | None:
        return _validate_http_url(v) if v is not None else v


class CompetitorStatusUpdate(BaseModel):
    """Request body for PATCH /competitors/{id}/status."""

    status: Literal["active", "inactive"] = Field(examples=["inactive"])


class CompetitorResponse(BaseModel):
    """Safe representation of a competitor returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    company_name: str
    website: str
    industry: str | None
    description: str | None
    logo_url: str | None
    country: str | None
    notes: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @computed_field  # type: ignore[prop-decorator]
    @property
    def status(self) -> Literal["active", "inactive"]:
        """Human-friendly status derived from is_active."""
        return "active" if self.is_active else "inactive"


class CompetitorPage(BaseModel):
    """A single page of competitors."""

    items: list[CompetitorResponse]
    total: int
    page: int
    page_size: int
    pages: int
