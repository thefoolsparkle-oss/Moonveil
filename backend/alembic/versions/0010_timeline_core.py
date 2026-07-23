"""Add non-destructive Timeline, Track, and Clip core."""
from alembic import op
import sqlalchemy as sa
revision = "0010_timeline_core"
down_revision = "0009_shot_selected_versions"
branch_labels = None
depends_on = None
def upgrade() -> None:
    op.create_table("timelines", sa.Column("id", sa.String(36), primary_key=True), sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, unique=True), sa.Column("name", sa.String(160), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False)); op.create_table("timeline_tracks", sa.Column("id", sa.String(36), primary_key=True), sa.Column("timeline_id", sa.String(36), sa.ForeignKey("timelines.id", ondelete="CASCADE"), nullable=False), sa.Column("kind", sa.String(24), nullable=False), sa.Column("position", sa.Integer(), nullable=False), sa.Column("name", sa.String(160), nullable=False), sa.UniqueConstraint("timeline_id", "position", name="uq_timeline_track_position")); op.create_table("timeline_clips", sa.Column("id", sa.String(36), primary_key=True), sa.Column("track_id", sa.String(36), sa.ForeignKey("timeline_tracks.id", ondelete="CASCADE"), nullable=False), sa.Column("asset_version_id", sa.String(36), sa.ForeignKey("asset_versions.id", ondelete="RESTRICT"), nullable=False), sa.Column("position_seconds", sa.Float(), nullable=False), sa.Column("in_seconds", sa.Float(), nullable=False), sa.Column("out_seconds", sa.Float()))
def downgrade() -> None: op.drop_table("timeline_clips"); op.drop_table("timeline_tracks"); op.drop_table("timelines")
