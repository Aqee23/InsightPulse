"""SQLAlchemy implementation of the CompetitorRepository port."""

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.interfaces.competitor_repository import CompetitorRepository
from app.domain.entities.competitor import Competitor as CompetitorEntity
from app.domain.exceptions import CompetitorNotFoundError, DuplicateCompetitorError
from app.infrastructure.models.competitor import Competitor as CompetitorModel


class SqlAlchemyCompetitorRepository(CompetitorRepository):
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, competitor: CompetitorEntity) -> CompetitorEntity:
        model = CompetitorModel(
            user_id=competitor.user_id,
            company_name=competitor.company_name,
            website=competitor.website,
            industry=competitor.industry,
            description=competitor.description,
            logo_url=competitor.logo_url,
            country=competitor.country,
            notes=competitor.notes,
            is_active=competitor.is_active,
        )
        self._db.add(model)
        try:
            self._db.commit()
        except IntegrityError as exc:
            # The (user_id, website) unique constraint is the race-proof guard.
            self._db.rollback()
            raise DuplicateCompetitorError(competitor.website) from exc
        self._db.refresh(model)
        return self._to_entity(model)

    def get_by_id(self, competitor_id: int) -> CompetitorEntity | None:
        model = self._db.get(CompetitorModel, competitor_id)
        return self._to_entity(model) if model is not None else None

    def get_by_user_and_website(
        self, user_id: int, website: str
    ) -> CompetitorEntity | None:
        stmt = select(CompetitorModel).where(
            CompetitorModel.user_id == user_id,
            CompetitorModel.website == website,
        )
        model = self._db.execute(stmt).scalar_one_or_none()
        return self._to_entity(model) if model is not None else None

    def list_by_user(self, user_id: int) -> list[CompetitorEntity]:
        stmt = (
            select(CompetitorModel)
            .where(CompetitorModel.user_id == user_id)
            .order_by(CompetitorModel.created_at.desc())
        )
        return [self._to_entity(m) for m in self._db.execute(stmt).scalars().all()]

    def list_all(self) -> list[CompetitorEntity]:
        stmt = select(CompetitorModel).order_by(CompetitorModel.created_at.desc())
        return [self._to_entity(m) for m in self._db.execute(stmt).scalars().all()]

    def update(self, competitor: CompetitorEntity) -> CompetitorEntity:
        model = self._db.get(CompetitorModel, competitor.id)
        if model is None:
            raise CompetitorNotFoundError()
        # Mutating the ORM object triggers updated_at (onupdate=func.now()).
        model.company_name = competitor.company_name
        model.website = competitor.website
        model.industry = competitor.industry
        model.description = competitor.description
        model.logo_url = competitor.logo_url
        model.country = competitor.country
        model.notes = competitor.notes
        model.is_active = competitor.is_active
        try:
            self._db.commit()
        except IntegrityError as exc:
            self._db.rollback()
            raise DuplicateCompetitorError(competitor.website) from exc
        self._db.refresh(model)
        return self._to_entity(model)

    def delete(self, competitor_id: int) -> None:
        model = self._db.get(CompetitorModel, competitor_id)
        if model is not None:
            self._db.delete(model)
            self._db.commit()

    def list_paginated(
        self,
        *,
        owner_id: int | None,
        page: int,
        page_size: int,
        search: str | None = None,
        industry: str | None = None,
        is_active: bool | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> tuple[list[CompetitorEntity], int]:
        conditions = []
        if owner_id is not None:
            conditions.append(CompetitorModel.user_id == owner_id)
        if is_active is not None:
            conditions.append(CompetitorModel.is_active == is_active)
        if industry:
            # ilike with no wildcards = case-insensitive exact match (filter).
            conditions.append(CompetitorModel.industry.ilike(industry))
        if search:
            like = f"%{search}%"
            conditions.append(
                or_(
                    CompetitorModel.company_name.ilike(like),
                    CompetitorModel.industry.ilike(like),
                )
            )

        count_stmt = select(func.count()).select_from(CompetitorModel)
        list_stmt = select(CompetitorModel)
        if conditions:
            count_stmt = count_stmt.where(*conditions)
            list_stmt = list_stmt.where(*conditions)

        total = self._db.execute(count_stmt).scalar_one()

        sort_column = {
            "company_name": CompetitorModel.company_name,
            "created_at": CompetitorModel.created_at,
        }.get(sort_by, CompetitorModel.created_at)
        direction = asc if sort_order == "asc" else desc
        # Secondary sort on id keeps the order stable across pages.
        list_stmt = list_stmt.order_by(
            direction(sort_column), direction(CompetitorModel.id)
        )
        list_stmt = list_stmt.offset((page - 1) * page_size).limit(page_size)

        items = [
            self._to_entity(m) for m in self._db.execute(list_stmt).scalars().all()
        ]
        return items, total

    def distinct_industries(self, owner_id: int | None) -> list[str]:
        stmt = select(CompetitorModel.industry).where(
            CompetitorModel.industry.is_not(None)
        )
        if owner_id is not None:
            stmt = stmt.where(CompetitorModel.user_id == owner_id)
        stmt = stmt.distinct().order_by(CompetitorModel.industry)
        return list(self._db.execute(stmt).scalars().all())

    @staticmethod
    def _to_entity(model: CompetitorModel) -> CompetitorEntity:
        return CompetitorEntity(
            id=model.id,
            user_id=model.user_id,
            company_name=model.company_name,
            website=model.website,
            industry=model.industry,
            description=model.description,
            logo_url=model.logo_url,
            country=model.country,
            notes=model.notes,
            is_active=model.is_active,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
