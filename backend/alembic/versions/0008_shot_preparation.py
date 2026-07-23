"""Add structured Shot Preparation fields."""
from alembic import op
import sqlalchemy as sa
revision = "0008_shot_preparation"
down_revision = "0007_script_asset_candidates"
branch_labels = None
depends_on = None
def upgrade() -> None:
    with op.batch_alter_table("shots") as batch:
        for name, type_ in [("summary", sa.Text()), ("dialogue", sa.Text()), ("action", sa.Text()), ("camera", sa.String(200)), ("movement", sa.String(200)), ("start_state", sa.Text()), ("end_state", sa.Text()), ("character_ids", sa.JSON()), ("character_look_ids", sa.JSON()), ("prop_ids", sa.JSON())]: batch.add_column(sa.Column(name, type_, nullable=False, server_default="[]" if name.endswith("ids") else ""))
        batch.add_column(sa.Column("scene_id", sa.String(36))); batch.create_foreign_key("fk_shots_scene", "scenes", ["scene_id"], ["id"], ondelete="SET NULL")
def downgrade() -> None:
    with op.batch_alter_table("shots") as batch:
        batch.drop_constraint("fk_shots_scene", type_="foreignkey")
        for name in ["prop_ids", "scene_id", "character_look_ids", "character_ids", "end_state", "start_state", "movement", "camera", "action", "dialogue", "summary"]: batch.drop_column(name)
