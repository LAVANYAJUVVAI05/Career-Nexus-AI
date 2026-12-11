"""add_career_reports_snapshot_table

Revision ID: 7b3e9f2c1a04
Revises: 4a8c2d1e9b0f
Create Date: 2026-12-11 12:45:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "7b3e9f2c1a04"
down_revision: Union[str, None] = "4a8c2d1e9b0f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "career_reports" not in inspector.get_table_names():
        op.create_table(
            "career_reports",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("session_id", sa.Integer(), nullable=True),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("report_type", sa.String(length=40), nullable=False),
            sa.Column("overall_score", sa.Float(), nullable=False),
            sa.Column("skills_assessed_count", sa.Integer(), nullable=False),
            sa.Column("verified_skills_count", sa.Integer(), nullable=False),
            sa.Column("target_career_title", sa.String(length=150), nullable=True),
            sa.Column("snapshot_json", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["session_id"], ["assessment_sessions.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_career_reports_id"), "career_reports", ["id"], unique=False)
        op.create_index(op.f("ix_career_reports_user_id"), "career_reports", ["user_id"], unique=False)
        op.create_index(op.f("ix_career_reports_session_id"), "career_reports", ["session_id"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "career_reports" in inspector.get_table_names():
        op.drop_index(op.f("ix_career_reports_session_id"), table_name="career_reports")
        op.drop_index(op.f("ix_career_reports_user_id"), table_name="career_reports")
        op.drop_index(op.f("ix_career_reports_id"), table_name="career_reports")
        op.drop_table("career_reports")
