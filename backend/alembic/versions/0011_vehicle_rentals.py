"""add vehicles and vehicle reservations

Revision ID: 0011_vehicle_rentals
Revises: 0010_blogs
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0011_vehicle_rentals'
down_revision: str | None = '0010_blogs'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _enum(*values: str, name: str) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False, length=20)


def upgrade() -> None:
    op.create_table(
        'vehicles',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('provider_id', sa.Integer(), nullable=False),
        sa.Column('kind', _enum('motorbike', 'scooter', 'car', 'jeep', name='vehiclekind'), nullable=False),
        sa.Column('title', sa.String(length=120), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('seats', sa.Integer(), nullable=False),
        sa.Column('transmission', _enum('manual', 'automatic', name='transmission'), nullable=True),
        sa.Column('with_driver', sa.Boolean(), nullable=False),
        sa.Column('daily_rate', sa.Numeric(10, 2), nullable=False),
        sa.Column('destination_slug', sa.String(length=60), nullable=False),
        sa.Column('pickup_area', sa.String(length=160), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['provider_id'], ['providers.id'], ondelete='RESTRICT'),
    )
    op.create_index('ix_vehicles_id', 'vehicles', ['id'], unique=False)
    op.create_index('ix_vehicles_provider_id', 'vehicles', ['provider_id'], unique=False)
    op.create_index('ix_vehicles_kind', 'vehicles', ['kind'], unique=False)
    op.create_index('ix_vehicles_destination_slug', 'vehicles', ['destination_slug'], unique=False)

    op.create_table(
        'vehicle_reservations',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('vehicle_id', sa.Integer(), nullable=False),
        sa.Column('tourist_id', sa.Integer(), nullable=False),
        sa.Column(
            'status',
            _enum('requested', 'accepted', 'declined', 'cancelled', 'completed', name='rentalstatus'),
            nullable=False,
        ),
        sa.Column('first_day', sa.Date(), nullable=False),
        sa.Column('last_day', sa.Date(), nullable=False),
        sa.Column('price_snapshot', sa.Numeric(10, 2), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['vehicle_id'], ['vehicles.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['tourist_id'], ['users.id'], ondelete='RESTRICT'),
    )
    op.create_index('ix_vehicle_reservations_id', 'vehicle_reservations', ['id'], unique=False)
    op.create_index('ix_vehicle_reservations_vehicle_id', 'vehicle_reservations', ['vehicle_id'], unique=False)
    op.create_index('ix_vehicle_reservations_tourist_id', 'vehicle_reservations', ['tourist_id'], unique=False)
    op.create_index('ix_vehicle_reservations_status', 'vehicle_reservations', ['status'], unique=False)


def downgrade() -> None:
    op.drop_table('vehicle_reservations')
    op.drop_table('vehicles')
