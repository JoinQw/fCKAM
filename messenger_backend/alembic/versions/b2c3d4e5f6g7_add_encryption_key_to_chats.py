"""add encryption key to chats

Revision ID: b2c3d4e5f6g7
Revises: a1b2c3d4e5f6
Create Date: 2026-04-15 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b2c3d4e5f6g7'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Добавляем поле encryption_key в таблицу chats"""
    op.add_column('chats', sa.Column('encryption_key', sa.Text(), nullable=True))


def downgrade() -> None:
    """Удаляем поле encryption_key из таблицы chats"""
    op.drop_column('chats', 'encryption_key')
