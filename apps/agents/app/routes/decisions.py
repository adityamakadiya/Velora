"""Decision queue endpoints — wired to orchestrator."""

from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

from app.engine.orchestrator import Orchestrator

router = APIRouter()
orchestrator = Orchestrator()


class FeedbackRequest(BaseModel):
    task_id: str
    feedback_type: str  # "approved", "edited", "rejected"
    edited_output: Optional[str] = None
    rejection_reason: Optional[str] = None


@router.get("/{company_id}/pending")
async def get_pending_decisions(company_id: UUID):
    """Get all tasks pending human approval."""
    tasks = orchestrator.get_pending_tasks(str(company_id))
    return {
        "count": len(tasks),
        "decisions": [t.to_dict() for t in tasks],
    }


@router.post("/{company_id}/feedback")
async def submit_feedback(company_id: UUID, request: FeedbackRequest):
    """Submit feedback on an agent output (approve/edit/reject)."""
    result = await orchestrator.process_feedback(
        company_id=company_id,
        task_id=request.task_id,
        feedback_type=request.feedback_type,
        edited_output=request.edited_output,
        rejection_reason=request.rejection_reason,
    )
    return result
