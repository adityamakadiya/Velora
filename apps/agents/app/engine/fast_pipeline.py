"""Fast Pipeline — latency optimization for production.

PROBLEM 4: SPEED
A user clicks "Generate blog post" and waits... 15 seconds? 30 seconds?
They leave. In production, latency is a feature.

WHAT CAUSES LATENCY IN MULTI-AGENT SYSTEMS:
1. Sequential LLM calls (context fetch → generate → QA check → route)
   Each call: 2-8 seconds. Total: 10-30 seconds.
2. Large prompts (more tokens = more time-to-first-token)
3. QA pipeline running 3+ LLM checks serially
4. Embedding generation before vector search

WHERE THE TIME GOES (typical task):
┌──────────────────────────────────────┐
│  Embed query (Voyage)     ~300ms     │
│  Qdrant search            ~100ms     │
│  Context assembly          ~50ms     │
│  Agent LLM call          ~3-8sec     │  ← BOTTLENECK
│  QA Check 1 (Haiku)     ~1-2sec     │
│  QA Check 2 (Haiku)     ~1-2sec     │
│  QA Check 3 (Haiku)     ~1-2sec     │
│  ─────────────────────────────────   │
│  TOTAL SERIAL:          ~7-17sec     │
│  TOTAL OPTIMIZED:       ~4-10sec     │
└──────────────────────────────────────┘

HOW TO CUT LATENCY IN HALF:
1. Parallelize everything that can be parallelized
2. Use streaming for the main generation (user sees output forming)
3. Run QA AFTER showing the draft (optimistic rendering)
4. Cache repeated context fetches
5. Use Haiku for QA checks (3-5x faster than Sonnet)
6. Precompute context for scheduled tasks (cron pre-fetch)

BIG PLAYER TECHNIQUES:
- ChatGPT: Streams immediately, runs safety checks post-hoc
- Cursor: "Fast apply" model for edits (tiny model, instant)
- Notion AI: Caches document embeddings, doesn't re-embed on every query
"""

import asyncio
import hashlib
import time
from typing import AsyncIterator, Callable, Optional
from collections import OrderedDict


class LatencyTracker:
    """Track and report latency for each pipeline stage.

    Usage:
        tracker = LatencyTracker()

        with tracker.track("embedding"):
            embedding = await embed(text)

        with tracker.track("qdrant_search"):
            results = qdrant.search(embedding)

        print(tracker.report())
        # → embedding: 312ms | qdrant_search: 89ms | total: 401ms
    """

    def __init__(self):
        self.stages: list[tuple[str, float]] = []
        self.start_time = time.monotonic()

    class _StageTimer:
        def __init__(self, tracker: "LatencyTracker", name: str):
            self.tracker = tracker
            self.name = name
            self.start = 0.0

        def __enter__(self):
            self.start = time.monotonic()
            return self

        def __exit__(self, *args):
            elapsed = (time.monotonic() - self.start) * 1000  # ms
            self.tracker.stages.append((self.name, elapsed))

    def track(self, stage_name: str) -> "_StageTimer":
        return self._StageTimer(self, stage_name)

    @property
    def total_ms(self) -> float:
        return (time.monotonic() - self.start_time) * 1000

    def report(self) -> dict:
        return {
            "stages": {name: round(ms, 1) for name, ms in self.stages},
            "total_ms": round(self.total_ms, 1),
        }


