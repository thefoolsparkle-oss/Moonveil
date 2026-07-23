"""Add durable Timeline export job state."""
from alembic import op
import sqlalchemy as sa
revision = "0011_export_jobs"
down_revision = "0010_timeline_core"
branch_labels = None
depends_on = None
def upgrade() -> None:
    op.create_table("export_jobs", sa.Column("id", sa.String(36), primary_key=True), sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False), sa.Column("timeline_id", sa.String(36), sa.ForeignKey("timelines.id", ondelete="RESTRICT"), nullable=False), sa.Column("status", sa.String(24), nullable=False), sa.Column("output_format", sa.String(24), nullable=False), sa.Column("progress", sa.Integer(), nullable=False), sa.Column("error_message", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False))
def downgrade() -> None: op.drop_table("export_jobs")
