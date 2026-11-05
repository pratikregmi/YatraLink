"""add provider verification and one-use auth token tables

Revision ID: 0007_verification_and_auth_tokens
Revises: 0006_provider_availability
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0007_verification_and_auth_tokens'
down_revision: str | None = '0006_provider_availability'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def _create_verification() -> None:
    verification_type = sa.Enum('id', 'certificate', 'experience', 'phone', name='verificationtype', native_enum=False, create_constraint=True)
    verification_status = sa.Enum('pending', 'approved', 'rejected', name='verificationstatus', native_enum=False, create_constraint=True)
    op.create_table(
        'provider_verifications',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('provider_id', sa.Integer(), nullable=False),
        sa.Column('verification_type', verification_type, nullable=False),
        sa.Column('value', sa.String(length=500), nullable=False),
        sa.Column('status', verification_status, nullable=False, server_default='pending'),
        sa.Column('review_reason', sa.String(length=1000), nullable=True),
        sa.Column('reviewed_by_user_id', sa.Integer(), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['provider_id'], ['providers.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['reviewed_by_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.UniqueConstraint('provider_id', 'verification_type', name='uq_provider_verification_type'),
    )
    op.create_index('ix_provider_verifications_id', 'provider_verifications', ['id'], unique=False)
    op.create_index('ix_provider_verifications_provider_id', 'provider_verifications', ['provider_id'], unique=False)


def _create_token_table(table_name: str) -> None:
    op.create_table(
        table_name,
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('token_hash'),
    )
    op.create_index(f'ix_{table_name}_id', table_name, ['id'], unique=False)
    op.create_index(f'ix_{table_name}_user_id', table_name, ['user_id'], unique=False)
    op.create_index(f'ix_{table_name}_token_hash', table_name, ['token_hash'], unique=True)


def upgrade() -> None:
    tables = _tables()
    if 'provider_verifications' not in tables:
        _create_verification()
    if 'email_verification_tokens' not in tables:
        _create_token_table('email_verification_tokens')
    if 'password_reset_tokens' not in tables:
        _create_token_table('password_reset_tokens')


def downgrade() -> None:
    op.drop_index('ix_password_reset_tokens_token_hash', table_name='password_reset_tokens')
    op.drop_index('ix_password_reset_tokens_user_id', table_name='password_reset_tokens')
    op.drop_index('ix_password_reset_tokens_id', table_name='password_reset_tokens')
    op.drop_table('password_reset_tokens')
    op.drop_index('ix_email_verification_tokens_token_hash', table_name='email_verification_tokens')
    op.drop_index('ix_email_verification_tokens_user_id', table_name='email_verification_tokens')
    op.drop_index('ix_email_verification_tokens_id', table_name='email_verification_tokens')
    op.drop_table('email_verification_tokens')
    op.drop_index('ix_provider_verifications_provider_id', table_name='provider_verifications')
    op.drop_index('ix_provider_verifications_id', table_name='provider_verifications')
    op.drop_table('provider_verifications')
