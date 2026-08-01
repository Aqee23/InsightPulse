"""SQLAlchemy implementation of the BenchmarkRepository.

All aggregation is done in the database (owner-scoped) — no AI, no new tables.
A LEFT JOIN to ai_analyses keeps every post in the engagement averages while
still letting sentiment/tone/etc. come from analyzed posts only.
"""

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.application.interfaces.benchmark_repository import (
    BenchmarkFilters,
    BenchmarkRepository,
    CompetitorBenchmark,
    TermCount,
    TrendPoint,
)

# Whitelist of JSONB array columns (never interpolate untrusted field names).
_JSONB_FIELDS = {"hashtags": "a.hashtags", "keywords": "a.keywords"}


class SqlAlchemyBenchmarkRepository(BenchmarkRepository):
    def __init__(self, db: Session) -> None:
        self._db = db

    def _where(self, owner_id: int, f: BenchmarkFilters) -> tuple[str, dict[str, Any]]:
        clauses = ["c.user_id = :uid"]
        params: dict[str, Any] = {"uid": owner_id}
        if f.competitor_ids:
            clauses.append("c.id = ANY(:cids)")
            params["cids"] = f.competitor_ids
        if f.platform is not None:
            clauses.append("sa.platform = :pf")
            params["pf"] = f.platform.value
        if f.date_from is not None:
            clauses.append("p.published_at >= :dfrom")
            params["dfrom"] = f.date_from
        if f.date_to is not None:
            clauses.append("p.published_at <= :dto")
            params["dto"] = f.date_to
        if f.content_type is not None:
            clauses.append("a.content_type = :ct")
            params["ct"] = f.content_type
        if f.sentiment is not None:
            clauses.append("a.sentiment = :sent")
            params["sent"] = f.sentiment.value
        return " AND ".join(clauses), params

    def competitor_aggregates(
        self, owner_id: int, filters: BenchmarkFilters
    ) -> list[CompetitorBenchmark]:
        where, params = self._where(owner_id, filters)
        sql = text(
            f"""
            SELECT c.id, c.company_name, c.industry,
                COUNT(p.id) AS total_posts,
                COUNT(a.id) AS analyzed_posts,
                COALESCE(AVG(p.likes), 0) AS avg_likes,
                COALESCE(AVG(p.comments), 0) AS avg_comments,
                COALESCE(AVG(p.views), 0) AS avg_views,
                COALESCE(AVG(p.shares), 0) AS avg_shares,
                COALESCE(AVG(p.likes + p.comments + p.shares), 0) AS avg_engagement,
                COUNT(*) FILTER (WHERE a.sentiment = 'positive') AS pos,
                COUNT(*) FILTER (WHERE a.sentiment = 'neutral') AS neu,
                COUNT(*) FILTER (WHERE a.sentiment = 'negative') AS neg,
                COUNT(*) FILTER (WHERE a.sentiment = 'mixed') AS mix,
                MIN(p.published_at) AS first_at,
                MAX(p.published_at) AS last_at,
                mode() WITHIN GROUP (ORDER BY a.tone) AS tone,
                mode() WITHIN GROUP (ORDER BY a.content_type) AS ctype,
                mode() WITHIN GROUP (ORDER BY a.cta) AS cta,
                ARRAY_AGG(DISTINCT sa.platform) AS platforms
            FROM competitors c
            JOIN social_accounts sa ON sa.competitor_id = c.id
            JOIN posts p ON p.social_account_id = sa.id
            LEFT JOIN ai_analyses a ON a.post_id = p.id
            WHERE {where}
            GROUP BY c.id, c.company_name, c.industry
            """
        )
        return [self._to_benchmark(r) for r in self._db.execute(sql, params).all()]

    def count_competitors(self, owner_id: int) -> int:
        return self._db.execute(
            text("SELECT COUNT(*) FROM competitors WHERE user_id = :uid"),
            {"uid": owner_id},
        ).scalar_one()

    def platform_distribution(
        self, owner_id: int, filters: BenchmarkFilters
    ) -> list[TermCount]:
        where, params = self._where(owner_id, filters)
        sql = text(
            f"""
            SELECT sa.platform AS term, COUNT(p.id) AS count
            FROM competitors c
            JOIN social_accounts sa ON sa.competitor_id = c.id
            JOIN posts p ON p.social_account_id = sa.id
            LEFT JOIN ai_analyses a ON a.post_id = p.id
            WHERE {where}
            GROUP BY sa.platform
            ORDER BY count DESC
            """
        )
        return [
            TermCount(term=r.term, count=r.count)
            for r in self._db.execute(sql, params).all()
        ]

    def top_terms(
        self, owner_id: int, filters: BenchmarkFilters, field: str, limit: int = 10
    ) -> list[TermCount]:
        col = _JSONB_FIELDS.get(field)
        if col is None:
            raise ValueError(f"Unsupported term field: {field}")
        where, params = self._where(owner_id, filters)
        params["lim"] = limit
        sql = text(
            f"""
            SELECT term, COUNT(*) AS count
            FROM competitors c
            JOIN social_accounts sa ON sa.competitor_id = c.id
            JOIN posts p ON p.social_account_id = sa.id
            JOIN ai_analyses a ON a.post_id = p.id,
            LATERAL jsonb_array_elements_text({col}) AS term
            WHERE {where}
            GROUP BY term
            ORDER BY count DESC, term
            LIMIT :lim
            """
        )
        return [
            TermCount(term=r.term, count=r.count)
            for r in self._db.execute(sql, params).all()
        ]

    def top_terms_by_competitor(
        self, owner_id: int, filters: BenchmarkFilters, field: str, limit: int = 5
    ) -> dict[int, list[TermCount]]:
        col = _JSONB_FIELDS.get(field)
        if col is None:
            raise ValueError(f"Unsupported term field: {field}")
        where, params = self._where(owner_id, filters)
        params["lim"] = limit
        sql = text(
            f"""
            WITH terms AS (
                SELECT c.id AS cid, term, COUNT(*) AS cnt
                FROM competitors c
                JOIN social_accounts sa ON sa.competitor_id = c.id
                JOIN posts p ON p.social_account_id = sa.id
                JOIN ai_analyses a ON a.post_id = p.id,
                LATERAL jsonb_array_elements_text({col}) AS term
                WHERE {where}
                GROUP BY c.id, term
            ),
            ranked AS (
                SELECT cid, term, cnt,
                    ROW_NUMBER() OVER (
                        PARTITION BY cid ORDER BY cnt DESC, term
                    ) AS rn
                FROM terms
            )
            SELECT cid, term, cnt FROM ranked WHERE rn <= :lim ORDER BY cid, rn
            """
        )
        out: dict[int, list[TermCount]] = {}
        for r in self._db.execute(sql, params).all():
            out.setdefault(r.cid, []).append(TermCount(term=r.term, count=r.cnt))
        return out

    def trends(
        self, owner_id: int, filters: BenchmarkFilters
    ) -> list[TrendPoint]:
        where, params = self._where(owner_id, filters)
        sql = text(
            f"""
            SELECT to_char(date_trunc('week', p.published_at), 'YYYY-MM-DD') AS period,
                COUNT(p.id) AS posts,
                COALESCE(AVG(p.likes + p.comments + p.shares), 0) AS avg_engagement,
                COUNT(*) FILTER (WHERE a.sentiment = 'positive') AS positive,
                COUNT(*) FILTER (WHERE a.sentiment = 'neutral') AS neutral,
                COUNT(*) FILTER (WHERE a.sentiment = 'negative') AS negative
            FROM competitors c
            JOIN social_accounts sa ON sa.competitor_id = c.id
            JOIN posts p ON p.social_account_id = sa.id
            LEFT JOIN ai_analyses a ON a.post_id = p.id
            WHERE {where} AND p.published_at IS NOT NULL
            GROUP BY period
            ORDER BY period
            """
        )
        return [
            TrendPoint(
                period=r.period,
                posts=r.posts,
                avg_engagement=round(float(r.avg_engagement), 1),
                positive=r.positive,
                neutral=r.neutral,
                negative=r.negative,
            )
            for r in self._db.execute(sql, params).all()
        ]

    @staticmethod
    def _to_benchmark(r: Any) -> CompetitorBenchmark:
        analyzed = r.analyzed_posts or 0

        def pct(n: int) -> float:
            return round(100.0 * (n or 0) / analyzed, 1) if analyzed else 0.0

        if r.first_at and r.last_at and r.total_posts:
            days = max(1, (r.last_at - r.first_at).days)
            frequency = round(r.total_posts / days * 7, 1)
        else:
            frequency = 0.0

        return CompetitorBenchmark(
            competitor_id=r.id,
            competitor_name=r.company_name,
            industry=r.industry,
            total_posts=r.total_posts,
            analyzed_posts=analyzed,
            avg_likes=round(float(r.avg_likes), 1),
            avg_comments=round(float(r.avg_comments), 1),
            avg_views=round(float(r.avg_views), 1),
            avg_shares=round(float(r.avg_shares), 1),
            avg_engagement=round(float(r.avg_engagement), 1),
            positive_pct=pct(r.pos),
            neutral_pct=pct(r.neu),
            negative_pct=pct(r.neg),
            mixed_pct=pct(r.mix),
            posting_frequency_per_week=frequency,
            platforms=sorted(r.platforms or []),
            most_common_tone=r.tone,
            most_common_content_type=r.ctype,
            most_common_cta=r.cta,
        )
