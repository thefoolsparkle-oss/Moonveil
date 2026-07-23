from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.canvas import canvas_context
from app.application.services import DomainRuleError, get_or_404, transition_job
from app.application.skills import default_skill_registry
from app.infrastructure.models import AgentRun, AgentStep, CanvasDocument, GenerationJob, Project, ToolCall


AGENT_RUN_TRANSITIONS = {
    "planning": {"awaiting_confirmation", "executing", "failed", "cancelled"},
    "awaiting_confirmation": {"executing", "cancelled"},
    "executing": {"reviewing", "failed", "cancelled"},
    "reviewing": {"succeeded", "failed", "cancelled"},
    "failed": {"planning"},
    "cancelled": {"planning"},
    "succeeded": set(),
}


def transition_run(run: AgentRun, target: str, summary: str | None = None) -> AgentRun:
    if target not in AGENT_RUN_TRANSITIONS.get(run.status, set()):
        raise DomainRuleError(f"illegal AgentRun transition: {run.status} -> {target}")
    plan = dict(run.plan)
    history = list(plan.get("state_history", []))
    history.append({"status": target, "at": datetime.now(timezone.utc).isoformat()})
    plan["state_history"] = history
    run.status, run.plan = target, plan
    if summary is not None:
        run.result_summary = summary
    return run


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
    plan = {"intent": intent, "required_skills": [skill.name], "required_tools": [tool_name], "required_capabilities": list(skill.required_capabilities), "confirmation_policy": skill.confirmation_policy, "estimated_cost_policy": skill.estimated_cost_policy, "requires_confirmation": skill.confirmation_policy != "never", "state_history": [{"status": "planning", "at": datetime.now(timezone.utc).isoformat()}], "steps": [{"kind": "resolve_context", "status": "completed"}, {"kind": "propose_generation" if intent == "generate" else "review_context", "status": "planned"}]}
    run = AgentRun(project_id=project_id, canvas_id=canvas_id, status="planning", user_message=user_message, context_snapshot=context, plan=plan)
    session.add(run); session.flush()
    for index, step in enumerate(plan["steps"], start=1):
        record = AgentStep(agent_run_id=run.id, sequence_number=index, kind=step["kind"], status=step["status"], payload={"context_reference": bool(canvas_id)})
        session.add(record); session.flush()
        session.add(ToolCall(agent_step_id=record.id, tool_name="resolve_canvas_context" if index == 1 else tool_name, input_payload={"selected_node_ids": selected_node_ids, "skill": skill.name}, output_payload={}, status=step["status"]))
    transition_run(run, "awaiting_confirmation" if plan["requires_confirmation"] else "executing")
    return run


def generation_job_ids(session: Session, run: AgentRun) -> list[str]:
    step_ids = session.scalars(select(AgentStep.id).where(AgentStep.agent_run_id == run.id)).all()
    calls = session.scalars(select(ToolCall).where(ToolCall.agent_step_id.in_(step_ids))).all() if step_ids else []
    return [str(call.output_payload["generation_job_id"]) for call in calls if call.tool_name == "create_generation_job" and call.output_payload.get("generation_job_id")]


def review_run(session: Session, run: AgentRun) -> AgentRun:
    if run.status not in {"executing", "reviewing"}:
        raise DomainRuleError("Director run is not ready for review")
    job_ids = generation_job_ids(session, run)
    if not job_ids:
        transition_run(run, "reviewing", "No generation job was created for this run.")
        transition_run(run, "succeeded", "Director review completed without generation output.")
        return run
    jobs = session.scalars(select(GenerationJob).where(GenerationJob.id.in_(job_ids))).all()
    by_id = {job.id: job for job in jobs}
    if len(by_id) != len(job_ids) or any(job.project_id != run.project_id for job in jobs):
        transition_run(run, "failed", "Director review could not resolve all generation jobs.")
        return run
    if any(job.status in {"failed", "expired"} for job in jobs):
        transition_run(run, "failed", "One or more generation jobs failed; retry the Director run or retake the result.")
        return run
    if any(job.status == "cancelled" for job in jobs):
        transition_run(run, "cancelled", "One or more generation jobs were cancelled.")
        return run
    if any(job.status != "succeeded" for job in jobs):
        run.result_summary = "Generation is still in progress. Review again after all jobs reach a terminal state."
        return run
    if run.status == "executing":
        transition_run(run, "reviewing")
    review_step = session.scalar(select(AgentStep).where(AgentStep.agent_run_id == run.id, AgentStep.kind == "review_generation"))
    if not review_step:
        sequence = max(session.scalars(select(AgentStep.sequence_number).where(AgentStep.agent_run_id == run.id)).all(), default=0) + 1
        review_step = AgentStep(agent_run_id=run.id, sequence_number=sequence, kind="review_generation", status="succeeded", payload={"job_ids": job_ids})
        session.add(review_step); session.flush()
        session.add(ToolCall(agent_step_id=review_step.id, tool_name="review_generation_results", input_payload={"generation_job_ids": job_ids}, output_payload={"statuses": {job.id: job.status for job in jobs}}, status="succeeded"))
    transition_run(run, "succeeded", f"Director review succeeded for {len(jobs)} generation job(s).")
    return run


def cancel_run(session: Session, run: AgentRun) -> AgentRun:
    if run.status == "cancelled":
        return run
    if run.status not in {"planning", "awaiting_confirmation", "executing", "reviewing"}:
        raise DomainRuleError("Director run is already terminal")
    for job_id in generation_job_ids(session, run):
        job = session.get(GenerationJob, job_id)
        if job and job.status in {"draft", "queued", "submitting", "submitted", "running", "recovering"}:
            transition_job(session, job, "cancelled")
    transition_run(run, "cancelled", "Director run cancelled by the user.")
    return run


def retry_run(session: Session, run: AgentRun) -> AgentRun:
    if run.status not in {"failed", "cancelled"}:
        raise DomainRuleError("Only failed or cancelled Director runs can be retried")
    selection = [item.get("id") for item in run.context_snapshot.get("selection", []) if item.get("id")]
    retry = create_plan(session, run.project_id, run.canvas_id, selection, run.user_message)
    plan = dict(retry.plan)
    plan["retry_of_run_id"] = run.id
    retry.plan = plan
    return retry
