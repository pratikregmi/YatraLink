"""add traveler and provider messages

Revision ID: 0015_messages
Revises: 0014_trip_plans
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = '0015_messages'
down_revision: str | None = '0014_trip_plans'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'conversations',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('tourist_user_id', sa.Integer(), nullable=False),
        sa.Column('provider_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('last_message_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('tourist_last_read_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('provider_last_read_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['tourist_user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['provider_id'], ['providers.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('tourist_user_id', 'provider_id', name='uq_conversations_tourist_provider'),
    )
    op.create_index(op.f('ix_conversations_id'), 'conversations', ['id'])
    op.create_index(op.f('ix_conversations_tourist_user_id'), 'conversations', ['tourist_user_id'])
    op.create_index(op.f('ix_conversations_provider_id'), 'conversations', ['provider_id'])
    op.create_index(op.f('ix_conversations_last_message_at'), 'conversations', ['last_message_at'])

    op.create_table(
        'conversation_messages',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('conversation_id', sa.Integer(), nullable=False),
        sa.Column('sender_user_id', sa.Integer(), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('reported_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('reported_by_user_id', sa.Integer(), nullable=True),
        sa.Column('removed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('removed_by_user_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['conversation_id'], ['conversations.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['sender_user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['reported_by_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['removed_by_user_id'], ['users.id'], ondelete='SET NULL'),
    )
    op.create_index(op.f('ix_conversation_messages_id'), 'conversation_messages', ['id'])
    op.create_index(op.f('ix_conversation_messages_conversation_id'), 'conversation_messages', ['conversation_id'])
    op.create_index(op.f('ix_conversation_messages_sender_user_id'), 'conversation_messages', ['sender_user_id'])
    op.create_index(op.f('ix_conversation_messages_created_at'), 'conversation_messages', ['created_at'])
    op.create_index(op.f('ix_conversation_messages_reported_at'), 'conversation_messages', ['reported_at'])


def downgrade() -> None:
    op.drop_index(op.f('ix_conversation_messages_reported_at'), table_name='conversation_messages')
    op.drop_index(op.f('ix_conversation_messages_created_at'), table_name='conversation_messages')
    op.drop_index(op.f('ix_conversation_messages_sender_user_id'), table_name='conversation_messages')
    op.drop_index(op.f('ix_conversation_messages_conversation_id'), table_name='conversation_messages')
    op.drop_index(op.f('ix_conversation_messages_id'), table_name='conversation_messages')
    op.drop_table('conversation_messages')
    op.drop_index(op.f('ix_conversations_last_message_at'), table_name='conversations')
    op.drop_index(op.f('ix_conversations_provider_id'), table_name='conversations')
    op.drop_index(op.f('ix_conversations_tourist_user_id'), table_name='conversations')
    op.drop_index(op.f('ix_conversations_id'), table_name='conversations')
    op.drop_table('conversations')
