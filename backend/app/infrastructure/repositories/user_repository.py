"""SQLAlchemy implementation of the UserRepository port."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.interfaces.user_repository import UserRepository
from app.domain.entities.role import Role
from app.domain.entities.user import User as UserEntity
from app.domain.exceptions import EmailAlreadyExistsError
from app.infrastructure.models.user import User as UserModel


class SqlAlchemyUserRepository(UserRepository):
    """Persists users with SQLAlchemy, translating ORM <-> domain entity."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_email(self, email: str) -> UserEntity | None:
        stmt = select(UserModel).where(UserModel.email == email)
        model = self._db.execute(stmt).scalar_one_or_none()
        return self._to_entity(model) if model is not None else None

    def get_by_id(self, user_id: int) -> UserEntity | None:
        # Session.get() is the efficient primary-key lookup in SQLAlchemy 2.0.
        model = self._db.get(UserModel, user_id)
        return self._to_entity(model) if model is not None else None

    def add(self, user: UserEntity) -> UserEntity:
        model = UserModel(
            full_name=user.full_name,
            email=user.email,
            password_hash=user.password_hash,
            role=user.role.value,
            is_active=user.is_active,
        )
        self._db.add(model)
        try:
            self._db.commit()
        except IntegrityError as exc:
            # The unique index on email is the real guard against duplicates
            # (covers the race where two requests pass the pre-check together).
            self._db.rollback()
            raise EmailAlreadyExistsError(user.email) from exc
        self._db.refresh(model)
        return self._to_entity(model)

    @staticmethod
    def _to_entity(model: UserModel) -> UserEntity:
        """Map an ORM row to a pure domain entity."""
        return UserEntity(
            id=model.id,
            full_name=model.full_name,
            email=model.email,
            password_hash=model.password_hash,
            role=Role(model.role),
            is_active=model.is_active,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
