from __future__ import annotations

from sqlalchemy.orm import Session

from app.application.canvas import canvas_context
from app.application.services import DomainRuleError, get_or_404
from app.application.skills import default_skill_registry
from app.infrastructure.models import AgentRun, AgentStep, CanvasDocument, Project, ToolCall


def create_plan(session: Session, project_id: str, canvas_id: str | None, selected_node_ids: list[str], user_message: str) -> AgentRun:
    get_or_404(session, Project, project_id)
    context = {"project_id": project_id, "selection": [], "connected_nodes": [], "relations": []}
    if canvas_id:
        canvas = get_or_404(session, CanvasDocument, canvas_id)
        if canvas.project_id != project_id:
            raise DomainRuleError("Canvas must belong to the Director project")
        context = canvas_context(session, canvas_id, selected_node_ids)
    registry = default_skill_registry()
    skill = registry.choose(user_message)
    tool_name = "create_generation_job" if skill.name == "generate_image" else "create_continuity_report" if skill.domain == "continuity" else "create_agent_plan"
    registry.authorize_tool(skill.name, tool_name)
    intent = "generate" if tool_name == "create_generation_job" else "review"
    plan = {"intent": intent, "required_skills": [skill.name], "required_tools": [tool_name], "required_capabilities": list(skill.required_capabilities), "confirmation_policy": skill.confirmation_policy, "estimated_cost_policy": skill.estimated_cost_policy, "requires_confirmation": skill.confirmation_policy != "never", "steps": [{"kind": "resolve_context", "status": "completed"}, {"kind": "propose_generation" if intent == "generate" else "review_context", "status": "planned"}]}
    run = AgentRun(project_id=project_id, canvas_id=canvas_id, status="awaiting_confirmation" if plan["requires_confirmation"] else "planned", user_message=user_message, context_snapshot=context, plan=plan)
    session.add(run); session.flush()
    for index, step in enumerate(plan["steps"], start=1):
        record = AgentStep(agent_run_id=run.id, sequence_number=index, kind=step["kind"], status=step["status"], payload={"context_reference": bool(canvas_id)})
        session.add(record); session.flush()
        session.add(ToolCall(agent_step_id=record.id, tool_name="resolve_canvas_context" if index == 1 else tool_name, input_payload={"selected_node_ids": selected_node_ids, "skill": skill.name}, output_payload={}, status=step["status"]))
    return run
