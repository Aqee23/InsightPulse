"""User domain entity.

A pure-Python representation of a user, independent of FastAPI and SQLAlchemy.
This is the object the application/use-case layer reasons about. The repository
(infrastructure) translates between this entity and the ORM model.
"""

from dataclasses import dataclass
from datetime import datetime

from app.domain.entities.role import Role


@dataclass
class User:
    """A user of the system (domain model)."""

    full_name: str
    email: str
    password_hash: str
    role: Role = Role.USER
    is_active: bool = True
    id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @property
    def is_admin(self) -> bool:
        """True when the user has the ADMIN role."""
        return self.role == Role.ADMIN
