"""add last_activity to sessions

Revision ID: add_last_activity_to_sessions
Revises: add_public_key_to_users
Create Date: 2026-05-11

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'add_last_activity_to_sessions'
down_revision: Union[str, None] = 'add_public_key_to_users'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('sessions', sa.Column('last_activity', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True))


def downgrade() -> None:
    op.drop_column('sessions', 'last_activity')
