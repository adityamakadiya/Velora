"""Company Brain — shared context layer for all agents."""

from uuid import UUID


class CompanyBrain:
    """Manages the shared intelligence layer for a company."""

    def __init__(self, company_id: UUID):
        self.company_id = company_id

    async def get_context(self) -> dict:
        """Get full company context for agent prompts."""
        # TODO: Pull from PostgreSQL + Qdrant
        return {
            "company_name": "",
            "company_description": "",
            "industry": "",
            "voice_tone": "professional",
            "voice_description": "",
            "prohibited_words": "",
            "target_audience": "",
            "goals": "",
        }

    async def query(self, query: str, top_k: int = 5) -> list[dict]:
        """Semantic search against the company's vector memory."""
        # TODO: Implement Qdrant search
        return []

    async def ingest(self, content: str, source: str, metadata: dict = None):
        """Ingest content into vector memory."""
        # TODO: Embed and store in Qdrant
        pass
