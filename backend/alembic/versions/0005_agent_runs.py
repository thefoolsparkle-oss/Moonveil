"""Persist Director Agent runs, steps and governed tool calls."""
from alembic import op
import sqlalchemy as sa

revision = "0005_agent_runs"
down_revision = "0004_canvas_documents"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table("agent_runs", sa.Column("id", sa.String(36), primary_key=True), sa.Column("project_id", sa.String(36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False), sa.Column("canvas_id", sa.String(36), sa.ForeignKey("canvas_documents.id", ondelete="SET NULL")), sa.Column("status", sa.String(32), nullable=False), sa.Column("user_message", sa.Text(), nullable=False), sa.Column("context_snapshot", sa.JSON(), nullable=False), sa.Column("plan", sa.JSON(), nullable=False), sa.Column("result_summary", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_agent_runs_project_id", "agent_runs", ["project_id"]); op.create_index("ix_agent_runs_canvas_id", "agent_runs", ["canvas_id"]); op.create_index("ix_agent_runs_status", "agent_runs", ["status"])
    op.create_table("agent_steps", sa.Column("id", sa.String(36), primary_key=True), sa.Column("agent_run_id", sa.String(36), sa.ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False), sa.Column("sequence_number", sa.Integer(), nullable=False), sa.Column("kind", sa.String(48), nullable=False), sa.Column("status", sa.String(32), nullable=False), sa.Column("payload", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("agent_run_id", "sequence_number", name="uq_agent_step_sequence"))
    op.create_index("ix_agent_steps_agent_run_id", "agent_steps", ["agent_run_id"])
    op.create_table("tool_calls", sa.Column("id", sa.String(36), primary_key=True), sa.Column("agent_step_id", sa.String(36), sa.ForeignKey("agent_steps.id", ondelete="CASCADE"), nullable=False), sa.Column("tool_name", sa.String(120), nullable=False), sa.Column("input_payload", sa.JSON(), nullable=False), sa.Column("output_payload", sa.JSON(), nullable=False), sa.Column("status", sa.String(32), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_tool_calls_agent_step_id", "tool_calls", ["agent_step_id"])

def downgrade() -> None:
    op.drop_table("tool_calls"); op.drop_table("agent_steps"); op.drop_table("agent_runs")
