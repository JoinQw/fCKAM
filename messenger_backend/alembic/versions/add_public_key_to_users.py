"""Add public_key to users

Revision ID: add_public_key_to_users
Revises: 
Create Date: 2026-04-16

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'add_public_key_to_users'
down_revision: Union[str, Sequence[str], None] = 'add_files_message_attachment'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('public_key', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'public_key')