class ContextCache:
    """LRU cache for frequently accessed context.

    WHY: If a user generates 5 social posts in a row,
    the Company Brain context is identical each time.
    Fetching + embedding the same query 5 times is wasteful.

    This cache stores assembled context blocks with a TTL.
    Cache hit = skip embedding + Qdrant search = save ~400ms per task.
    """

    def __init__(self, max_size: int = 100, ttl_seconds: int = 300):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._cache: OrderedDict[str, tuple[float, dict]] = OrderedDict()

    def _make_key(self, company_id: str, task_type: str, topic: str) -> str:
        raw = f"{company_id}:{task_type}:{topic}"
        return hashlib.md5(raw.encode()).hexdigest()

    def get(self, company_id: str, task_type: str, topic: str = "") -> Optional[dict]:
        """Get cached context if available and not expired."""
        key = self._make_key(company_id, task_type, topic)
        if key not in self._cache:
            return None

        timestamp, context = self._cache[key]
        if time.time() - timestamp > self.ttl_seconds:
            # Expired
            del self._cache[key]
            return None

        # Move to end (most recently used)
        self._cache.move_to_end(key)
        return context

    def set(self, company_id: str, task_type: str, topic: str, context: dict):
        """Cache a context block."""
        key = self._make_key(company_id, task_type, topic)

        if key in self._cache:
            self._cache.move_to_end(key)
        elif len(self._cache) >= self.max_size:
            # Remove oldest entry
            self._cache.popitem(last=False)

        self._cache[key] = (time.time(), context)

    def invalidate(self, company_id: str):
        """Invalidate all cached context for a company.

        Called when company data changes (onboarding update, correction, etc.)
        """
        keys_to_remove = [
            key for key, (_, ctx) in self._cache.items()
            if ctx.get("company_id") == company_id
        ]
        for key in keys_to_remove:
            del self._cache[key]

    def stats(self) -> dict:
        return {
            "size": len(self._cache),
            "max_size": self.max_size,
            "ttl_seconds": self.ttl_seconds,
        }


class ParallelExecutor:
    """Run independent operations in parallel.

    In the agent pipeline, many operations are independent:
    - Context fetch from vector store ║ Context fetch from shared state
    - QA check 1 ║ QA check 2 ║ QA check 3 ║ QA check 4
    - Embedding query ║ Fetching cached data

    This helper makes parallel execution clean and tracks timing.
    """

    @staticmethod
    async def run_parallel(
        **named_coroutines: Callable,
    ) -> dict:
        """Run named coroutines in parallel, return results by name.

        Usage:
            results = await ParallelExecutor.run_parallel(
                brain_context=brain.get_context_for_task("blog_post", "AI tips"),
                shared_state=state.get_context_for_agent("marketing"),
                recent_content=get_recent_content(company_id),
            )
            # results["brain_context"], results["shared_state"], etc.
        """
        names = list(named_coroutines.keys())
        coros = list(named_coroutines.values())

        results = await asyncio.gather(*coros, return_exceptions=True)

        output = {}
        for name, result in zip(names, results):
            if isinstance(result, Exception):
                output[name] = None  # Graceful degradation
            else:
                output[name] = result

        return output


class StreamingGenerator:
    """Streaming response generator for real-time output display.

    WHY STREAMING MATTERS:
    Without streaming: User waits 5 seconds, sees nothing, then FULL output appears.
    With streaming: User sees the first word in 500ms, output forms in real-time.

    Perceived latency drops from 5 seconds to 0.5 seconds.
    The total time is the same, but the UX is dramatically better.

    IMPLEMENTATION:
    Claude API supports streaming natively. We stream the generation,
    then run QA checks after the stream completes (optimistic rendering).

    The dashboard shows:
    1. "Generating..." with streaming text appearing
    2. After stream completes: "Running quality checks..."
    3. After QA: confidence badge appears (GREEN/YELLOW/ORANGE/RED)
    """

    def __init__(self):
        from anthropic import AsyncAnthropic
        self.client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    async def stream_generation(
        self,
        system: str,
        user: str,
        model: str = None,
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        """Stream agent output token by token.

        Usage (in FastAPI endpoint):
            @router.get("/stream")
            async def stream_task():
                gen = StreamingGenerator()
                async def event_stream():
                    full_text = ""
                    async for chunk in gen.stream_generation(system, user):
                        full_text += chunk
                        yield f"data: {json.dumps({'chunk': chunk})}\\n\\n"

                    # After stream completes, run QA
                    qa_result = await qa.evaluate(full_text, context)
                    yield f"data: {json.dumps({'qa': qa_result.to_dict()})}\\n\\n"
                    yield "data: [DONE]\\n\\n"

                return StreamingResponse(event_stream(), media_type="text/event-stream")
        """
        model = model or settings.model_content

        async with self.client.messages.stream(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        ) as stream:
            async for text in stream.text_stream:
                yield text


# --- Global instances ---

# These are module-level singletons, shared across the application
context_cache = ContextCache(max_size=200, ttl_seconds=300)
