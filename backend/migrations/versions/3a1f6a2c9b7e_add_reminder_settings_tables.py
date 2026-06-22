"""add reminder settings tables

Revision ID: 3a1f6a2c9b7e
Revises: fb6cea2c4269
Create Date: 2026-05-15 23:58:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


# revision identifiers, used by Alembic.
revision = '3a1f6a2c9b7e'
down_revision = 'fb6cea2c4269'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)

    if 'user_reminder_settings' not in inspector.get_table_names():
        op.create_table(
            'user_reminder_settings',
            sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
            sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.text('true')),
            sa.Column('days_before', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('remind_hour', sa.Integer(), nullable=False, server_default='7'),
            sa.Column('channel', sa.VARCHAR(10), nullable=False, server_default='site'),
            sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        )

    if 'match_reminder' not in inspector.get_table_names():
        op.create_table(
            'match_reminder',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('match_id', sa.Integer(), sa.ForeignKey('match.id', ondelete='CASCADE'), nullable=False),
            sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
            sa.Column('remind_at', sa.DateTime(), nullable=False),
            sa.Column('channel', sa.VARCHAR(10), nullable=False, server_default='site'),
            sa.Column('sent', sa.Boolean(), nullable=False, server_default=sa.text('false')),
            sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        )
        op.create_unique_constraint('uq_match_reminder_per_user', 'match_reminder', ['match_id', 'user_id'])
        op.create_check_constraint('check_reminder_channel', 'match_reminder', "channel IN ('email', 'site', 'both')")


def downgrade():
    op.drop_constraint('check_reminder_channel', 'match_reminder', type_='check')
    op.drop_constraint('uq_match_reminder_per_user', 'match_reminder', type_='unique')
    op.drop_table('match_reminder')
    op.drop_table('user_reminder_settings')
