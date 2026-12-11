"""add_roadmap_stages_and_item_progress

Revision ID: 4a8c2d1e9b0f
Revises: 3270966a8a83
Create Date: 2026-12-11 12:10:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "4a8c2d1e9b0f"
down_revision: Union[str, None] = "3270966a8a83"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "roadmap_tasks" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("roadmap_tasks")}
        if "stages" not in cols:
            op.add_column("roadmap_tasks", sa.Column("stages", sa.JSON(), nullable=True))
        if "completed_item_ids" not in cols:
            op.add_column("roadmap_tasks", sa.Column("completed_item_ids", sa.JSON(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "roadmap_tasks" in inspector.get_table_names():
        cols = {c["name"] for c in inspector.get_columns("roadmap_tasks")}
        if "completed_item_ids" in cols:
            op.drop_column("roadmap_tasks", "completed_item_ids")
        if "stages" in cols:
            op.drop_column("roadmap_tasks", "stages")
