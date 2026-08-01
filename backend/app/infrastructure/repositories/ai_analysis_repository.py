"""SQLAlchemy implementation of the AIAnalysisRepository port."""

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.application.interfaces.ai_analysis_repository import (
    AIAnalysisRepository,
    AIAnalysisWithContext,
)
from app.domain.entities.ai_analysis import AIAnalysis as AIAnalysisEntity
from app.domain.entities.engagement_level import EngagementLevel
from app.domain.entities.platform import Platform
from app.domain.entities.sentiment import Sentiment
from app.infrastructure.models.ai_analysis import AIAnalysis as AIAnalysisModel
from app.infrastructure.models.competitor import Competitor as CompetitorModel
from app.infrastructure.models.post import Post as PostModel
from app.infrastructure.models.social_account import (
    SocialAccount as SocialAccountModel,
)


class SqlAlchemyAIAnalysisRepository(AIAnalysisRepository):
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_post_id(self, post_id: int) -> AIAnalysisEntity | None:
        model = self._db.execute(
            select(AIAnalysisModel).where(AIAnalysisModel.post_id == post_id)
        ).scalar_one_or_none()
        return self._to_entity(model) if model is not None else None

    def upsert(self, analysis: AIAnalysisEntity) -> AIAnalysisEntity:
        model = self._db.execute(
            select(AIAnalysisModel).where(
                AIAnalysisModel.post_id == analysis.post_id
            )
        ).scalar_one_or_none()
        if model is None:
            model = AIAnalysisModel(post_id=analysis.post_id)
            self._db.add(model)
        model.sentiment = analysis.sentiment.value
        model.tone = analysis.tone
        model.content_type = analysis.content_type
        model.language = analysis.language
        model.hashtags = list(analysis.hashtags)
        model.keywords = list(analysis.keywords)
        model.cta = analysis.cta
        model.engagement_prediction = analysis.engagement_prediction.value
        model.summary = analysis.summary
        model.confidence_score = analysis.confidence_score
        self._db.commit()
        self._db.refresh(model)
        return self._to_entity(model)

    def _scoped(self, stmt: Select, owner_id: int) -> Select:
        return (
            stmt.join(PostModel, AIAnalysisModel.post_id == PostModel.id)
            .join(
                SocialAccountModel,
                PostModel.social_account_id == SocialAccountModel.id,
            )
            .join(
                CompetitorModel,
                SocialAccountModel.competitor_id == CompetitorModel.id,
            )
            .where(CompetitorModel.user_id == owner_id)
        )

    def list_for_owner(
        self, owner_id: int, *, page: int, page_size: int
    ) -> tuple[list[AIAnalysisWithContext], int]:
        total = self._db.execute(
            self._scoped(select(func.count()).select_from(AIAnalysisModel), owner_id)
        ).scalar_one()
        stmt = (
            self._scoped(
                select(
                    AIAnalysisModel,
                    PostModel.caption,
                    PostModel.social_account_id,
                    SocialAccountModel.platform,
                    SocialAccountModel.username,
                    CompetitorModel.id,
                    CompetitorModel.company_name,
                ),
                owner_id,
            )
            .order_by(AIAnalysisModel.updated_at.desc(), AIAnalysisModel.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = [self._row_to_context(row) for row in self._db.execute(stmt).all()]
        return items, total

    def average_confidence_for_owner(self, owner_id: int) -> float:
        avg = self._db.execute(
            self._scoped(
                select(
                    func.coalesce(func.avg(AIAnalysisModel.confidence_score), 0.0)
                ).select_from(AIAnalysisModel),
                owner_id,
            )
        ).scalar_one()
        return round(float(avg), 2)

    def _row_to_context(self, row) -> AIAnalysisWithContext:
        model, caption, sa_id, platform, username, cid, cname = row
        return AIAnalysisWithContext(
            analysis=self._to_entity(model),
            post_caption=caption,
            platform=Platform(platform),
            username=username,
            competitor_id=cid,
            competitor_name=cname,
            social_account_id=sa_id,
        )

    @staticmethod
    def _to_entity(model: AIAnalysisModel) -> AIAnalysisEntity:
        return AIAnalysisEntity(
            id=model.id,
            post_id=model.post_id,
            sentiment=Sentiment(model.sentiment),
            tone=model.tone,
            content_type=model.content_type,
            language=model.language,
            hashtags=list(model.hashtags or []),
            keywords=list(model.keywords or []),
            cta=model.cta,
            engagement_prediction=EngagementLevel(model.engagement_prediction),
            summary=model.summary,
            confidence_score=model.confidence_score,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
