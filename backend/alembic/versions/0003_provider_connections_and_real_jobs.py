"""Add provider connections and real-provider job audit fields.

Revision ID: 0003_provider_connections_and_real_jobs
Revises: 0002_reliability_hardening
"""

from alembic import op
import sqlalchemy as sa


revision = "0003_provider_connections_and_real_jobs"
down_revision = "0002_reliability_hardening"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # SQLite batch alters replace tables. Existing job rows reference models, so
    # disable enforcement only for that DDL window and restore it afterwards.
    if op.get_bind().dialect.name == "sqlite":
        op.execute("PRAGMA foreign_keys=OFF")
    if not sa.inspect(op.get_bind()).has_table("provider_connections"):
        op.create_table(
            "provider_connections",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("provider_definition_id", sa.String(80), sa.ForeignKey("provider_definitions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("base_url", sa.String(500), nullable=False),
        sa.Column("region", sa.String(80), nullable=False),
        sa.Column("secret_ref", sa.String(200), unique=True),
        sa.Column("configuration", sa.JSON(), nullable=False),
        sa.Column("last_tested_at", sa.DateTime(timezone=True)),
        sa.Column("last_test_status", sa.String(48), nullable=False),
        sa.Column("last_error_code", sa.String(80)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
    existing_indexes = {item["name"] for item in sa.inspect(op.get_bind()).get_indexes("provider_connections")}
    if "ix_provider_connections_provider_definition_id" not in existing_indexes:
        op.create_index("ix_provider_connections_provider_definition_id", "provider_connections", ["provider_definition_id"])
    if "ix_provider_connections_status" not in existing_indexes:
        op.create_index("ix_provider_connections_status", "provider_connections", ["status"])
    with op.batch_alter_table("model_definitions") as batch:
        batch.add_column(sa.Column("provider_connection_id", sa.String(36)))
        batch.add_column(sa.Column("provider_model_id", sa.String(200)))
        batch.add_column(sa.Column("provider_endpoint_id", sa.String(200)))
        batch.add_column(sa.Column("parameter_schema", sa.JSON(), nullable=False, server_default="{}"))
        batch.add_column(sa.Column("pricing_definition", sa.JSON(), nullable=False, server_default="{}"))
        batch.create_foreign_key("fk_models_provider_connection", "provider_connections", ["provider_connection_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_model_definitions_provider_connection_id", "model_definitions", ["provider_connection_id"])
    with op.batch_alter_table("generation_jobs") as batch:
        batch.alter_column("estimated_cost", existing_type=sa.Numeric(12, 4), nullable=True)
        batch.add_column(sa.Column("provider_connection_id", sa.String(36)))
        batch.add_column(sa.Column("provider_request_id", sa.String(160)))
        batch.add_column(sa.Column("provider_status", sa.String(80)))
        batch.add_column(sa.Column("last_polled_at", sa.DateTime(timezone=True)))
        batch.add_column(sa.Column("cancellation_requested_at", sa.DateTime(timezone=True)))
        batch.add_column(sa.Column("cost_estimate_status", sa.String(32), nullable=False, server_default="known"))
        batch.add_column(sa.Column("requires_confirmation", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column("pricing_snapshot", sa.JSON(), nullable=False, server_default="{}"))
        batch.add_column(sa.Column("confirmation_token_hash", sa.String(64)))
        batch.add_column(sa.Column("confirmation_expires_at", sa.DateTime(timezone=True)))
        batch.add_column(sa.Column("submission_unknown", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.create_foreign_key("fk_jobs_provider_connection", "provider_connections", ["provider_connection_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_generation_jobs_provider_connection_id", "generation_jobs", ["provider_connection_id"])
    op.create_index("ix_generation_jobs_provider_request_id", "generation_jobs", ["provider_request_id"])
    if op.get_bind().dialect.name == "sqlite":
        op.execute("PRAGMA foreign_keys=ON")


def downgrade() -> None:
    if op.get_bind().dialect.name == "sqlite":
        op.execute("PRAGMA foreign_keys=OFF")
    op.drop_index("ix_generation_jobs_provider_request_id", table_name="generation_jobs")
    op.drop_index("ix_generation_jobs_provider_connection_id", table_name="generation_jobs")
    with op.batch_alter_table("generation_jobs") as batch:
        batch.drop_constraint("fk_jobs_provider_connection", type_="foreignkey")
        for column in ["submission_unknown", "confirmation_expires_at", "confirmation_token_hash", "pricing_snapshot", "requires_confirmation", "cost_estimate_status", "cancellation_requested_at", "last_polled_at", "provider_status", "provider_request_id", "provider_connection_id"]:
            batch.drop_column(column)
        batch.alter_column("estimated_cost", existing_type=sa.Numeric(12, 4), nullable=False)
    op.drop_index("ix_model_definitions_provider_connection_id", table_name="model_definitions")
    with op.batch_alter_table("model_definitions") as batch:
        batch.drop_constraint("fk_models_provider_connection", type_="foreignkey")
        for column in ["pricing_definition", "parameter_schema", "provider_endpoint_id", "provider_model_id", "provider_connection_id"]:
            batch.drop_column(column)
    op.drop_table("provider_connections")
    if op.get_bind().dialect.name == "sqlite":
        op.execute("PRAGMA foreign_keys=ON")
