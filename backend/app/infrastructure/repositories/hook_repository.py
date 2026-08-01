"""SQLAlchemy implementation of the HookRepository port."""

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.application.interfaces.hook_repository import (
    HookFilters,
    HookRepository,
    HookStats,
    HookWithCompetitor,
)
from app.domain.entities.hook import Hook as HookEntity
from app.domain.entities.hook_status import HookStatus
from app.domain.entities.hook_type import HookType
from app.domain.entities.tone import Tone
from app.infrastructure.models.competitor import Competitor as CompetitorModel
from app.infrastructure.models.hook import Hook as HookModel

# A hook counts as "high confidence" at or above this score.
_HIGH_CONFIDENCE = 0.8

# Columns a client may sort by (whitelist).
_SORTABLE = {
    "confidence_score": HookModel.confidence_score,
    "created_at": HookModel.created_at,
    "updated_at": HookModel.updated_at,
    "hook_type": HookModel.hook_type,
    "tone": HookModel.tone,
    "status": HookModel.status,
    "title": HookModel.title,
}


def _order_clause(sort_by: str | None, order: str):
    """Deterministic ORDER BY. Default: highest confidence first, then recency.
    Any explicit sort appends the primary key as a stable tiebreaker."""
    ascending = order == "asc"
    col = _SORTABLE.get(sort_by) if sort_by else None
    if col is None:
        return (
            HookModel.confidence_score.desc(),
            HookModel.updated_at.desc(),
            HookModel.id.desc(),
        )
    primary = col.asc() if ascending else col.desc()
    return (primary, HookModel.id.asc())


class SqlAlchemyHookRepository(HookRepository):
    def __init__(self, db: Session) -> None:
        self._db = db

    def upsert(self, hook: HookEntity) -> HookEntity:
        model = self._db.execute(
            select(HookModel).where(
                HookModel.competitor_id == hook.competitor_id,
                HookModel.hook_type == hook.hook_type.value,
            )
        ).scalar_one_or_none()
        if model is None:
            model = HookModel(
                competitor_id=hook.competitor_id,
                hook_type=hook.hook_type.value,
                status=HookStatus.NEW.value,
            )
            self._db.add(model)
        # Content is refreshed; status is intentionally preserved.
        model.recommendation_id = hook.recommendation_id
        model.title = hook.title
        model.hook = hook.hook
        model.reason = hook.reason
        model.tone = hook.tone.value
        model.confidence_score = hook.confidence_score
        model.provider = hook.provider
        self._db.commit()
        self._db.refresh(model)
        return self._to_entity(model)

    def get_by_id(self, hook_id: int) -> HookEntity | None:
        model = self._db.get(HookModel, hook_id)
        return self._to_entity(model) if model is not None else None

    @staticmethod
    def _conditions(owner_id: int, filters: HookFilters) -> list:
        conds = [CompetitorModel.user_id == owner_id]
        if filters.competitor_id is not None:
            conds.append(HookModel.competitor_id == filters.competitor_id)
        if filters.hook_type is not None:
            conds.append(HookModel.hook_type == filters.hook_type.value)
        if filters.tone is not None:
            conds.append(HookModel.tone == filters.tone.value)
        if filters.status is not None:
            conds.append(HookModel.status == filters.status.value)
        if filters.search:
            term = f"%{filters.search}%"
            conds.append(
                or_(
                    HookModel.title.ilike(term),
                    HookModel.hook.ilike(term),
                    HookModel.reason.ilike(term),
                )
            )
        return conds

    def list_for_owner(
        self,
        owner_id: int,
        *,
        filters: HookFilters,
        page: int,
        page_size: int,
        sort_by: str | None = None,
        order: str = "desc",
    ) -> tuple[list[HookWithCompetitor], int]:
        conds = self._conditions(owner_id, filters)
        base = select(HookModel, CompetitorModel.company_name).join(
            CompetitorModel, HookModel.competitor_id == CompetitorModel.id
        ).where(*conds)

        total = self._db.execute(
            select(func.count())
            .select_from(HookModel)
            .join(CompetitorModel, HookModel.competitor_id == CompetitorModel.id)
            .where(*conds)
        ).scalar_one()

        stmt = (
            base.order_by(*_order_clause(sort_by, order))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = [
            HookWithCompetitor(
                hook=self._to_entity(row[0]), competitor_name=row[1]
            )
            for row in self._db.execute(stmt).all()
        ]
        return items, total

    def update_status(
        self, hook_id: int, status: HookStatus
    ) -> HookEntity | None:
        model = self._db.get(HookModel, hook_id)
        if model is None:
            return None
        model.status = status.value
        self._db.commit()
        self._db.refresh(model)
        return self._to_entity(model)

    def delete(self, hook_id: int) -> None:
        model = self._db.get(HookModel, hook_id)
        if model is not None:
            self._db.delete(model)
            self._db.commit()

    def stats_for_owner(self, owner_id: int, filters: HookFilters) -> HookStats:
        conds = self._conditions(owner_id, filters)

        def count_where(expr) -> object:
            return func.coalesce(func.sum(case((expr, 1), else_=0)), 0)

        row = self._db.execute(
            select(
                func.count().label("total"),
                func.coalesce(func.avg(HookModel.confidence_score), 0.0).label(
                    "avg_conf"
                ),
                count_where(
                    HookModel.confidence_score >= _HIGH_CONFIDENCE
                ).label("high_confidence"),
                count_where(HookModel.status == "copied").label("copied"),
                count_where(HookModel.status == "approved").label("approved"),
                count_where(HookModel.status == "rejected").label("rejected"),
                count_where(HookModel.status == "new").label("new"),
                count_where(
                    func.date(HookModel.created_at) == func.current_date()
                ).label("generated_today"),
            )
            .select_from(HookModel)
            .join(CompetitorModel, HookModel.competitor_id == CompetitorModel.id)
            .where(*conds)
        ).one()

        return HookStats(
            total=row.total,
            high_confidence=row.high_confidence,
            copied=row.copied,
            approved=row.approved,
            rejected=row.rejected,
            new=row.new,
            avg_confidence=round(float(row.avg_conf), 2),
            generated_today=row.generated_today,
        )

    @staticmethod
    def _to_entity(model: HookModel) -> HookEntity:
        return HookEntity(
            id=model.id,
            competitor_id=model.competitor_id,
            recommendation_id=model.recommendation_id,
            hook_type=HookType(model.hook_type),
            tone=Tone(model.tone),
            title=model.title,
            hook=model.hook,
            reason=model.reason,
            confidence_score=model.confidence_score,
            provider=model.provider,
            status=HookStatus(model.status),
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
