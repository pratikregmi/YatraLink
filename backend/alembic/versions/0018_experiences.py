"""Local experiences that guides list, and travelers' requests to join them.

Revision ID: 0018_experiences
Revises: 0017_story_review
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0018_experiences'
down_revision: str | None = '0017_story_review'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _enum(*values: str, name: str) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False, length=20)


def upgrade() -> None:
    op.create_table(
        'experiences',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('provider_id', sa.Integer(), nullable=False),
        sa.Column(
            'category',
            _enum('cooking', 'craft', 'walk', 'nature', 'spiritual', 'adventure', 'other', name='experiencecategory'),
            nullable=False,
        ),
        sa.Column('title', sa.String(length=120), nullable=False),
        sa.Column('summary', sa.String(length=300), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('destination_slug', sa.String(length=60), nullable=False),
        sa.Column('meeting_point', sa.String(length=160), nullable=False),
        sa.Column('duration_minutes', sa.Integer(), nullable=False),
        sa.Column('price_per_person', sa.Numeric(10, 2), nullable=False),
        sa.Column('max_group', sa.Integer(), nullable=False),
        sa.Column('run_days', sa.String(length=20), nullable=False),
        sa.Column('start_time', sa.String(length=5), nullable=True),
        sa.Column('includes', sa.Text(), nullable=True),
        sa.Column('status', _enum('pending', 'approved', 'rejected', name='experiencestatus'), nullable=False),
        sa.Column('review_note', sa.Text(), nullable=True),
        sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('hidden_by_admin', sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['provider_id'], ['providers.id'], ondelete='RESTRICT'),
    )
    op.create_index('ix_experiences_id', 'experiences', ['id'], unique=False)
    op.create_index('ix_experiences_provider_id', 'experiences', ['provider_id'], unique=False)
    op.create_index('ix_experiences_category', 'experiences', ['category'], unique=False)
    op.create_index('ix_experiences_destination_slug', 'experiences', ['destination_slug'], unique=False)
    op.create_index('ix_experiences_status', 'experiences', ['status'], unique=False)

    op.create_table(
        'experience_bookings',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('experience_id', sa.Integer(), nullable=False),
        sa.Column('tourist_id', sa.Integer(), nullable=False),
        sa.Column('day', sa.Date(), nullable=False),
        sa.Column('people', sa.Integer(), nullable=False),
        sa.Column(
            'status',
            _enum('requested', 'accepted', 'declined', 'cancelled', 'completed', name='experiencebookingstatus'),
            nullable=False,
        ),
        sa.Column('price_snapshot', sa.Numeric(10, 2), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['experience_id'], ['experiences.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['tourist_id'], ['users.id'], ondelete='RESTRICT'),
    )
    op.create_index('ix_experience_bookings_id', 'experience_bookings', ['id'], unique=False)
    op.create_index('ix_experience_bookings_experience_id', 'experience_bookings', ['experience_id'], unique=False)
    op.create_index('ix_experience_bookings_tourist_id', 'experience_bookings', ['tourist_id'], unique=False)
    op.create_index('ix_experience_bookings_day', 'experience_bookings', ['day'], unique=False)
    op.create_index('ix_experience_bookings_status', 'experience_bookings', ['status'], unique=False)


def downgrade() -> None:
    op.drop_table('experience_bookings')
    op.drop_table('experiences')
