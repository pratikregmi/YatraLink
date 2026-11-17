"""sync schema with models

Revision ID: 3ad6e642e0d0
Revises: 0008_reviews
Create Date: 2026-11-16 23:30:06.389360
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '3ad6e642e0d0'
down_revision: Union[str, None] = '0008_reviews'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('bookings') as batch_op:
        batch_op.alter_column(
            'status',
            existing_type=sa.String(length=9),
            type_=sa.String(length=20),
            existing_nullable=False,
            existing_server_default=sa.text("'requested'"),
        )

    with op.batch_alter_table('provider_verifications') as batch_op:
        batch_op.alter_column(
            'verification_type',
            existing_type=sa.String(length=11),
            type_=sa.String(length=20),
            existing_nullable=False,
        )
        batch_op.alter_column(
            'status',
            existing_type=sa.String(length=8),
            type_=sa.String(length=20),
            existing_nullable=False,
            existing_server_default=sa.text("'pending'"),
        )

    with op.batch_alter_table('providers') as batch_op:
        batch_op.alter_column(
            'category',
            existing_type=sa.String(length=14),
            type_=sa.String(length=20),
            existing_nullable=False,
        )
        batch_op.alter_column(
            'status',
            existing_type=sa.String(length=9),
            type_=sa.String(length=20),
            existing_nullable=False,
            existing_server_default=sa.text("'pending'"),
        )

    with op.batch_alter_table('refresh_tokens') as batch_op:
        batch_op.create_index('ix_refresh_tokens_token_hash', ['token_hash'], unique=True)

    with op.batch_alter_table('users') as batch_op:
        batch_op.alter_column(
            'role',
            existing_type=sa.String(length=11),
            type_=sa.String(length=20),
            existing_nullable=False,
            existing_server_default=sa.text("'TOURIST'"),
        )


def downgrade() -> None:
    with op.batch_alter_table('users') as batch_op:
        batch_op.alter_column(
            'role',
            existing_type=sa.String(length=20),
            type_=sa.String(length=11),
            existing_nullable=False,
            existing_server_default=sa.text("'TOURIST'"),
        )

    with op.batch_alter_table('refresh_tokens') as batch_op:
        batch_op.drop_index('ix_refresh_tokens_token_hash')

    with op.batch_alter_table('providers') as batch_op:
        batch_op.alter_column(
            'status',
            existing_type=sa.String(length=20),
            type_=sa.String(length=9),
            existing_nullable=False,
            existing_server_default=sa.text("'pending'"),
        )
        batch_op.alter_column(
            'category',
            existing_type=sa.String(length=20),
            type_=sa.String(length=14),
            existing_nullable=False,
        )

    with op.batch_alter_table('provider_verifications') as batch_op:
        batch_op.alter_column(
            'status',
            existing_type=sa.String(length=20),
            type_=sa.String(length=8),
            existing_nullable=False,
            existing_server_default=sa.text("'pending'"),
        )
        batch_op.alter_column(
            'verification_type',
            existing_type=sa.String(length=20),
            type_=sa.String(length=11),
            existing_nullable=False,
        )

    with op.batch_alter_table('bookings') as batch_op:
        batch_op.alter_column(
            'status',
            existing_type=sa.String(length=20),
            type_=sa.String(length=9),
            existing_nullable=False,
            existing_server_default=sa.text("'requested'"),
        )