"""Repository port (interface) for user persistence.

The application layer depends on this ABSTRACTION, not on SQLAlchemy. The
concrete implementation lives in the infrastructure layer. This inversion (a
SOLID 'D' — Dependency Inversion) is what keeps use cases testable with a fake
repository and independent of the database.
"""

from abc import ABC, abstractmethod

from app.domain.entities.user import User


class UserRepository(ABC):
    """Abstract persistence operations for users."""

    @abstractmethod
    def get_by_email(self, email: str) -> User | None:
        """Return the user with this email, or None if not found."""
        raise NotImplementedError

    @abstractmethod
    def get_by_id(self, user_id: int) -> User | None:
        """Return the user with this id, or None if not found."""
        raise NotImplementedError

    @abstractmethod
    def add(self, user: User) -> User:
        """Persist a new user and return it with id/timestamps populated."""
        raise NotImplementedError
