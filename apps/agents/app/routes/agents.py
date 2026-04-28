"""Agent task endpoints."""

from uuid import UUID

from fastapi import APIRouter

from app.models.schemas import AgentTask

router = APIRouter()


@router.post("/tasks")
async def create_task(task: AgentTask):
    """Queue a new task for an agent."""
    return {
        "message": "Task queued",
        "agent_type": task.agent_type,
        "task_type": task.task_type,
    }


@router.get("/tasks/{company_id}")
async def list_tasks(company_id: UUID, status: str | None = None):
    """List agent tasks for a company."""
    return {"company_id": str(company_id), "tasks": []}


@router.get("/tasks/{company_id}/{task_id}")
async def get_task(company_id: UUID, task_id: UUID):
    """Get a specific task and its output."""
    return {"task_id": str(task_id), "status": "not_implemented"}
