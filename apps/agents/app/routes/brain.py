"""Company Brain endpoints."""

from uuid import UUID

from fastapi import APIRouter

router = APIRouter()


@router.post("/companies")
async def create_company(data: dict):
    """Create a new company and initialize its brain."""
    # TODO: Implement
    return {"message": "Company creation coming soon", "data": data}


@router.get("/companies/{company_id}")
async def get_company(company_id: UUID):
    """Get company brain data."""
    return {"company_id": str(company_id), "status": "not_implemented"}


@router.post("/companies/{company_id}/ingest")
async def ingest_document(company_id: UUID, data: dict):
    """Ingest a document into the company's vector memory."""
    return {"company_id": str(company_id), "status": "ingested"}


@router.post("/companies/{company_id}/query")
async def query_brain(company_id: UUID, query: dict):
    """Query the company brain with semantic search."""
    return {"company_id": str(company_id), "results": []}
