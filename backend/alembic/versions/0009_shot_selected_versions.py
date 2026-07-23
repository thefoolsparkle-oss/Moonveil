"""Persist explicit Shot Workbench selected asset versions."""
from alembic import op
import sqlalchemy as sa
revision = "0009_shot_selected_versions"
down_revision = "0008_shot_preparation"
branch_labels = None
depends_on = None
def upgrade() -> None:
    with op.batch_alter_table("shots") as batch: batch.add_column(sa.Column("selected_asset_version_ids", sa.JSON(), nullable=False, server_default="[]"))
def downgrade() -> None:
    with op.batch_alter_table("shots") as batch: batch.drop_column("selected_asset_version_ids")
