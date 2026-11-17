"""add refresh token rotation and account security metadata

Revision ID: 0003_auth_security_foundation
Revises: 0002_add_provider_profiles
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '0003_auth_security_foundation'
down_revision: str | None = '0002_add_provider_profiles'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'health_checks',
        sa.Column('id', sa.Integer(), primary_key=True),
    )
    op.create_index('ix_health_checks_id', 'health_checks', ['id'], unique=False)

    user_role_enum = sa.Enum(
        'TOURIST',
        'LOCAL_GUIDE',
        'PROVIDER',
        'ADMIN',
        name='userrole',
        native_enum=False,
        create_constraint=True,
    )
    with op.batch_alter_table('users', recreate='always') as batch_op:
        batch_op.alter_column(
            'role',
            existing_type=sa.String(length=20),
            type_=user_role_enum,
            existing_nullable=False,
            existing_server_default=sa.text("'TOURIST'"),
        )

    provider_status_enum = sa.Enum(
        'pending',
        'approved',
        'rejected',
        'suspended',
        name='providerstatus',
        native_enum=False,
        create_constraint=True,
    )
    with op.batch_alter_table('providers', recreate='always') as batch_op:
        batch_op.add_column(sa.Column('status', provider_status_enum, nullable=False, server_default='pending'))

    op.create_table(
        'refresh_tokens',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('token_hash', sa.String(length=255), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('replaced_by_token_hash', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('token_hash'),
    )
    op.create_index('ix_refresh_tokens_id', 'refresh_tokens', ['id'], unique=False)
    op.create_index('ix_refresh_tokens_user_id', 'refresh_tokens', ['user_id'], unique=False)
    op.create_index('ix_refresh_tokens_replaced_by_token_hash', 'refresh_tokens', ['replaced_by_token_hash'], unique=False)

    with op.batch_alter_table('users', recreate='always') as batch_op:
        batch_op.add_column(sa.Column('consent_at', sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column('email_verified_at', sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column('created_by_user_id', sa.Integer(), nullable=True))
        batch_op.create_index('ix_users_created_by_user_id', ['created_by_user_id'], unique=False)
        batch_op.create_foreign_key(
            'fk_users_created_by_user_id_users',
            'users',
            ['created_by_user_id'],
            ['id'],
            ondelete='SET NULL',
        )

    op.create_table(
        'admin_audit_logs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('actor_user_id', sa.Integer(), nullable=False),
        sa.Column('action', sa.String(length=100), nullable=False),
        sa.Column('target_user_id', sa.Integer(), nullable=True),
        sa.Column('details', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['actor_user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['target_user_id'], ['users.id'], ondelete='SET NULL'),
    )
    op.create_index('ix_admin_audit_logs_id', 'admin_audit_logs', ['id'], unique=False)
    op.create_index('ix_admin_audit_logs_actor_user_id', 'admin_audit_logs', ['actor_user_id'], unique=False)
    op.create_index('ix_admin_audit_logs_target_user_id', 'admin_audit_logs', ['target_user_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_admin_audit_logs_target_user_id', table_name='admin_audit_logs')
    op.drop_index('ix_admin_audit_logs_actor_user_id', table_name='admin_audit_logs')
    op.drop_index('ix_admin_audit_logs_id', table_name='admin_audit_logs')
    op.drop_table('admin_audit_logs')

    with op.batch_alter_table('providers', recreate='always') as batch_op:
        batch_op.drop_constraint('providerstatus', type_='check')
        batch_op.drop_column('status')

    user_role_enum = sa.Enum(
        'TOURIST',
        'LOCAL_GUIDE',
        'PROVIDER',
        name='userrole',
        native_enum=False,
        create_constraint=True,
    )
    with op.batch_alter_table('users', recreate='always') as batch_op:
        batch_op.alter_column(
            'role',
            existing_type=sa.String(length=20),
            type_=user_role_enum,
            existing_nullable=False,
            existing_server_default=sa.text("'TOURIST'"),
        )

    with op.batch_alter_table('users', recreate='always') as batch_op:
        batch_op.drop_constraint('fk_users_created_by_user_id_users', type_='foreignkey')
        batch_op.drop_index('ix_users_created_by_user_id')
        batch_op.drop_column('created_by_user_id')
        batch_op.drop_column('email_verified_at')
        batch_op.drop_column('consent_at')

    op.drop_index('ix_refresh_tokens_replaced_by_token_hash', table_name='refresh_tokens')
    op.drop_index('ix_refresh_tokens_user_id', table_name='refresh_tokens')
    op.drop_index('ix_refresh_tokens_id', table_name='refresh_tokens')
    op.drop_table('refresh_tokens')
    op.drop_index('ix_health_checks_id', table_name='health_checks')
    op.drop_table('health_checks')
