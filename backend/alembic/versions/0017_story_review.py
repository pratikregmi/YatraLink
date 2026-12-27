"""Admin review of stories written by travelers and local guides.

Revision ID: 0017_story_review
Revises: 0016_plan_sharing
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = '0017_story_review'
down_revision: str | None = '0016_plan_sharing'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # The status column is a plain VARCHAR(20) with no CHECK constraint, so the new
    # 'pending' and 'rejected' values need no change to it.
    op.add_column('blog_posts', sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('blog_posts', sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('blog_posts', sa.Column('review_note', sa.Text(), nullable=True))


def downgrade() -> None:
    # Stories still waiting or sent back go back to drafts, which the old code understands.
    op.execute("UPDATE blog_posts SET status = 'draft' WHERE status IN ('pending', 'rejected')")
    with op.batch_alter_table('blog_posts') as batch:
        batch.drop_column('review_note')
        batch.drop_column('reviewed_at')
        batch.drop_column('submitted_at')
