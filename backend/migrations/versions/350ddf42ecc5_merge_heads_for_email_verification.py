"""merge heads for email verification

Revision ID: 350ddf42ecc5
Revises: 5ee5e2b39218, 8ba848a51070, a1b2c3d4e5f6, add_elo_decay_columns
Create Date: 2026-05-13 11:00:30.799034

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '350ddf42ecc5'
down_revision = ('5ee5e2b39218', '8ba848a51070', 'a1b2c3d4e5f6', 'add_elo_decay_columns')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
