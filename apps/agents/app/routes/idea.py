"""Idea Analyzer API route — the main entry point for Stage 1."""

import json
from typing import Optional

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.agents.idea_analyzer import IdeaAnalyzerAgent, QuickIdeaAnalyzer

router = APIRouter()


class IdeaInput(BaseModel):
    """User input for idea analysis.

    Designed for minimal friction:
    - Only 'idea' is required (one field!)
    - Everything else is optional and improves results
    """
    idea: str  # Required: describe your idea
    target_audience: Optional[str] = ""  # Optional: who is it for?
    problem: Optional[str] = ""  # Optional: what problem does it solve?
    niche: Optional[str] = ""  # Optional: what industry/niche?
    tier: str = "free"  # "free" or "paid" (determines depth of analysis)


@router.post("/analyze")
async def analyze_idea(input: IdeaInput):
    """Full idea analysis — returns structured JSON with real data.

    For paid users: runs 5+ parallel searches, full competitive analysis.
    For free users: quick analysis with 1-2 searches.
    """
    if input.tier == "paid":
        analyzer = IdeaAnalyzerAgent()
        result = await analyzer.analyze(
            idea=input.idea,
            target_audience=input.target_audience or "",
            problem=input.problem or "",
            niche=input.niche or "",
        )
    else:
        analyzer = QuickIdeaAnalyzer()
        result = await analyzer.quick_analyze(input.idea)

    return result


@router.post("/analyze/stream")
async def analyze_idea_stream(input: IdeaInput):
    """Streaming version — sends progress updates as SSE.

    The frontend shows:
    1. "Searching for competitors..." (with live results appearing)
    2. "Scanning Reddit for demand..." (with posts appearing)
    3. "Analyzing market size..." (with data appearing)
    4. "Generating final analysis..." (final score + report)

    This makes the 5-10 second wait feel fast because the user
    sees progress in real-time.
    """
    async def event_stream():
        analyzer = IdeaAnalyzerAgent()

        # Phase 1: Extract search terms
        yield f"data: {json.dumps({'phase': 'extracting', 'message': 'Understanding your idea...'})}\n\n"

        search_terms = await analyzer._extract_search_terms(
            input.idea, input.problem or "", input.niche or ""
        )

        yield f"data: {json.dumps({'phase': 'searching', 'message': 'Searching for competitors and market data...', 'terms': search_terms})}\n\n"

        # Phase 2: Fetch data
        data = await analyzer._fetch_all_data(
            idea=input.idea,
            search_terms=search_terms,
            problem=input.problem or input.idea,
            niche=input.niche or input.target_audience or "",
        )

        # Send intermediate results as they arrive
        comp_count = len(data["competitors"])
        comp_msg = json.dumps({"phase": "competitors", "message": f"Found {comp_count} competitors", "data": data["competitors"][:5]})
        yield f"data: {comp_msg}\n\n"

        reddit_count = data["reddit_signals"].get("total_signals", 0)
        reddit_msg = json.dumps({"phase": "reddit", "message": f"Found {reddit_count} Reddit demand signals", "data": data["reddit_signals"].get("posts", [])[:5]})
        yield f"data: {reddit_msg}\n\n"

        yield f"data: {json.dumps({'phase': 'analyzing', 'message': 'AI is analyzing all data...'})}\n\n"

        # Phase 3: Final synthesis
        analysis = await analyzer._synthesize(
            idea=input.idea,
            target_audience=input.target_audience or "",
            problem=input.problem or "",
            data=data,
        )

        yield f"data: {json.dumps({'phase': 'complete', 'message': 'Analysis complete!', 'result': analysis})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )
