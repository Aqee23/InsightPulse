"""SQLAlchemy implementation of the RecommendationRepository port."""

from sqlalchemy import case, func, or_, select, text
from sqlalchemy.orm import Session

from app.application.interfaces.recommendation_repository import (
    RecommendationFilters,
    RecommendationRepository,
    RecommendationStats,
    RecommendationWithCompetitor,
)
from app.domain.entities.priority import Priority
from app.domain.entities.recommendation import Recommendation as RecEntity
from app.domain.entities.recommendation_category import RecommendationCategory
from app.domain.entities.recommendation_status import RecommendationStatus
from app.infrastructure.models.competitor import Competitor as CompetitorModel
from app.infrastructure.models.recommendation import (
    Recommendation as RecModel,
)

# High-priority first when ordering.
_PRIORITY_ORDER = case(
    (RecModel.priority == "high", 0),
    (RecModel.priority == "medium", 1),
    else_=2,
)

# Columns a client may sort by (whitelist). ``priority`` is handled specially
# via _PRIORITY_ORDER so high > medium > low rather than alphabetical.
_SORTABLE = {
    "confidence_score": RecModel.confidence_score,
    "created_at": RecModel.created_at,
    "updated_at": RecModel.updated_at,
    "category": RecModel.category,
    "status": RecModel.status,
    "title": RecModel.title,
}


def _order_clause(sort_by: str | None, order: str):
    """Build a deterministic ORDER BY.

    Without ``sort_by`` we keep the historical default (high priority first,
    then most recently updated). Any explicit sort appends the primary key as a
    stable tiebreaker so offset pagination never repeats or skips a row.
    """
    ascending = order == "asc"
    if sort_by == "priority":
        # high=0 in the case expr, so 'desc' (highest first) == ascending value.
        primary = _PRIORITY_ORDER.asc() if not ascending else _PRIORITY_ORDER.desc()
    elif sort_by in _SORTABLE:
        col = _SORTABLE[sort_by]
        primary = col.asc() if ascending else col.desc()
    else:
        return (_PRIORITY_ORDER, RecModel.updated_at.desc(), RecModel.id.desc())
    return (primary, RecModel.id.asc())


