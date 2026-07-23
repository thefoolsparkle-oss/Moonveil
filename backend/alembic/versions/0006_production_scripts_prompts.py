"""Add versioned Production Studio scripts and prompt templates."""
from alembic import op
import sqlalchemy as sa

revision = "0006_production_scripts_prompts"
down_revision = "0005_agent_runs"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table("scripts", sa.Column("id", sa.String(36), primary_key=True), sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False), sa.Column("title", sa.String(200), nullable=False), sa.Column("source_format", sa.String(32), nullable=False), sa.Column("current_version_number", sa.Integer(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False)); op.create_index("ix_scripts_project_id", "scripts", ["project_id"])
    op.create_table("script_versions", sa.Column("id", sa.String(36), primary_key=True), sa.Column("script_id", sa.String(36), sa.ForeignKey("scripts.id", ondelete="CASCADE"), nullable=False), sa.Column("version_number", sa.Integer(), nullable=False), sa.Column("content", sa.Text(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("script_id", "version_number", name="uq_script_version_number")); op.create_index("ix_script_versions_script_id", "script_versions", ["script_id"])
    op.create_table("prompt_templates", sa.Column("id", sa.String(36), primary_key=True), sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False), sa.Column("name", sa.String(160), nullable=False), sa.Column("capability", sa.String(64), nullable=False), sa.Column("current_version_number", sa.Integer(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("project_id", "name", name="uq_prompt_template_project_name")); op.create_index("ix_prompt_templates_project_id", "prompt_templates", ["project_id"])
    op.create_table("prompt_versions", sa.Column("id", sa.String(36), primary_key=True), sa.Column("prompt_template_id", sa.String(36), sa.ForeignKey("prompt_templates.id", ondelete="CASCADE"), nullable=False), sa.Column("version_number", sa.Integer(), nullable=False), sa.Column("template", sa.Text(), nullable=False), sa.Column("metadata", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("prompt_template_id", "version_number", name="uq_prompt_version_number")); op.create_index("ix_prompt_versions_prompt_template_id", "prompt_versions", ["prompt_template_id"])

def downgrade() -> None:
    op.drop_table("prompt_versions"); op.drop_table("prompt_templates"); op.drop_table("script_versions"); op.drop_table("scripts")
