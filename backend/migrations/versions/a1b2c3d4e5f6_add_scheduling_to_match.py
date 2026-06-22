"""add scheduled_by and match_time to match

Revision ID: a1b2c3d4e5f6
Revises: c82a826e1482
Create Date: 2025-05-03 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'a1b2c3d4e5f6'
down_revision = 'c82a826e1482'
branch_labels = None
depends_on = None


def upgrade():
    # Add scheduled_by — FK to users.id, nullable (null = not yet claimed)
    op.add_column(
        'match',
        sa.Column(
            'scheduled_by',
            sa.Integer(),
            sa.ForeignKey('users.id', ondelete='SET NULL'),
            nullable=True,
        )
    )
    # Add match_time — stores "HH:MM" string chosen by the scheduler
    op.add_column(
        'match',
        sa.Column('match_time', sa.VARCHAR(5), nullable=True)
    )


def downgrade():
    op.drop_column('match', 'scheduled_by')
    op.drop_column('match', 'match_time')
