"""SQLAlchemy implementation of the StrategyRepository port."""

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.application.interfaces.strategy_repository import (
    StrategyFilters,
    StrategyRepository,
    StrategyStats,
    StrategyWithCompetitor,
)
from app.domain.entities.strategy import Strategy as StrategyEntity
from app.domain.entities.strategy_category import StrategyCategory
from app.domain.entities.strategy_status import StrategyStatus
from app.domain.entities.strategy_type import StrategyType
from app.infrastructure.models.competitor import Competitor as CompetitorModel
from app.infrastructure.models.strategy import Strategy as StrategyModel

# Columns a client may sort by (whitelist).
_SORTABLE = {
    "confidence_score": StrategyModel.confidence_score,
    "created_at": StrategyModel.created_at,
    "updated_at": StrategyModel.updated_at,
    "strategy_type": StrategyModel.strategy_type,
    "category": StrategyModel.category,
    "status": StrategyModel.status,
    "title": StrategyModel.title,
}


def _order_clause(sort_by: str | None, order: str):
    """Deterministic ORDER BY. Default: highest confidence first, then recency.
    Any explicit sort appends the primary key as a stable tiebreaker."""
    ascending = order == "asc"
    col = _SORTABLE.get(sort_by) if sort_by else None
    if col is None:
        return (
            StrategyModel.confidence_score.desc(),
            StrategyModel.updated_at.desc(),
            StrategyModel.id.desc(),
        )
    primary = col.asc() if ascending else col.desc()
    return (primary, StrategyModel.id.asc())


class SqlAlchemyStrategyRepository(StrategyRepository):
    def __init__(self, db: Session) -> None:
        self._db = db

    def upsert(self, strategy: StrategyEntity) -> StrategyEntity:
        model = self._db.execute(
            select(StrategyModel).where(
                StrategyModel.competitor_id == strategy.competitor_id,
                StrategyModel.category == strategy.category.value,
            )
        ).scalar_one_or_none()
        if model is None:
            model = StrategyModel(
                competitor_id=strategy.competitor_id,
                category=strategy.category.value,
                status=StrategyStatus.NEW.value,
            )
            self._db.add(model)
        # Content is refreshed; status is intentionally preserved.
        model.recommendation_id = strategy.recommendation_id
        model.hook_id = strategy.hook_id
        model.strategy_type = strategy.strategy_type.value
        model.title = strategy.title
        model.description = strategy.description
        model.reason = strategy.reason
        model.confidence_score = strategy.confidence_score
        model.provider = strategy.provider
        self._db.commit()
        self._db.refresh(model)
        return self._to_entity(model)

    def get_by_id(self, strategy_id: int) -> StrategyEntity | None:
        model = self._db.get(StrategyModel, strategy_id)
        return self._to_entity(model) if model is not None else None

    @staticmethod
    def _conditions(owner_id: int, filters: StrategyFilters) -> list:
        conds = [CompetitorModel.user_id == owner_id]
        if filters.competitor_id is not None:
            conds.append(StrategyModel.competitor_id == filters.competitor_id)
        if filters.strategy_type is not None:
            conds.append(
                StrategyModel.strategy_type == filters.strategy_type.value
            )
        if filters.category is not None:
            conds.append(StrategyModel.category == filters.category.value)
        if filters.status is not None:
            conds.append(StrategyModel.status == filters.status.value)
        if filters.search:
            term = f"%{filters.search}%"
            conds.append(
                or_(
                    StrategyModel.title.ilike(term),
                    StrategyModel.description.ilike(term),
                    StrategyModel.reason.ilike(term),
                )
            )
        return conds

    def list_for_owner(
        self,
        owner_id: int,
        *,
        filters: StrategyFilters,
        page: int,
        page_size: int,
        sort_by: str | None = None,
        order: str = "desc",
    ) -> tuple[list[StrategyWithCompetitor], int]:
        conds = self._conditions(owner_id, filters)
        base = select(StrategyModel, CompetitorModel.company_name).join(
            CompetitorModel, StrategyModel.competitor_id == CompetitorModel.id
        ).where(*conds)

        total = self._db.execute(
            select(func.count())
            .select_from(StrategyModel)
            .join(
                CompetitorModel,
                StrategyModel.competitor_id == CompetitorModel.id,
            )
            .where(*conds)
        ).scalar_one()

        stmt = (
            base.order_by(*_order_clause(sort_by, order))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = [
            StrategyWithCompetitor(
                strategy=self._to_entity(row[0]), competitor_name=row[1]
            )
            for row in self._db.execute(stmt).all()
        ]
        return items, total

    def update_status(
        self, strategy_id: int, status: StrategyStatus
    ) -> StrategyEntity | None:
        model = self._db.get(StrategyModel, strategy_id)
        if model is None:
            return None
        model.status = status.value
        self._db.commit()
        self._db.refresh(model)
        return self._to_entity(model)

    def delete(self, strategy_id: int) -> None:
        model = self._db.get(StrategyModel, strategy_id)
        if model is not None:
            self._db.delete(model)
            self._db.commit()

    def stats_for_owner(
        self, owner_id: int, filters: StrategyFilters
    ) -> StrategyStats:
        conds = self._conditions(owner_id, filters)

        def count_where(expr) -> object:
            return func.coalesce(func.sum(case((expr, 1), else_=0)), 0)

        row = self._db.execute(
            select(
                func.count().label("total"),
                func.coalesce(
                    func.avg(StrategyModel.confidence_score), 0.0
                ).label("avg_conf"),
                count_where(StrategyModel.strategy_type == "stop").label("stop"),
                count_where(StrategyModel.strategy_type == "start").label(
                    "start"
                ),
                count_where(StrategyModel.strategy_type == "continue").label(
                    "cont"
                ),
                count_where(StrategyModel.status == "new").label("new"),
                count_where(StrategyModel.status == "approved").label(
                    "approved"
                ),
                count_where(StrategyModel.status == "implemented").label(
                    "implemented"
                ),
                count_where(StrategyModel.status == "ignored").label("ignored"),
            )
            .select_from(StrategyModel)
            .join(
                CompetitorModel,
                StrategyModel.competitor_id == CompetitorModel.id,
            )
            .where(*conds)
        ).one()

        return StrategyStats(
            total=row.total,
            stop=row.stop,
            start=row.start,
            continue_=row.cont,
            new=row.new,
            approved=row.approved,
            implemented=row.implemented,
            ignored=row.ignored,
            avg_confidence=round(float(row.avg_conf), 2),
        )

    @staticmethod
    def _to_entity(model: StrategyModel) -> StrategyEntity:
        return StrategyEntity(
            id=model.id,
            competitor_id=model.competitor_id,
            recommendation_id=model.recommendation_id,
            hook_id=model.hook_id,
            category=StrategyCategory(model.category),
            strategy_type=StrategyType(model.strategy_type),
            title=model.title,
            description=model.description,
            reason=model.reason,
            confidence_score=model.confidence_score,
            provider=model.provider,
            status=StrategyStatus(model.status),
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