class SqlAlchemyRecommendationRepository(RecommendationRepository):
    def __init__(self, db: Session) -> None:
        self._db = db

    def upsert(self, rec: RecEntity) -> RecEntity:
        model = self._db.execute(
            select(RecModel).where(
                RecModel.competitor_id == rec.competitor_id,
                RecModel.category == rec.category.value,
            )
        ).scalar_one_or_none()
        if model is None:
            model = RecModel(
                competitor_id=rec.competitor_id,
                category=rec.category.value,
                status=RecommendationStatus.NEW.value,
            )
            self._db.add(model)
        # Content is refreshed; status is intentionally preserved.
        model.priority = rec.priority.value
        model.title = rec.title
        model.description = rec.description
        model.reason = rec.reason
        model.confidence_score = rec.confidence_score
        model.provider = rec.provider
        self._db.commit()
        self._db.refresh(model)
        return self._to_entity(model)

    def get_by_id(self, rec_id: int) -> RecEntity | None:
        model = self._db.get(RecModel, rec_id)
        return self._to_entity(model) if model is not None else None

    def list_for_owner(
        self,
        owner_id: int,
        *,
        filters: RecommendationFilters,
        page: int,
        page_size: int,
        sort_by: str | None = None,
        order: str = "desc",
    ) -> tuple[list[RecommendationWithCompetitor], int]:
        conds = self._conditions(owner_id, filters)

        base = select(RecModel, CompetitorModel.company_name).join(
            CompetitorModel, RecModel.competitor_id == CompetitorModel.id
        ).where(*conds)

        total = self._db.execute(
            select(func.count())
            .select_from(RecModel)
            .join(CompetitorModel, RecModel.competitor_id == CompetitorModel.id)
            .where(*conds)
        ).scalar_one()

        stmt = (
            base.order_by(*_order_clause(sort_by, order))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = [
            RecommendationWithCompetitor(
                recommendation=self._to_entity(row[0]), competitor_name=row[1]
            )
            for row in self._db.execute(stmt).all()
        ]
        return items, total

    def update_status(
        self, rec_id: int, status: RecommendationStatus
    ) -> RecEntity | None:
        model = self._db.get(RecModel, rec_id)
        if model is None:
            return None
        model.status = status.value
        self._db.commit()
        self._db.refresh(model)
        return self._to_entity(model)

    def delete(self, rec_id: int) -> None:
        model = self._db.get(RecModel, rec_id)
        if model is not None:
            self._db.delete(model)
            self._db.commit()

    @staticmethod
    def _conditions(owner_id: int, filters: RecommendationFilters) -> list:
        """WHERE clauses shared by list_for_owner and stats_for_owner."""
        conds = [CompetitorModel.user_id == owner_id]
        if filters.competitor_id is not None:
            conds.append(RecModel.competitor_id == filters.competitor_id)
        if filters.category is not None:
            conds.append(RecModel.category == filters.category.value)
        if filters.priority is not None:
            conds.append(RecModel.priority == filters.priority.value)
        if filters.status is not None:
            conds.append(RecModel.status == filters.status.value)
        if filters.search:
            term = f"%{filters.search}%"
            conds.append(
                or_(
                    RecModel.title.ilike(term),
                    RecModel.description.ilike(term),
                    RecModel.reason.ilike(term),
                )
            )
        return conds

    def stats_for_owner(
        self, owner_id: int, filters: RecommendationFilters
    ) -> RecommendationStats:
        conds = self._conditions(owner_id, filters)

        def count_where(expr) -> object:
            return func.coalesce(func.sum(case((expr, 1), else_=0)), 0)

        row = self._db.execute(
            select(
                func.count().label("total"),
                func.coalesce(func.avg(RecModel.confidence_score), 0.0).label(
                    "avg_conf"
                ),
                count_where(RecModel.priority == "high").label("high"),
                count_where(RecModel.priority == "medium").label("medium"),
                count_where(RecModel.priority == "low").label("low"),
                count_where(RecModel.status == "new").label("new"),
                count_where(RecModel.status == "in_progress").label(
                    "in_progress"
                ),
                count_where(RecModel.status == "implemented").label(
                    "implemented"
                ),
                count_where(RecModel.status == "ignored").label("ignored"),
            )
            .select_from(RecModel)
            .join(CompetitorModel, RecModel.competitor_id == CompetitorModel.id)
            .where(*conds)
        ).one()

        return RecommendationStats(
            total=row.total,
            high=row.high,
            medium=row.medium,
            low=row.low,
            new=row.new,
            in_progress=row.in_progress,
            implemented=row.implemented,
            ignored=row.ignored,
            avg_confidence=round(float(row.avg_conf), 2),
        )

    def best_posting_time(
        self, competitor_id: int
    ) -> tuple[int | None, str | None]:
        hour = self._db.execute(
            text(
                """
                SELECT EXTRACT(HOUR FROM p.published_at)::int AS h
                FROM posts p JOIN social_accounts sa ON p.social_account_id = sa.id
                WHERE sa.competitor_id = :cid AND p.published_at IS NOT NULL
                GROUP BY h
                ORDER BY AVG(p.likes + p.comments + p.shares) DESC
                LIMIT 1
                """
            ),
            {"cid": competitor_id},
        ).scalar_one_or_none()
        day = self._db.execute(
            text(
                """
                SELECT trim(to_char(p.published_at, 'FMDay')) AS d
                FROM posts p JOIN social_accounts sa ON p.social_account_id = sa.id
                WHERE sa.competitor_id = :cid AND p.published_at IS NOT NULL
                GROUP BY d
                ORDER BY AVG(p.likes + p.comments + p.shares) DESC
                LIMIT 1
                """
            ),
            {"cid": competitor_id},
        ).scalar_one_or_none()
        return hour, day

    @staticmethod
    def _to_entity(model: RecModel) -> RecEntity:
        return RecEntity(
            id=model.id,
            competitor_id=model.competitor_id,
            category=RecommendationCategory(model.category),
            priority=Priority(model.priority),
            title=model.title,
            description=model.description,
            reason=model.reason,
            confidence_score=model.confidence_score,
            status=RecommendationStatus(model.status),
            provider=model.provider,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
