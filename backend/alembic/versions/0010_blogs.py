"""add blogger profiles, blog posts and blog media

Revision ID: 0010_blogs
Revises: 0009_provider_service_areas
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0010_blogs'
down_revision: str | None = '0009_provider_service_areas'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _enum(*values: str, name: str) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False, length=20)


def upgrade() -> None:
    # Migration 0003 created a CHECK constraint named `userrole` listing the old roles. Some
    # databases still have it, and it would reject the new BLOGGER role. Roles are validated
    # by the application (UserRole), so drop the constraint wherever it still exists.
    bind = op.get_bind()
    if bind.dialect.name == 'postgresql':
        op.execute('ALTER TABLE users DROP CONSTRAINT IF EXISTS userrole')
    else:
        checks = {item.get('name') for item in sa.inspect(bind).get_check_constraints('users')}
        if 'userrole' in checks:
            with op.batch_alter_table('users', recreate='always') as batch_op:
                batch_op.drop_constraint('userrole', type_='check')

    op.create_table(
        'blogger_profiles',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('status', _enum('pending', 'approved', 'rejected', 'suspended', name='bloggerstatus'), nullable=False),
        sa.Column('bio', sa.Text(), nullable=True),
        sa.Column('home_base', sa.String(length=120), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('reviewed_by_user_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['reviewed_by_user_id'], ['users.id'], ondelete='SET NULL'),
    )
    op.create_index('ix_blogger_profiles_id', 'blogger_profiles', ['id'], unique=False)
    op.create_index('ix_blogger_profiles_user_id', 'blogger_profiles', ['user_id'], unique=True)
    op.create_index('ix_blogger_profiles_status', 'blogger_profiles', ['status'], unique=False)

    op.create_table(
        'blog_posts',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('slug', sa.String(length=160), nullable=False),
        sa.Column('kind', _enum('story', 'guide', name='blogpostkind'), nullable=False),
        sa.Column('title', sa.String(length=160), nullable=False),
        sa.Column('excerpt', sa.String(length=320), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('destination_slug', sa.String(length=80), nullable=True),
        sa.Column('place_slug', sa.String(length=80), nullable=True),
        sa.Column('author_user_id', sa.Integer(), nullable=True),
        sa.Column('status', _enum('draft', 'published', name='blogpoststatus'), nullable=False),
        sa.Column('is_hidden', sa.Boolean(), nullable=False),
        sa.Column('is_sample', sa.Boolean(), nullable=False),
        sa.Column('photo_assets', sa.String(length=500), nullable=False),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['author_user_id'], ['users.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_blog_posts_id', 'blog_posts', ['id'], unique=False)
    op.create_index('ix_blog_posts_slug', 'blog_posts', ['slug'], unique=True)
    op.create_index('ix_blog_posts_kind', 'blog_posts', ['kind'], unique=False)
    op.create_index('ix_blog_posts_destination_slug', 'blog_posts', ['destination_slug'], unique=False)
    op.create_index('ix_blog_posts_author_user_id', 'blog_posts', ['author_user_id'], unique=False)
    op.create_index('ix_blog_posts_status', 'blog_posts', ['status'], unique=False)
    op.create_index('ix_blog_posts_published_at', 'blog_posts', ['published_at'], unique=False)

    op.create_table(
        'blog_media',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('owner_user_id', sa.Integer(), nullable=False),
        sa.Column('post_id', sa.Integer(), nullable=True),
        sa.Column('kind', _enum('image', 'video', name='blogmediakind'), nullable=False),
        sa.Column('storage_name', sa.String(length=80), nullable=False),
        sa.Column('content_type', sa.String(length=60), nullable=False),
        sa.Column('size_bytes', sa.Integer(), nullable=False),
        sa.Column('caption', sa.String(length=200), nullable=True),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('is_cover', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['owner_user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['post_id'], ['blog_posts.id'], ondelete='SET NULL'),
        sa.UniqueConstraint('storage_name'),
    )
    op.create_index('ix_blog_media_id', 'blog_media', ['id'], unique=False)
    op.create_index('ix_blog_media_owner_user_id', 'blog_media', ['owner_user_id'], unique=False)
    op.create_index('ix_blog_media_post_id', 'blog_media', ['post_id'], unique=False)


def downgrade() -> None:
    for name in ('ix_blog_media_post_id', 'ix_blog_media_owner_user_id', 'ix_blog_media_id'):
        op.drop_index(name, table_name='blog_media')
    op.drop_table('blog_media')
    for name in (
        'ix_blog_posts_published_at',
        'ix_blog_posts_status',
        'ix_blog_posts_author_user_id',
        'ix_blog_posts_destination_slug',
        'ix_blog_posts_kind',
        'ix_blog_posts_slug',
        'ix_blog_posts_id',
    ):
        op.drop_index(name, table_name='blog_posts')
    op.drop_table('blog_posts')
    for name in ('ix_blogger_profiles_status', 'ix_blogger_profiles_user_id', 'ix_blogger_profiles_id'):
        op.drop_index(name, table_name='blogger_profiles')
    op.drop_table('blogger_profiles')
