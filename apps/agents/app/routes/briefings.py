"""CEO Briefing endpoints."""

from uuid import UUID

from fastapi import APIRouter

router = APIRouter()


@router.get("/{company_id}/today")
async def get_todays_briefing(company_id: UUID):
    """Get today's CEO briefing."""
    return {
        "company_id": str(company_id),
        "briefing": "Your AI team is being configured. Your first briefing will be ready soon.",
        "decisions_pending": 0,
    }


@router.get("/{company_id}/history")
async def get_briefing_history(company_id: UUID, limit: int = 30):
    """Get historical briefings."""
    return {"company_id": str(company_id), "briefings": []}
