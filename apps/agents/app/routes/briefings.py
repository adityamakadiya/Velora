"""CEO Briefing endpoints — wired to orchestrator."""

from uuid import UUID

from fastapi import APIRouter

from app.engine.orchestrator import Orchestrator

router = APIRouter()
orchestrator = Orchestrator()


@router.get("/{company_id}/today")
async def get_todays_briefing(company_id: UUID):
    """Generate and return today's CEO briefing."""
    briefing = await orchestrator.generate_briefing(company_id)
    return briefing


@router.get("/{company_id}/stats")
async def get_agent_stats(company_id: UUID):
    """Get task statistics for a company."""
    counts = orchestrator.task_store.count(str(company_id))
    calibration = orchestrator.calibrator.get_stats()
    return {
        "company_id": str(company_id),
        "task_counts": counts,
        "calibration": calibration,
    }
