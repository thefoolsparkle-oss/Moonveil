"""Persist advisory continuity reports and their immutable review inputs."""
from alembic import op
import sqlalchemy as sa

revision = "0013_continuity_reports"
down_revision = "0012_export_artifacts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "continuity_reports",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("shot_id", sa.String(36), sa.ForeignKey("shots.id", ondelete="CASCADE"), nullable=False),
        sa.Column("report", sa.JSON(), nullable=False),
        sa.Column("context_snapshot", sa.JSON(), nullable=False),
        sa.Column("review_status", sa.String(24), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_continuity_reports_project_id", "continuity_reports", ["project_id"])
    op.create_index("ix_continuity_reports_shot_id", "continuity_reports", ["shot_id"])
    op.create_index("ix_continuity_reports_review_status", "continuity_reports", ["review_status"])


def downgrade() -> None:
    op.drop_index("ix_continuity_reports_review_status", table_name="continuity_reports")
    op.drop_index("ix_continuity_reports_shot_id", table_name="continuity_reports")
    op.drop_index("ix_continuity_reports_project_id", table_name="continuity_reports")
    op.drop_table("continuity_reports")
