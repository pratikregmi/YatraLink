"""add provider availability calendar

Revision ID: 0006_provider_availability
Revises: 0005_discovery_and_bookings
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0006_provider_availability'
down_revision: str | None = '0005_discovery_and_bookings'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'provider_availability',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('provider_id', sa.Integer(), nullable=False),
        sa.Column('day', sa.Date(), nullable=False),
        sa.Column('is_blocked', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('note', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['provider_id'], ['providers.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('provider_id', 'day', name='uq_provider_availability_day'),
    )
    op.create_index('ix_provider_availability_id', 'provider_availability', ['id'], unique=False)
    op.create_index('ix_provider_availability_provider_id', 'provider_availability', ['provider_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_provider_availability_provider_id', table_name='provider_availability')
    op.drop_index('ix_provider_availability_id', table_name='provider_availability')
    op.drop_table('provider_availability')
