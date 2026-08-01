"""create strategies table

Revision ID: aa89ffeea5e3
Revises: ec7582f54149
Create Date: 2026-07-30 11:59:37.274588

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'aa89ffeea5e3'
down_revision: Union[str, Sequence[str], None] = 'ec7582f54149'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "strategies",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("competitor_id", sa.Integer(), nullable=False),
        sa.Column("recommendation_id", sa.Integer(), nullable=True),
        sa.Column("hook_id", sa.Integer(), nullable=True),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("strategy_type", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column(
            "provider",
            sa.String(length=20),
            server_default="mock",
            nullable=False,
        ),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["competitor_id"], ["competitors.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["recommendation_id"], ["recommendations.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["hook_id"], ["hooks.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "competitor_id", "category", name="uq_strategy_competitor_category"
        ),
    )
    op.create_index(
        op.f("ix_strategies_competitor_id"),
        "strategies",
        ["competitor_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_strategies_recommendation_id"),
        "strategies",
        ["recommendation_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_strategies_hook_id"), "strategies", ["hook_id"], unique=False
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f("ix_strategies_hook_id"), table_name="strategies")
    op.drop_index(
        op.f("ix_strategies_recommendation_id"), table_name="strategies"
    )
    op.drop_index(
        op.f("ix_strategies_competitor_id"), table_name="strategies"
    )
    op.drop_table("strategies")
