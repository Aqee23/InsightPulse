"""Competitor domain entity (pure Python, no framework dependencies)."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Competitor:
    """A competitor tracked by a user (the owner)."""

    user_id: int
    company_name: str
    website: str
    industry: str | None = None
    description: str | None = None
    logo_url: str | None = None
    country: str | None = None
    notes: str | None = None
    is_active: bool = True
    id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
