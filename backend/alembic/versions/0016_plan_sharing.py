"""add share links to trip plans

Revision ID: 0016_plan_sharing
Revises: 0015_messages
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0016_plan_sharing'
down_revision: str | None = '0015_messages'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('trip_plans', sa.Column('share_token', sa.String(length=64), nullable=True))
    op.create_index(op.f('ix_trip_plans_share_token'), 'trip_plans', ['share_token'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_trip_plans_share_token'), table_name='trip_plans')
    with op.batch_alter_table('trip_plans') as batch_op:
        batch_op.drop_column('share_token')
