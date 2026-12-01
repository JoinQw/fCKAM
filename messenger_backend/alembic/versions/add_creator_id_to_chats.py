"""add creator_id to chats

Revision ID: add_creator_id_to_chats
Revises: add_last_activity_to_sessions
Create Date: 2026-05-18

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'add_creator_id_to_chats'
down_revision: Union[str, None] = 'add_last_activity_to_sessions'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('chats', sa.Column('creator_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_chats_creator_id', 'chats', 'users', ['creator_id'], ['id'])


def downgrade() -> None:
    op.drop_constraint('fk_chats_creator_id', 'chats', type_='foreignkey')
    op.drop_column('chats', 'creator_id')
