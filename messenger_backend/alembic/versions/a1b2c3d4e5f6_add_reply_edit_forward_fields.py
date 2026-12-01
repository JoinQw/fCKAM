"""add reply_to, is_edited, forwarded fields to messages

Revision ID: a1b2c3d4e5f6
Revises: 46a4ec3f110c
Create Date: 2026-04-14 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '2c7f370d7e17'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('messages', sa.Column('reply_to_id', sa.BigInteger(), sa.ForeignKey('messages.id', ondelete='SET NULL'), nullable=True))
    op.add_column('messages', sa.Column('is_edited', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('messages', sa.Column('forwarded_from_chat_id', sa.Integer(), nullable=True))
    op.add_column('messages', sa.Column('forwarded_from_username', sa.String(50), nullable=True))


def downgrade() -> None:
    op.drop_column('messages', 'forwarded_from_username')
    op.drop_column('messages', 'forwarded_from_chat_id')
    op.drop_column('messages', 'is_edited')
    op.drop_column('messages', 'reply_to_id')
