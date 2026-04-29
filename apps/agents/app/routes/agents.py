"""Agent task endpoints — wired to orchestrator."""

from uuid import UUID

from fastapi import APIRouter

from app.engine.orchestrator import Orchestrator
from app.models.schemas import AgentTask

router = APIRouter()
orchestrator = Orchestrator()


@router.post("/tasks")
async def create_task(task: AgentTask):
    """Execute a task through the full pipeline."""
    result = await orchestrator.execute_task(
        company_id=task.company_id,
        agent_type=task.agent_type,
        task_type=task.task_type,
        input_data=task.input_data,
    )
    return result.to_dict()


@router.get("/tasks/{company_id}")
async def list_tasks(company_id: UUID, status: str | None = None):
    """List agent tasks for a company."""
    tasks = orchestrator.task_store.get_by_company(str(company_id))
    if status:
        tasks = [t for t in tasks if t.status == status]
    return {"tasks": [t.to_dict() for t in tasks]}


@router.get("/tasks/{company_id}/pending")
async def list_pending_tasks(company_id: UUID):
    """List tasks pending human approval."""
    tasks = orchestrator.get_pending_tasks(str(company_id))
    return {"tasks": [t.to_dict() for t in tasks]}


@router.get("/task/{task_id}")
async def get_task(task_id: str):
    """Get a specific task."""
    task = orchestrator.get_task(task_id)
    if not task:
        return {"error": "Task not found"}
    return task.to_dict()
