"""SQLAlchemy implementation of the SocialAccountRepository port."""

from datetime import datetime

from sqlalchemy import nulls_first, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.interfaces.social_account_repository import (
    SocialAccountRepository,
    SocialAccountWithContext,
)
from app.domain.entities.platform import Platform
from app.domain.entities.social_account import SocialAccount as SocialAccountEntity
from app.domain.exceptions import (
    DuplicateSocialAccountError,
    SocialAccountNotFoundError,
)
from app.infrastructure.models.competitor import Competitor as CompetitorModel
from app.infrastructure.models.social_account import (
    SocialAccount as SocialAccountModel,
)


class SqlAlchemySocialAccountRepository(SocialAccountRepository):
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, account: SocialAccountEntity) -> SocialAccountEntity:
        model = SocialAccountModel(
            competitor_id=account.competitor_id,
            platform=account.platform.value,
            username=account.username,
            profile_url=account.profile_url,
            profile_image=account.profile_image,
            followers_count=account.followers_count,
            following_count=account.following_count,
            posts_count=account.posts_count,
            verified=account.verified,
            last_sync=account.last_sync,
            is_active=account.is_active,
        )
        self._db.add(model)
        try:
            self._db.commit()
        except IntegrityError as exc:
            # The (competitor_id, platform) unique constraint guards duplicates.
            self._db.rollback()
            raise DuplicateSocialAccountError(account.platform.value) from exc
        self._db.refresh(model)
        return self._to_entity(model)

    def get_by_id(self, account_id: int) -> SocialAccountEntity | None:
        model = self._db.get(SocialAccountModel, account_id)
        return self._to_entity(model) if model is not None else None

    def list_by_competitor(self, competitor_id: int) -> list[SocialAccountEntity]:
        stmt = (
            select(SocialAccountModel)
            .where(SocialAccountModel.competitor_id == competitor_id)
            .order_by(SocialAccountModel.created_at.desc())
        )
        return [self._to_entity(m) for m in self._db.execute(stmt).scalars().all()]

    def update(self, account: SocialAccountEntity) -> SocialAccountEntity:
        model = self._db.get(SocialAccountModel, account.id)
        if model is None:
            raise SocialAccountNotFoundError()
        # platform is immutable (part of the unique key); everything else persists.
        model.username = account.username
        model.profile_url = account.profile_url
        model.profile_image = account.profile_image
        model.followers_count = account.followers_count
        model.following_count = account.following_count
        model.posts_count = account.posts_count
        model.verified = account.verified
        model.last_sync = account.last_sync
        model.is_active = account.is_active
        try:
            self._db.commit()
        except IntegrityError as exc:
            self._db.rollback()
            raise DuplicateSocialAccountError(account.platform.value) from exc
        self._db.refresh(model)
        return self._to_entity(model)

    def delete(self, account_id: int) -> None:
        model = self._db.get(SocialAccountModel, account_id)
        if model is not None:
            self._db.delete(model)
            self._db.commit()

    def list_for_owner(self, owner_id: int) -> list[SocialAccountWithContext]:
        stmt = (
            select(SocialAccountModel, CompetitorModel.company_name)
            .join(
                CompetitorModel,
                SocialAccountModel.competitor_id == CompetitorModel.id,
            )
            .where(CompetitorModel.user_id == owner_id)
            .order_by(SocialAccountModel.created_at.desc())
        )
        return [
            SocialAccountWithContext(
                account=self._to_entity(model), competitor_name=name
            )
            for model, name in self._db.execute(stmt).all()
        ]

    def list_needing_sync(
        self, older_than: datetime, limit: int = 100
    ) -> list[SocialAccountEntity]:
        stmt = (
            select(SocialAccountModel)
            .where(
                SocialAccountModel.is_active.is_(True),
                or_(
                    SocialAccountModel.last_sync.is_(None),
                    SocialAccountModel.last_sync < older_than,
                ),
            )
            # Never-synced (NULL) first, then oldest sync first.
            .order_by(nulls_first(SocialAccountModel.last_sync.asc()))
            .limit(limit)
        )
        return [self._to_entity(m) for m in self._db.execute(stmt).scalars().all()]

    @staticmethod
    def _to_entity(model: SocialAccountModel) -> SocialAccountEntity:
        return SocialAccountEntity(
            id=model.id,
            competitor_id=model.competitor_id,
            platform=Platform(model.platform),
            username=model.username,
            profile_url=model.profile_url,
            profile_image=model.profile_image,
            followers_count=model.followers_count,
            following_count=model.following_count,
            posts_count=model.posts_count,
            verified=model.verified,
            last_sync=model.last_sync,
            is_active=model.is_active,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
