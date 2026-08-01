"""add provider to recommendations

Revision ID: faddd14f481f
Revises: a50c370140f3
Create Date: 2026-07-29 11:11:22.330618

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'faddd14f481f'
down_revision: Union[str, Sequence[str], None] = 'a50c370140f3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add the ``provider`` column recording which engine produced each row.

    A server default of ``'mock'`` backfills any existing rows and lets the
    NOT NULL constraint hold without a data-migration step.
    """
    op.add_column(
        "recommendations",
        sa.Column(
            "provider",
            sa.String(length=20),
            nullable=False,
            server_default="mock",
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("recommendations", "provider")
