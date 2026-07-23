"""Persist export artifacts and the runtime snapshot used to create them."""
from alembic import op
import sqlalchemy as sa

revision = "0012_export_artifacts"
down_revision = "0011_export_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # SQLite cannot append a foreign key with ALTER TABLE. Batch mode keeps this
    # migration portable while preserving the existing export rows.
    with op.batch_alter_table("export_jobs") as batch:
        batch.add_column(sa.Column("output_asset_version_id", sa.String(36), sa.ForeignKey("asset_versions.id", name="fk_export_jobs_output_asset_version", ondelete="SET NULL")))
        batch.add_column(sa.Column("runtime_snapshot", sa.JSON(), nullable=False, server_default=sa.text("'{}'")))


def downgrade() -> None:
    with op.batch_alter_table("export_jobs") as batch:
        batch.drop_column("runtime_snapshot")
        batch.drop_column("output_asset_version_id")
