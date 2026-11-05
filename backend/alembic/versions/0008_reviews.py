"""add reviews

Revision ID: 0008_reviews
Revises: 0007_verification_and_auth_tokens
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0008_reviews'
down_revision: str | None = '0007_verification_and_auth_tokens'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    if 'reviews' in set(sa.inspect(op.get_bind()).get_table_names()):
        return
    op.create_table(
        'reviews',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('booking_id', sa.Integer(), nullable=False),
        sa.Column('tourist_id', sa.Integer(), nullable=False),
        sa.Column('provider_id', sa.Integer(), nullable=False),
        sa.Column('rating', sa.Integer(), nullable=False),
        sa.Column('comment', sa.Text(), nullable=True),
        sa.Column('is_hidden', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['booking_id'], ['bookings.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tourist_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['provider_id'], ['providers.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('booking_id'),
    )
    op.create_index('ix_reviews_id', 'reviews', ['id'], unique=False)
    op.create_index('ix_reviews_tourist_id', 'reviews', ['tourist_id'], unique=False)
    op.create_index('ix_reviews_provider_id', 'reviews', ['provider_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_reviews_provider_id', table_name='reviews')
    op.drop_index('ix_reviews_tourist_id', table_name='reviews')
    op.drop_index('ix_reviews_id', table_name='reviews')
    op.drop_table('reviews')
