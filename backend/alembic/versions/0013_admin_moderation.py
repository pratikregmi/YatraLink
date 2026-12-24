"""let administrators hide vehicle listings

Revision ID: 0013_admin_moderation
Revises: 0012_story_engagement
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0013_admin_moderation'
down_revision: str | None = '0012_story_engagement'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table('vehicles') as batch:
        batch.add_column(sa.Column('hidden_by_admin', sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    with op.batch_alter_table('vehicles') as batch:
        batch.drop_column('hidden_by_admin')
