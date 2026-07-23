"""Add persisted deterministic script asset candidates."""
from alembic import op
import sqlalchemy as sa
revision = "0007_script_asset_candidates"
down_revision = "0006_production_scripts_prompts"
branch_labels = None
depends_on = None
def upgrade() -> None:
    op.create_table("script_asset_candidates", sa.Column("id", sa.String(36), primary_key=True), sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False), sa.Column("script_version_id", sa.String(36), sa.ForeignKey("script_versions.id", ondelete="CASCADE"), nullable=False), sa.Column("kind", sa.String(24), nullable=False), sa.Column("name", sa.String(200), nullable=False), sa.Column("description", sa.Text(), nullable=False), sa.Column("status", sa.String(24), nullable=False), sa.Column("entity_id", sa.String(36)), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("script_version_id", "kind", "name", name="uq_script_candidate")); op.create_index("ix_script_asset_candidates_project_id", "script_asset_candidates", ["project_id"]); op.create_index("ix_script_asset_candidates_script_version_id", "script_asset_candidates", ["script_version_id"]); op.create_index("ix_script_asset_candidates_status", "script_asset_candidates", ["status"])
def downgrade() -> None: op.drop_table("script_asset_candidates")
