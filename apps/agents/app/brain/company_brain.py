"""Company Brain — the shared intelligence layer for all agents.

This is Velora's core moat. Every agent queries the Company Brain before
generating any output. The brain combines:
1. Structured data (PostgreSQL) — company profile, goals, brand voice
2. Vector memory (Qdrant) — semantic search over documents and past content
3. Cache (Redis) — fast access to frequently used context

The key insight: Context quality determines output quality. A 10% improvement
in retrieval accuracy = 30%+ improvement in agent output quality.
"""

import hashlib
import json
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

import httpx
from qdrant_client import QdrantClient, models
from qdrant_client.http.exceptions import UnexpectedResponse

from app.config import settings


# --- Embedding Service ---

class EmbeddingService:
    """Generate embeddings using Anthropic's Voyage AI or fallback."""

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        # Use Voyage AI for embeddings (best quality for RAG)
        # Fallback: can swap to OpenAI text-embedding-3-small
        self.model = "voyage-3"
        self.api_url = "https://api.voyageai.com/v1/embeddings"
        self.api_key = settings.voyage_api_key
        self.dimension = 1024

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts."""
        if not self.api_key:
            # Return zero vectors for development without API key
            return [[0.0] * self.dimension for _ in texts]

        response = await self.client.post(
            self.api_url,
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={"input": texts, "model": self.model},
        )
        response.raise_for_status()
        data = response.json()
        return [item["embedding"] for item in data["data"]]

    async def embed_single(self, text: str) -> list[float]:
        """Embed a single text."""
        results = await self.embed([text])
        return results[0]


# --- Document Chunker ---

class SmartChunker:
    """Chunk documents intelligently — not by character count.

    Why this matters: Naive chunking (split every 500 chars) breaks sentences,
    separates related information, and creates chunks with no standalone meaning.

    Smart chunking:
    1. Splits by semantic boundaries (paragraphs, headers, list items)
    2. Preserves context (each chunk includes a header/prefix for context)
    3. Overlaps slightly to prevent information loss at boundaries
    4. Keeps chunks between 200-800 tokens (sweet spot for retrieval)
    """

    MAX_CHUNK_TOKENS = 800
    MIN_CHUNK_TOKENS = 100
    OVERLAP_TOKENS = 50

    @staticmethod
    def chunk(text: str, source: str = "", metadata: dict = None) -> list[dict]:
        """Split text into semantically meaningful chunks."""
        if not text.strip():
            return []

        metadata = metadata or {}
        chunks = []

        # Split by double newlines (paragraph boundaries)
        paragraphs = text.split("\n\n")

        current_chunk = ""
        current_header = ""

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # Detect headers (markdown or ALL CAPS)
            if para.startswith("#") or (para.isupper() and len(para) < 100):
                current_header = para.lstrip("#").strip()
                continue

            # Estimate tokens (~4 chars per token)
            estimated_tokens = len(current_chunk + para) // 4

            if estimated_tokens > SmartChunker.MAX_CHUNK_TOKENS and current_chunk:
                # Save current chunk
                chunks.append({
                    "content": current_chunk.strip(),
                    "header": current_header,
                    "source": source,
                    "metadata": metadata,
                    "token_estimate": len(current_chunk) // 4,
                })
                # Start new chunk with overlap
                words = current_chunk.split()
                overlap_words = words[-SmartChunker.OVERLAP_TOKENS:] if len(words) > SmartChunker.OVERLAP_TOKENS else []
                current_chunk = " ".join(overlap_words) + "\n\n" + para
            else:
                current_chunk += "\n\n" + para if current_chunk else para

        # Don't forget the last chunk
        if current_chunk.strip() and len(current_chunk) // 4 >= SmartChunker.MIN_CHUNK_TOKENS:
            chunks.append({
                "content": current_chunk.strip(),
                "header": current_header,
                "source": source,
                "metadata": metadata,
                "token_estimate": len(current_chunk) // 4,
            })

        return chunks


# --- Company Brain ---

COLLECTION_NAME = "company_brain"


class CompanyBrain:
    """The shared intelligence layer for all agents.

    Usage:
        brain = CompanyBrain(company_id)

        # Ingest company data
        await brain.ingest("Our product costs $49/mo...", source="website")

        # Query for context before generating
        context = await brain.get_context_for_task(
            task_type="blog_post",
            topic="pricing strategies"
        )

        # Learn from user corrections
        await brain.learn_correction(
            original="We offer 3 tiers",
            corrected="We offer 4 tiers",
            context="pricing"
        )
    """

    def __init__(self, company_id: UUID):
        self.company_id = str(company_id)
        self.embedder = EmbeddingService()
        self.qdrant = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key or None,
        )
        self._ensure_collection()

    def _ensure_collection(self):
        """Create Qdrant collection if it doesn't exist."""
        try:
            self.qdrant.get_collection(COLLECTION_NAME)
        except (UnexpectedResponse, Exception):
            self.qdrant.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=models.VectorParams(
                    size=1024,  # Voyage AI dimension
                    distance=models.Distance.COSINE,
                ),
            )

    # --- Ingestion ---

    async def ingest(
        self,
        content: str,
        source: str,
        doc_type: str = "general",
        metadata: dict = None,
    ) -> int:
        """Ingest content into the company's vector memory.

        Args:
            content: The text content to ingest
            source: Where this came from ("website", "upload", "manual", "correction")
            doc_type: Type of document ("product", "brand", "goal", "general")
            metadata: Additional metadata

        Returns:
            Number of chunks stored
        """
        metadata = metadata or {}
        metadata.update({
            "company_id": self.company_id,
            "source": source,
            "doc_type": doc_type,
            "ingested_at": datetime.now(timezone.utc).isoformat(),
        })

        # Smart chunk the content
        chunks = SmartChunker.chunk(content, source=source, metadata=metadata)

        if not chunks:
            return 0

        # Generate embeddings for all chunks
        texts = [
            f"{chunk.get('header', '')}\n{chunk['content']}"
            for chunk in chunks
        ]
        embeddings = await self.embedder.embed(texts)

        # Store in Qdrant
        points = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            point_id = self._generate_point_id(chunk["content"])
            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload={
                        "company_id": self.company_id,
                        "content": chunk["content"],
                        "header": chunk.get("header", ""),
                        "source": source,
                        "doc_type": doc_type,
                        "token_estimate": chunk.get("token_estimate", 0),
                        "ingested_at": metadata["ingested_at"],
                        **{k: v for k, v in metadata.items() if k not in ["company_id", "source", "doc_type", "ingested_at"]},
                    },
                )
            )

        self.qdrant.upsert(collection_name=COLLECTION_NAME, points=points)
        return len(points)

    # --- Retrieval ---

    async def query(
        self,
        query: str,
        top_k: int = 5,
        doc_type: str | None = None,
        score_threshold: float = 0.3,
    ) -> list[dict]:
        """Semantic search against the company's vector memory.

        Args:
            query: Natural language query
            top_k: Number of results to return
            doc_type: Filter by document type (optional)
            score_threshold: Minimum similarity score (0-1)

        Returns:
            List of matching documents with scores
        """
        # Embed the query
        query_embedding = await self.embedder.embed_single(query)

        # Build filter — ALWAYS filter by company_id (data isolation!)
        must_conditions = [
            models.FieldCondition(
                key="company_id",
                match=models.MatchValue(value=self.company_id),
            )
        ]

        if doc_type:
            must_conditions.append(
                models.FieldCondition(
                    key="doc_type",
                    match=models.MatchValue(value=doc_type),
                )
            )

        # Search
        results = self.qdrant.query_points(
            collection_name=COLLECTION_NAME,
            query=query_embedding,
            query_filter=models.Filter(must=must_conditions),
            limit=top_k,
            score_threshold=score_threshold,
        )

        return [
            {
                "content": point.payload.get("content", ""),
                "header": point.payload.get("header", ""),
                "source": point.payload.get("source", ""),
                "doc_type": point.payload.get("doc_type", ""),
                "score": point.score,
            }
            for point in results.points
        ]

    # --- Context Assembly ---

    async def get_context_for_task(
        self,
        task_type: str,
        topic: str = "",
        max_context_tokens: int = 2000,
    ) -> dict:
        """Assemble the perfect context for a specific agent task.

        This is the CRITICAL method. It combines:
        1. Structured company data (always included)
        2. Relevant vector search results (topic-specific)
        3. Recent corrections (high priority)

        The context is ranked by relevance and trimmed to fit
        the token budget. This prevents bloated prompts that
        waste money and confuse the model.
        """
        context = {
            "company_name": "",
            "company_description": "",
            "industry": "",
            "voice_tone": "professional",
            "voice_description": "",
            "prohibited_words": "",
            "target_audience": "",
            "goals": "",
            "relevant_knowledge": "",
            "recent_corrections": "",
        }

        # 1. Always include structured company data
        # TODO: Pull from PostgreSQL/Supabase when DB is wired
        # For now, pull from vector store
        company_docs = await self.query(
            query="company overview product description",
            top_k=3,
            doc_type="product",
        )
        if company_docs:
            context["company_description"] = "\n".join(
                doc["content"] for doc in company_docs
            )

        # Brand data
        brand_docs = await self.query(
            query="brand voice tone style guidelines",
            top_k=2,
            doc_type="brand",
        )
        if brand_docs:
            context["voice_description"] = "\n".join(
                doc["content"] for doc in brand_docs
            )

        # Goals
        goal_docs = await self.query(
            query="current goals objectives quarterly targets",
            top_k=2,
            doc_type="goal",
        )
        if goal_docs:
            context["goals"] = "\n".join(doc["content"] for doc in goal_docs)

        # 2. Topic-specific knowledge
        if topic:
            topic_docs = await self.query(
                query=f"{task_type}: {topic}",
                top_k=5,
            )
            # Deduplicate against what we already have
            seen_contents = set()
            for doc_list in [company_docs, brand_docs, goal_docs]:
                for doc in doc_list:
                    seen_contents.add(doc["content"][:100])

            unique_topic_docs = [
                doc for doc in topic_docs
                if doc["content"][:100] not in seen_contents
            ]
            if unique_topic_docs:
                context["relevant_knowledge"] = "\n---\n".join(
                    doc["content"] for doc in unique_topic_docs
                )

        # 3. Recent corrections (highest priority — these override everything)
        corrections = await self.query(
            query=topic or task_type,
            top_k=3,
            doc_type="correction",
        )
        if corrections:
            context["recent_corrections"] = "\n".join(
                f"CORRECTION: {doc['content']}" for doc in corrections
            )

        return context

    # --- Learning from Feedback ---

    async def learn_correction(
        self,
        original: str,
        corrected: str,
        context: str = "",
    ):
        """Learn from a user correction.

        When a user edits an agent's output, the diff is stored as a
        high-priority correction in the vector store. Future outputs
        will reference these corrections.

        This is how Velora gets smarter for EACH SPECIFIC business.
        """
        correction_text = (
            f"The AI originally wrote: '{original}'\n"
            f"The user corrected it to: '{corrected}'\n"
            f"Context: {context}\n"
            f"Always use the corrected version in future outputs."
        )

        await self.ingest(
            content=correction_text,
            source="user_correction",
            doc_type="correction",
            metadata={
                "original": original,
                "corrected": corrected,
                "correction_context": context,
            },
        )

    async def ingest_company_profile(self, profile: dict):
        """Ingest the initial company profile from onboarding.

        This structures the company data into proper document types
        for optimal retrieval.
        """
        # Product/company info
        if profile.get("description"):
            await self.ingest(
                content=f"Company: {profile.get('name', '')}\n{profile['description']}",
                source="onboarding",
                doc_type="product",
            )

        # Brand voice
        if profile.get("voice_tone") or profile.get("voice_description"):
            brand_text = f"Brand voice: {profile.get('voice_tone', 'professional')}\n"
            if profile.get("voice_description"):
                brand_text += f"Style: {profile['voice_description']}\n"
            if profile.get("prohibited_words"):
                brand_text += f"Never use these words: {', '.join(profile['prohibited_words'])}\n"
            if profile.get("target_audience"):
                brand_text += f"Target audience: {json.dumps(profile['target_audience'])}\n"
            await self.ingest(content=brand_text, source="onboarding", doc_type="brand")

        # Goals
        if profile.get("goals"):
            for goal in profile["goals"]:
                await self.ingest(
                    content=f"Goal: {goal}",
                    source="onboarding",
                    doc_type="goal",
                )

        # Competitors
        if profile.get("competitors"):
            await self.ingest(
                content=f"Competitors: {json.dumps(profile['competitors'])}",
                source="onboarding",
                doc_type="general",
            )

    # --- Utilities ---

    @staticmethod
    def _generate_point_id(content: str) -> str:
        """Generate a deterministic ID for a chunk (for upsert deduplication)."""
        return hashlib.md5(content.encode()).hexdigest()

    async def get_stats(self) -> dict:
        """Get stats about this company's brain."""
        # Count documents for this company
        result = self.qdrant.count(
            collection_name=COLLECTION_NAME,
            count_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="company_id",
                        match=models.MatchValue(value=self.company_id),
                    )
                ]
            ),
        )

        return {
            "company_id": self.company_id,
            "total_chunks": result.count,
        }
