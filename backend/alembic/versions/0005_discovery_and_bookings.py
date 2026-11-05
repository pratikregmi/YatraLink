"""add provider discovery fields and bookings

Revision ID: 0005_discovery_and_bookings
Revises: 0004_reconcile_auth_security_schema
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0005_discovery_and_bookings'
down_revision: str | None = '0004_reconcile_auth_security_schema'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


booking_status = sa.Enum(
    'requested',
    'accepted',
    'declined',
    'cancelled',
    'completed',
    name='bookingstatus',
    native_enum=False,
    create_constraint=True,
)


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def _columns(table_name: str) -> set[str]:
    return {column['name'] for column in sa.inspect(op.get_bind()).get_columns(table_name)}


def upgrade() -> None:
    provider_columns = _columns('providers')
    if {'languages', 'region'} - provider_columns:
        with op.batch_alter_table('providers', recreate='always') as batch_op:
            if 'languages' not in provider_columns:
                batch_op.add_column(sa.Column('languages', sa.String(length=500), nullable=False, server_default=''))
            if 'region' not in provider_columns:
                batch_op.add_column(sa.Column('region', sa.String(length=120), nullable=True))
            if 'ix_providers_region' not in {index['name'] for index in sa.inspect(op.get_bind()).get_indexes('providers')}:
                batch_op.create_index('ix_providers_region', ['region'], unique=False)

    if 'bookings' not in _tables():
        op.create_table(
            'bookings',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('tourist_id', sa.Integer(), nullable=False),
            sa.Column('provider_id', sa.Integer(), nullable=False),
            sa.Column('status', booking_status, nullable=False, server_default='requested'),
            sa.Column('start_date', sa.DateTime(timezone=True), nullable=False),
            sa.Column('end_date', sa.DateTime(timezone=True), nullable=False),
            sa.Column('price_snapshot', sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column('notes', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.ForeignKeyConstraint(['tourist_id'], ['users.id'], ondelete='RESTRICT'),
            sa.ForeignKeyConstraint(['provider_id'], ['providers.id'], ondelete='RESTRICT'),
        )
    existing_indexes = {index['name'] for index in sa.inspect(op.get_bind()).get_indexes('bookings')}
    for index_name, columns in {
        'ix_bookings_id': ['id'],
        'ix_bookings_tourist_id': ['tourist_id'],
        'ix_bookings_provider_id': ['provider_id'],
        'ix_bookings_status': ['status'],
    }.items():
        if index_name not in existing_indexes:
            op.create_index(index_name, 'bookings', columns, unique=False)


def downgrade() -> None:
    op.drop_index('ix_bookings_status', table_name='bookings')
    op.drop_index('ix_bookings_provider_id', table_name='bookings')
    op.drop_index('ix_bookings_tourist_id', table_name='bookings')
    op.drop_index('ix_bookings_id', table_name='bookings')
    op.drop_table('bookings')

    with op.batch_alter_table('providers', recreate='always') as batch_op:
        batch_op.drop_index('ix_providers_region')
        batch_op.drop_column('region')
        batch_op.drop_column('languages')
