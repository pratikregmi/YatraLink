"""add provider service areas

Revision ID: 0009_provider_service_areas
Revises: 3ad6e642e0d0
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0009_provider_service_areas'
down_revision: str | None = '3ad6e642e0d0'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'provider_service_areas',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('provider_id', sa.Integer(), nullable=False),
        sa.Column('destination_slug', sa.String(length=80), nullable=False),
        sa.ForeignKeyConstraint(['provider_id'], ['providers.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('provider_id', 'destination_slug', name='uq_provider_service_area'),
    )
    op.create_index('ix_provider_service_areas_id', 'provider_service_areas', ['id'], unique=False)
    op.create_index('ix_provider_service_areas_provider_id', 'provider_service_areas', ['provider_id'], unique=False)
    op.create_index(
        'ix_provider_service_areas_destination_slug', 'provider_service_areas', ['destination_slug'], unique=False,
    )


def downgrade() -> None:
    op.drop_index('ix_provider_service_areas_destination_slug', table_name='provider_service_areas')
    op.drop_index('ix_provider_service_areas_provider_id', table_name='provider_service_areas')
    op.drop_index('ix_provider_service_areas_id', table_name='provider_service_areas')
    op.drop_table('provider_service_areas')
