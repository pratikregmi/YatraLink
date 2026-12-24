"""add story likes and comments

Revision ID: 0012_story_engagement
Revises: 0011_vehicle_rentals
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0012_story_engagement'
down_revision: str | None = '0011_vehicle_rentals'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'story_likes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('post_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['post_id'], ['blog_posts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('post_id', 'user_id', name='uq_story_likes_post_user'),
    )
    op.create_index(op.f('ix_story_likes_id'), 'story_likes', ['id'])
    op.create_index(op.f('ix_story_likes_post_id'), 'story_likes', ['post_id'])
    op.create_index(op.f('ix_story_likes_user_id'), 'story_likes', ['user_id'])

    op.create_table(
        'story_comments',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('post_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('parent_id', sa.Integer(), nullable=True),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('removed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('removed_by_user_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['post_id'], ['blog_posts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['parent_id'], ['story_comments.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['removed_by_user_id'], ['users.id'], ondelete='SET NULL'),
    )
    op.create_index(op.f('ix_story_comments_id'), 'story_comments', ['id'])
    op.create_index(op.f('ix_story_comments_post_id'), 'story_comments', ['post_id'])
    op.create_index(op.f('ix_story_comments_user_id'), 'story_comments', ['user_id'])
    op.create_index(op.f('ix_story_comments_parent_id'), 'story_comments', ['parent_id'])
    op.create_index(op.f('ix_story_comments_created_at'), 'story_comments', ['created_at'])


def downgrade() -> None:
    op.drop_index(op.f('ix_story_comments_created_at'), table_name='story_comments')
    op.drop_index(op.f('ix_story_comments_parent_id'), table_name='story_comments')
    op.drop_index(op.f('ix_story_comments_user_id'), table_name='story_comments')
    op.drop_index(op.f('ix_story_comments_post_id'), table_name='story_comments')
    op.drop_index(op.f('ix_story_comments_id'), table_name='story_comments')
    op.drop_table('story_comments')
    op.drop_index(op.f('ix_story_likes_user_id'), table_name='story_likes')
    op.drop_index(op.f('ix_story_likes_post_id'), table_name='story_likes')
    op.drop_index(op.f('ix_story_likes_id'), table_name='story_likes')
    op.drop_table('story_likes')
