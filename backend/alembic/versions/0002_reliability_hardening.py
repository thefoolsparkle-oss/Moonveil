"""Add Phase 2.5 concurrency and precision safeguards.

Revision ID: 0002_reliability_hardening
Revises: 0001_initial_core
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_reliability_hardening"
down_revision = "0001_initial_core"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("assets") as batch:
        batch.add_column(sa.Column("next_version_number", sa.Integer(), nullable=False, server_default="0"))
    with op.batch_alter_table("generation_jobs") as batch:
        batch.add_column(sa.Column("request_fingerprint", sa.String(64), nullable=False, server_default=""))
        batch.alter_column("estimated_cost", existing_type=sa.Float(), type_=sa.Numeric(12, 4))
        batch.alter_column("actual_cost", existing_type=sa.Float(), type_=sa.Numeric(12, 4))
        batch.create_check_constraint("ck_job_progress_range", "progress >= 0 AND progress <= 100")
    with op.batch_alter_table("cost_records") as batch:
        batch.alter_column("estimated_cost", existing_type=sa.Float(), type_=sa.Numeric(12, 4))
        batch.alter_column("actual_cost", existing_type=sa.Float(), type_=sa.Numeric(12, 4))
    with op.batch_alter_table("asset_relations") as batch:
        batch.create_unique_constraint(
            "uq_asset_relation_semantic",
            ["project_id", "source_asset_version_id", "target_asset_version_id", "relation_type", "role"],
        )
    if op.get_bind().dialect.name in {"sqlite", "postgresql"}:
        op.create_index(
            "uq_character_default_look",
            "character_looks",
            ["character_id"],
            unique=True,
            sqlite_where=sa.text("is_default = 1"),
            postgresql_where=sa.text("is_default"),
        )


def downgrade() -> None:
    if op.get_bind().dialect.name in {"sqlite", "postgresql"}:
        op.drop_index("uq_character_default_look", table_name="character_looks")
    with op.batch_alter_table("asset_relations") as batch:
        batch.drop_constraint("uq_asset_relation_semantic", type_="unique")
    with op.batch_alter_table("cost_records") as batch:
        batch.alter_column("actual_cost", existing_type=sa.Numeric(12, 4), type_=sa.Float())
        batch.alter_column("estimated_cost", existing_type=sa.Numeric(12, 4), type_=sa.Float())
    with op.batch_alter_table("generation_jobs") as batch:
        batch.drop_constraint("ck_job_progress_range", type_="check")
        batch.alter_column("actual_cost", existing_type=sa.Numeric(12, 4), type_=sa.Float())
        batch.alter_column("estimated_cost", existing_type=sa.Numeric(12, 4), type_=sa.Float())
        batch.drop_column("request_fingerprint")
    with op.batch_alter_table("assets") as batch:
        batch.drop_column("next_version_number")
