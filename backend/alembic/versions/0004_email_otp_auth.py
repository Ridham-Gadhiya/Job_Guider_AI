"""Add Email OTP fields to users table (is_email_verified, nullable password).

Revision ID: 0004_email_otp_auth
Revises: 0003_job_action_plans
Create Date: 2026-12-26
"""
from alembic import op
import sqlalchemy as sa


revision = "0004_email_otp_auth"
down_revision = "0003_job_action_plans"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column("is_email_verified", sa.Boolean(), nullable=False, server_default=sa.text("0"))
        )
        batch_op.alter_column("password", existing_type=sa.String(length=255), nullable=True)

    # Backfill existing seeded/legacy users so password login continues working seamlessly
    op.execute(sa.text("UPDATE users SET is_email_verified = 1"))


def downgrade() -> None:
    op.execute(sa.text("UPDATE users SET password = '' WHERE password IS NULL"))
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column("password", existing_type=sa.String(length=255), nullable=False)
        batch_op.drop_column("is_email_verified")
