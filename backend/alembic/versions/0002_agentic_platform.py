"""add candidate_profiles, resume_audits, ingestion_runs, and job normalization columns

Revision ID: 0002_agentic_platform
Revises: 0001_initial_schema
Create Date: 2026-12-26 14:52:00
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_agentic_platform"
down_revision: str | Sequence[str] | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("jobs", sa.Column("content_hash", sa.String(length=64), nullable=True))
    op.add_column("jobs", sa.Column("experience_level", sa.String(length=30), nullable=True))
    op.add_column("jobs", sa.Column("experience_min_years", sa.Integer(), nullable=True))
    op.add_column("jobs", sa.Column("experience_max_years", sa.Integer(), nullable=True))
    op.add_column("jobs", sa.Column("required_skills_json", sa.Text(), nullable=True))
    op.add_column("jobs", sa.Column("nice_to_have_skills_json", sa.Text(), nullable=True))
    op.add_column("jobs", sa.Column("normalized_version", sa.String(length=30), nullable=True))
    op.create_index("ix_jobs_content_hash", "jobs", ["content_hash"])
    op.create_index("ix_jobs_experience_level", "jobs", ["experience_level"])

    op.create_table(
        "candidate_profiles",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("headline", sa.String(length=200), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=True),
        sa.Column("mime_type", sa.String(length=120), nullable=True),
        sa.Column("years_experience", sa.Float(), nullable=True),
        sa.Column("experience_level", sa.String(length=30), nullable=True),
        sa.Column("target_roles_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("skills_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("experience_bullets_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("links_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", name="uq_candidate_profiles_user_id"),
    )
    op.create_index("ix_candidate_profiles_id", "candidate_profiles", ["id"])
    op.create_index("ix_candidate_profiles_user_id", "candidate_profiles", ["user_id"], unique=True)

    op.create_table(
        "resume_audits",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("profile_id", sa.Integer(), nullable=False),
        sa.Column("overall_score", sa.Integer(), nullable=False),
        sa.Column("strengths_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("red_flags_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("missing_skills_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("quick_fixes_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("provider", sa.String(length=40), nullable=False),
        sa.Column("used_fallback", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("prompt_version", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["profile_id"], ["candidate_profiles.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_resume_audits_id", "resume_audits", ["id"])
    op.create_index("ix_resume_audits_user_id", "resume_audits", ["user_id"])
    op.create_index("ix_resume_audits_profile_id", "resume_audits", ["profile_id"])

    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("trigger", sa.String(length=30), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("inserted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("skipped", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duplicates_by_hash", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("sources_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("errors_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("duration_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_ingestion_runs_id", "ingestion_runs", ["id"])


def downgrade() -> None:
    op.drop_table("ingestion_runs")
    op.drop_table("resume_audits")
    op.drop_table("candidate_profiles")
    op.drop_index("ix_jobs_experience_level", table_name="jobs")
    op.drop_index("ix_jobs_content_hash", table_name="jobs")
    op.drop_column("jobs", "normalized_version")
    op.drop_column("jobs", "nice_to_have_skills_json")
    op.drop_column("jobs", "required_skills_json")
    op.drop_column("jobs", "experience_max_years")
    op.drop_column("jobs", "experience_min_years")
    op.drop_column("jobs", "experience_level")
    op.drop_column("jobs", "content_hash")
