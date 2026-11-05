"""reconcile partially applied auth security schema

Revision ID: 0004_reconcile_auth_security_schema
Revises: 0003_auth_security_foundation
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0004_reconcile_auth_security_schema'
down_revision: str | None = '0003_auth_security_foundation'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _columns(table_name: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    return {column['name'] for column in inspector.get_columns(table_name)}


def upgrade() -> None:
    if 'status' not in _columns('providers'):
        with op.batch_alter_table('providers', recreate='always') as batch_op:
            batch_op.add_column(
                sa.Column('status', sa.String(length=20), nullable=False, server_default='pending'),
            )

    if 'replaced_by_token_hash' not in _columns('refresh_tokens'):
        with op.batch_alter_table('refresh_tokens', recreate='always') as batch_op:
            batch_op.add_column(sa.Column('replaced_by_token_hash', sa.String(length=255), nullable=True))
            batch_op.create_index(
                'ix_refresh_tokens_replaced_by_token_hash',
                ['replaced_by_token_hash'],
                unique=False,
            )

    user_columns = _columns('users')
    missing_user_columns = {
        'consent_at': sa.Column('consent_at', sa.DateTime(timezone=True), nullable=True),
        'email_verified_at': sa.Column('email_verified_at', sa.DateTime(timezone=True), nullable=True),
        'created_by_user_id': sa.Column('created_by_user_id', sa.Integer(), nullable=True),
    }
    if missing_user_columns.keys() - user_columns:
        with op.batch_alter_table('users', recreate='always') as batch_op:
            for column_name, column in missing_user_columns.items():
                if column_name not in user_columns:
                    batch_op.add_column(column)
            if 'created_by_user_id' not in user_columns:
                batch_op.create_index('ix_users_created_by_user_id', ['created_by_user_id'], unique=False)
                batch_op.create_foreign_key(
                    'fk_users_created_by_user_id_users',
                    'users',
                    ['created_by_user_id'],
                    ['id'],
                    ondelete='SET NULL',
                )


def downgrade() -> None:
    # This reconciliation is intentionally not destructive. Restore from the
    # pre-migration backup if a rollback is required.
    pass
