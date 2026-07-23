"""Add visual Canvas documents and immutable snapshots."""

from alembic import op
import sqlalchemy as sa


revision = "0004_canvas_documents"
down_revision = "0003_provider_connections_and_real_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "canvas_documents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("document", sa.JSON(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_canvas_documents_project_id", "canvas_documents", ["project_id"])
    op.create_table(
        "canvas_snapshots",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("canvas_id", sa.String(36), sa.ForeignKey("canvas_documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(160), nullable=False),
        sa.Column("document", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("canvas_id", "revision", name="uq_canvas_snapshot_revision"),
    )
    op.create_index("ix_canvas_snapshots_canvas_id", "canvas_snapshots", ["canvas_id"])


def downgrade() -> None:
    op.drop_table("canvas_snapshots")
    op.drop_table("canvas_documents")
