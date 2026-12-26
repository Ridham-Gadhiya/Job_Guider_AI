"""Add job_action_plans cache table.

Revision ID: 0003_job_action_plans
Revises: 0002_agentic_platform
Create Date: 2026-12-26
"""
from alembic import op
import sqlalchemy as sa


revision = "0003_job_action_plans"
down_revision = "0002_agentic_platform"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "job_action_plans",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_id", sa.Integer(), sa.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("match_pct", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("skill_gaps_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("mini_project_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("bullet_rewrites_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("checklist_30d_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("provider", sa.String(length=40), nullable=False, server_default="deterministic"),
        sa.Column("used_fallback", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("prompt_version", sa.String(length=40), nullable=False, server_default="action-plan-v1.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "job_id", name="uq_job_action_plans_user_job"),
    )
    op.create_index("ix_job_action_plans_user_id", "job_action_plans", ["user_id"])
    op.create_index("ix_job_action_plans_job_id", "job_action_plans", ["job_id"])


def downgrade() -> None:
    op.drop_index("ix_job_action_plans_job_id", table_name="job_action_plans")
    op.drop_index("ix_job_action_plans_user_id", table_name="job_action_plans")
    op.drop_table("job_action_plans")
