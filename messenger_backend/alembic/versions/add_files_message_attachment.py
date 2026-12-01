"""Update files table for message attachment

Revision ID: add_files_message_attachment
Revises: c3d4e5f6g7h8
Create Date: 2026-04-16

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'add_files_message_attachment'
down_revision: Union[str, Sequence[str], None] = 'c3d4e5f6g7h8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('files', sa.Column('message_id', sa.BigInteger(), sa.ForeignKey('messages.id', ondelete='CASCADE'), nullable=True))
    op.add_column('files', sa.Column('sender_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False))
    op.add_column('files', sa.Column('file_type', sa.String(length=50), nullable=True))
    op.add_column('files', sa.Column('file_size', sa.Integer(), nullable=True))
    op.add_column('files', sa.Column('storage_path', sa.String(length=500), nullable=False))

    op.drop_column('files', 'filetype')
    op.drop_column('files', 'content')


def downgrade() -> None:
    op.add_column('files', sa.Column('filetype', sa.String(length=50), nullable=True))
    op.add_column('files', sa.Column('content', sa.LargeBinary(), nullable=True))

    op.drop_column('files', 'storage_path')
    op.drop_column('files', 'file_size')
    op.drop_column('files', 'file_type')
    op.drop_column('files', 'sender_id')
    op.drop_column('files', 'message_id')