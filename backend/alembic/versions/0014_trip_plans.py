"""add trip plans

Revision ID: 0014_trip_plans
Revises: 0013_admin_moderation
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0014_trip_plans'
down_revision: str | None = '0013_admin_moderation'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'trip_plans',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=120), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=True),
        sa.Column('day_count', sa.Integer(), nullable=False),
        sa.Column('notes', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    )
    op.create_index(op.f('ix_trip_plans_id'), 'trip_plans', ['id'])
    op.create_index(op.f('ix_trip_plans_user_id'), 'trip_plans', ['user_id'])

    op.create_table(
        'trip_plan_items',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('day', sa.Integer(), nullable=True),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('ref', sa.String(length=80), nullable=False),
        sa.Column('note', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['plan_id'], ['trip_plans.id'], ondelete='CASCADE'),
    )
    op.create_index(op.f('ix_trip_plan_items_id'), 'trip_plan_items', ['id'])
    op.create_index(op.f('ix_trip_plan_items_plan_id'), 'trip_plan_items', ['plan_id'])


def downgrade() -> None:
    op.drop_index(op.f('ix_trip_plan_items_plan_id'), table_name='trip_plan_items')
    op.drop_index(op.f('ix_trip_plan_items_id'), table_name='trip_plan_items')
    op.drop_table('trip_plan_items')
    op.drop_index(op.f('ix_trip_plans_user_id'), table_name='trip_plans')
    op.drop_index(op.f('ix_trip_plans_id'), table_name='trip_plans')
    op.drop_table('trip_plans')
