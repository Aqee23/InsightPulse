"""SQLAlchemy implementation of the RefreshTokenRepository port."""

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.application.interfaces.refresh_token_repository import RefreshTokenRepository
from app.domain.entities.refresh_token import RefreshToken as RefreshTokenEntity
from app.infrastructure.models.refresh_token import RefreshToken as RefreshTokenModel


class SqlAlchemyRefreshTokenRepository(RefreshTokenRepository):
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, token: RefreshTokenEntity) -> RefreshTokenEntity:
        model = RefreshTokenModel(
            user_id=token.user_id,
            jti=token.jti,
            token_hash=token.token_hash,
            expires_at=token.expires_at,
            revoked=token.revoked,
        )
        self._db.add(model)
        self._db.commit()
        self._db.refresh(model)
        return self._to_entity(model)

    def get_by_hash(self, token_hash: str) -> RefreshTokenEntity | None:
        stmt = select(RefreshTokenModel).where(
            RefreshTokenModel.token_hash == token_hash
        )
        model = self._db.execute(stmt).scalar_one_or_none()
        return self._to_entity(model) if model is not None else None

    def revoke(self, token_id: int) -> None:
        self._db.execute(
            update(RefreshTokenModel)
            .where(RefreshTokenModel.id == token_id)
            .values(revoked=True)
        )
        self._db.commit()

    def revoke_all_for_user(self, user_id: int) -> None:
        self._db.execute(
            update(RefreshTokenModel)
            .where(RefreshTokenModel.user_id == user_id)
            .values(revoked=True)
        )
        self._db.commit()

    @staticmethod
    def _to_entity(model: RefreshTokenModel) -> RefreshTokenEntity:
        return RefreshTokenEntity(
            id=model.id,
            user_id=model.user_id,
            jti=model.jti,
            token_hash=model.token_hash,
            expires_at=model.expires_at,
            revoked=model.revoked,
            created_at=model.created_at,
        )
