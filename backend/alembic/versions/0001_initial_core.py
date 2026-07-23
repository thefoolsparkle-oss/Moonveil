"""Initial Moonveil core schema.

This revision deliberately declares its schema explicitly.  It must remain a
historical snapshot and must never import the live SQLAlchemy model metadata.
"""

from alembic import op
import sqlalchemy as sa


revision = "0001_initial_core"
down_revision = None
branch_labels = None
depends_on = None


def timestamp_columns() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "projects", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False), *timestamp_columns(),
    )
    op.create_table(
        "provider_definitions", sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("display_name", sa.String(160), nullable=False),
        sa.Column("provider_type", sa.String(48), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False), *timestamp_columns(),
    )
    op.create_table(
        "characters", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False), sa.Column("description", sa.Text(), nullable=False),
        sa.Column("locked_traits", sa.JSON(), nullable=False), sa.Column("allowed_variations", sa.JSON(), nullable=False),
        sa.Column("forbidden_changes", sa.JSON(), nullable=False), *timestamp_columns(),
    )
    op.create_index("ix_characters_project_id", "characters", ["project_id"])
    op.create_table(
        "character_looks", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("character_id", sa.String(36), sa.ForeignKey("characters.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False), sa.Column("description", sa.Text(), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False), *timestamp_columns(),
    )
    op.create_index("ix_character_looks_character_id", "character_looks", ["character_id"])
    for table_name, extra_columns in [
        ("scenes", [sa.Column("environment", sa.String(200), nullable=False), sa.Column("time_of_day", sa.String(80), nullable=False), sa.Column("weather", sa.String(80), nullable=False), sa.Column("lighting", sa.String(160), nullable=False)]),
        ("props", []),
    ]:
        op.create_table(
            table_name, sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(200), nullable=False), sa.Column("description", sa.Text(), nullable=False),
            *extra_columns, *timestamp_columns(),
        )
        op.create_index(f"ix_{table_name}_project_id", table_name, ["project_id"])
    op.create_table(
        "shots", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sequence_number", sa.Integer(), nullable=False), sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False), sa.Column("duration_seconds", sa.Float(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("previous_shot_id", sa.String(36), sa.ForeignKey("shots.id", ondelete="SET NULL")),
        sa.UniqueConstraint("project_id", "sequence_number", name="uq_shot_project_sequence"), *timestamp_columns(),
    )
    op.create_index("ix_shots_project_id", "shots", ["project_id"])
    op.create_table(
        "assets", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("asset_type", sa.String(32), nullable=False), sa.Column("name", sa.String(240), nullable=False),
        sa.Column("status", sa.String(32), nullable=False), *timestamp_columns(),
    )
    op.create_index("ix_assets_project_id", "assets", ["project_id"])
    op.create_table(
        "asset_versions", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("asset_id", sa.String(36), sa.ForeignKey("assets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False), sa.Column("storage_uri", sa.String(500), nullable=False, unique=True),
        sa.Column("mime_type", sa.String(120), nullable=False), sa.Column("width", sa.Integer()), sa.Column("height", sa.Integer()),
        sa.Column("duration_seconds", sa.Float()), sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("checksum", sa.String(64), nullable=False), sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("asset_id", "version_number", name="uq_asset_version_number"),
    )
    op.create_index("ix_asset_versions_asset_id", "asset_versions", ["asset_id"])
    op.create_table(
        "asset_relations", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_asset_version_id", sa.String(36), sa.ForeignKey("asset_versions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_asset_version_id", sa.String(36), sa.ForeignKey("asset_versions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("relation_type", sa.String(64), nullable=False), sa.Column("role", sa.String(80), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_asset_relations_project_id", "asset_relations", ["project_id"])
    op.create_table(
        "model_definitions", sa.Column("id", sa.String(120), primary_key=True),
        sa.Column("provider_id", sa.String(80), sa.ForeignKey("provider_definitions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("display_name", sa.String(160), nullable=False), sa.Column("capabilities", sa.JSON(), nullable=False),
        sa.Column("input_roles", sa.JSON(), nullable=False), sa.Column("supported_ratios", sa.JSON(), nullable=False),
        sa.Column("supported_durations", sa.JSON(), nullable=False), sa.Column("supported_resolutions", sa.JSON(), nullable=False),
        sa.Column("max_reference_images", sa.Integer(), nullable=False), sa.Column("supports_seed", sa.Boolean(), nullable=False),
        sa.Column("supports_negative_prompt", sa.Boolean(), nullable=False), sa.Column("supports_start_frame", sa.Boolean(), nullable=False),
        sa.Column("supports_end_frame", sa.Boolean(), nullable=False), sa.Column("supports_audio", sa.Boolean(), nullable=False),
        sa.Column("submit_mode", sa.String(32), nullable=False), sa.Column("status_mode", sa.String(32), nullable=False),
        sa.Column("cancel_supported", sa.Boolean(), nullable=False), sa.Column("enabled", sa.Boolean(), nullable=False), *timestamp_columns(),
    )
    op.create_index("ix_model_definitions_provider_id", "model_definitions", ["provider_id"])
    op.create_table(
        "generation_jobs", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("shot_id", sa.String(36), sa.ForeignKey("shots.id", ondelete="SET NULL")),
        sa.Column("provider_id", sa.String(80), sa.ForeignKey("provider_definitions.id"), nullable=False),
        sa.Column("model_id", sa.String(120), sa.ForeignKey("model_definitions.id"), nullable=False),
        sa.Column("capability", sa.String(64), nullable=False), sa.Column("status", sa.String(32), nullable=False),
        sa.Column("idempotency_key", sa.String(180), nullable=False, unique=True), sa.Column("provider_task_id", sa.String(160), unique=True),
        sa.Column("input_snapshot", sa.JSON(), nullable=False), sa.Column("parameter_snapshot", sa.JSON(), nullable=False),
        sa.Column("estimated_cost", sa.Float(), nullable=False), sa.Column("actual_cost", sa.Float()),
        sa.Column("progress", sa.Integer(), nullable=False), sa.Column("error_code", sa.String(80)), sa.Column("error_message", sa.Text()),
        sa.Column("attempt_count", sa.Integer(), nullable=False), sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)), *timestamp_columns(),
    )
    op.create_index("ix_generation_jobs_project_id", "generation_jobs", ["project_id"])
    op.create_index("ix_generation_jobs_shot_id", "generation_jobs", ["shot_id"])
    op.create_index("ix_generation_jobs_status", "generation_jobs", ["status"])
    op.create_index("ix_generation_jobs_idempotency_key", "generation_jobs", ["idempotency_key"], unique=True)
    op.create_index("ix_generation_jobs_provider_task_id", "generation_jobs", ["provider_task_id"], unique=True)
    op.create_index("ix_jobs_project_status_created", "generation_jobs", ["project_id", "status", "created_at"])
    op.create_table(
        "generation_results", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("job_id", sa.String(36), sa.ForeignKey("generation_jobs.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("shot_id", sa.String(36), sa.ForeignKey("shots.id", ondelete="SET NULL")),
        sa.Column("output_asset_version_id", sa.String(36), sa.ForeignKey("asset_versions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("provider", sa.String(80), nullable=False), sa.Column("model", sa.String(120), nullable=False),
        sa.Column("input_snapshot", sa.JSON(), nullable=False), sa.Column("parameter_snapshot", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_generation_results_project_id", "generation_results", ["project_id"])
    op.create_table(
        "cost_records", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_id", sa.String(36), sa.ForeignKey("generation_jobs.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("estimated_cost", sa.Float(), nullable=False), sa.Column("actual_cost", sa.Float(), nullable=False),
        sa.Column("currency", sa.String(8), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_cost_records_project_id", "cost_records", ["project_id"])


def downgrade() -> None:
    for table_name in [
        "cost_records", "generation_results", "generation_jobs", "model_definitions", "asset_relations",
        "asset_versions", "assets", "shots", "props", "scenes", "character_looks", "characters",
        "provider_definitions", "projects",
    ]:
        op.drop_table(table_name)
