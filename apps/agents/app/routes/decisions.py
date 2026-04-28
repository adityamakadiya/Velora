"""Decision queue endpoints."""

from uuid import UUID

from fastapi import APIRouter

from app.models.schemas import DecisionRequest

router = APIRouter()


@router.get("/{company_id}/pending")
async def get_pending_decisions(company_id: UUID):
    """Get all pending decisions for a company."""
    return {"company_id": str(company_id), "decisions": []}


@router.post("/{company_id}/decide")
async def make_decision(company_id: UUID, request: DecisionRequest):
    """Approve, reject, or edit a pending decision."""
    return {
        "decision_id": str(request.decision_id),
        "action": request.action,
        "status": "processed",
    }
