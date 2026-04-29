"""Shared State — how agents share knowledge without passing full outputs.

THE PROBLEM:
If Marketing Agent writes about "3 pricing tiers" and Sales Agent says "4 tiers,"
the user loses trust instantly. Agents MUST be consistent.

THE WRONG SOLUTION:
Chain agents and pass full outputs between them. This:
- Explodes token costs (N agents × full output = massive context)
- Creates sequential bottleneck (can't parallelize)
- Pollutes context (Agent B gets irrelevant details from Agent A)

THE RIGHT SOLUTION:
Shared Fact Store. Agents read/write small, typed facts.
- Facts are structured (not free text) → no ambiguity
- Facts are small (< 100 tokens each) → cheap to include in any prompt
- Facts are timestamped → latest value wins conflicts
- Facts are scoped by company → data isolation

HOW BIG PLAYERS DO IT:
- Google's multi-agent systems use "blackboard architecture" (shared state)
- CrewAI uses "shared memory" but it's unstructured (we do better)
- Enterprise systems use event sourcing (overkill for us right now)

EXAMPLE FLOW:
1. User updates pricing in onboarding: 4 tiers
2. Fact stored: {"key": "pricing_tiers", "value": 4, "source": "onboarding"}
3. Marketing Agent starts blog post → reads fact → writes "4 pricing tiers"
4. Sales Agent starts outreach → reads fact → mentions correct pricing
5. Finance Agent tracks revenue → reads fact → correct tier breakdown
   → ALL AGENTS CONSISTENT, ZERO CROSS-COMMUNICATION NEEDED
"""

import json
from datetime import datetime, timezone
from typing import Any, Optional
from collections import defaultdict


class Fact:
    """A single piece of shared knowledge."""

    def __init__(
        self,
        key: str,
        value: Any,
        source: str,
        category: str = "general",
        confidence: float = 1.0,
        expires_at: Optional[datetime] = None,
    ):
        self.key = key
        self.value = value
        self.source = source  # Which agent or process set this
        self.category = category  # "product", "brand", "metrics", "sales", "content"
        self.confidence = confidence
        self.updated_at = datetime.now(timezone.utc)
        self.expires_at = expires_at

    @property
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return datetime.now(timezone.utc) > self.expires_at

    def to_dict(self) -> dict:
        return {
            "key": self.key,
            "value": self.value,
            "source": self.source,
            "category": self.category,
            "confidence": self.confidence,
            "updated_at": self.updated_at.isoformat(),
        }

    def to_prompt_string(self) -> str:
        """Format fact for inclusion in agent prompts."""
        return f"{self.key}: {self.value}"


class SharedState:
    """Shared fact store for cross-agent consistency.

    In production, this is backed by Redis (fast reads) + PostgreSQL (persistence).
    Currently in-memory for development.

    Usage:
        state = SharedState(company_id="abc")

        # Agent writes a fact after completing a task
        state.set("pricing_tiers", 4, source="onboarding", category="product")
        state.set("mrr", 4200, source="finance_agent", category="metrics")
        state.set("latest_blog_topic", "API patterns", source="marketing_agent", category="content")

        # Agent reads facts before starting a task
        product_facts = state.get_by_category("product")
        all_facts = state.get_context_block(categories=["product", "brand", "metrics"])
        # → Returns a compact string ready for prompt injection
    """

    # Class-level storage keyed by company_id (in production: Redis + PG)
    _stores: dict[str, dict[str, "Fact"]] = defaultdict(dict)

    def __init__(self, company_id: str):
        self.company_id = company_id

    @property
    def _store(self) -> dict[str, Fact]:
        return SharedState._stores[self.company_id]

    # --- Write Operations ---

    def set(
        self,
        key: str,
        value: Any,
        source: str,
        category: str = "general",
        confidence: float = 1.0,
        expires_at: Optional[datetime] = None,
    ):
        """Set or update a fact.

        If fact already exists, newer timestamp wins (last-writer-wins).
        Higher confidence source overrides lower confidence.
        """
        existing = self._store.get(key)

        if existing:
            # Conflict resolution:
            # 1. User corrections always win (confidence = 1.0, source = "user")
            # 2. Higher confidence wins
            # 3. If same confidence, newer timestamp wins
            if source in ("user", "onboarding"):
                pass  # Always overwrite
            elif existing.source in ("user", "onboarding") and source not in ("user", "onboarding"):
                return  # Don't overwrite user/onboarding facts with agent guesses
            elif existing.confidence > confidence:
                return  # Don't overwrite high-confidence with low-confidence

        self._store[key] = Fact(
            key=key,
            value=value,
            source=source,
            category=category,
            confidence=confidence,
            expires_at=expires_at,
        )

    def set_many(self, facts: dict[str, Any], source: str, category: str = "general"):
        """Set multiple facts at once."""
        for key, value in facts.items():
            self.set(key, value, source=source, category=category)

    def delete(self, key: str):
        """Remove a fact."""
        self._store.pop(key, None)

    # --- Read Operations ---

    def get(self, key: str, default: Any = None) -> Any:
        """Get a single fact value."""
        fact = self._store.get(key)
        if fact is None or fact.is_expired:
            return default
        return fact.value

    def get_fact(self, key: str) -> Optional[Fact]:
        """Get the full Fact object."""
        fact = self._store.get(key)
        if fact and not fact.is_expired:
            return fact
        return None

    def get_by_category(self, category: str) -> list[Fact]:
        """Get all facts in a category."""
        return [
            f for f in self._store.values()
            if f.category == category and not f.is_expired
        ]

    def get_all(self) -> list[Fact]:
        """Get all non-expired facts."""
        return [f for f in self._store.values() if not f.is_expired]

    # --- Context Generation (for agent prompts) ---

    def get_context_block(
        self,
        categories: list[str] | None = None,
        max_facts: int = 30,
    ) -> str:
        """Generate a compact context block for injection into agent prompts.

        This is the KEY method. It produces a small, structured text block
        that agents include in their system prompt. Costs ~200-500 tokens
        regardless of how much data the company has.

        Example output:
            COMPANY FACTS:
            [product] pricing_tiers: 4
            [product] main_product: Velora - AI company OS
            [brand] voice_tone: professional, technical
            [brand] prohibited_words: cheap, discount, free trial
            [metrics] mrr: 4200
            [metrics] active_users: 89
            [sales] active_deals: 3
            [content] last_blog: "API Integration Patterns" (2026-04-28)
        """
        facts = self.get_all()

        # Filter by categories if specified
        if categories:
            facts = [f for f in facts if f.category in categories]

        # Sort: user-set facts first, then by category, then by recency
        facts.sort(key=lambda f: (
            0 if f.source in ("user", "onboarding") else 1,
            f.category,
            -f.updated_at.timestamp(),
        ))

        # Limit to max_facts
        facts = facts[:max_facts]

        if not facts:
            return "COMPANY FACTS: No data yet. Ask the user to complete onboarding."

        lines = ["COMPANY FACTS:"]
        for fact in facts:
            lines.append(f"[{fact.category}] {fact.to_prompt_string()}")

        return "\n".join(lines)

    def get_context_for_agent(self, agent_type: str) -> str:
        """Get agent-specific context block.

        Each agent gets facts relevant to its domain + universal facts.
        This prevents token waste — Marketing Agent doesn't need
        detailed sales pipeline data.
        """
        # Universal categories every agent needs
        universal = ["product", "brand"]

        # Agent-specific categories
        agent_categories = {
            "marketing": universal + ["content", "metrics"],
            "sales": universal + ["sales", "metrics"],
            "finance": universal + ["metrics", "sales"],
            "hr": universal + ["hr"],
            "ops": universal + ["ops", "metrics"],
            "ceo": None,  # CEO gets everything
        }

        categories = agent_categories.get(agent_type)
        return self.get_context_block(categories=categories)

    # --- Initialization from Onboarding ---

    def initialize_from_profile(self, profile: dict):
        """Populate shared state from onboarding profile.

        Called once when a company completes onboarding.
        Sets all the foundational facts that agents need.
        """
        if profile.get("name"):
            self.set("company_name", profile["name"], "onboarding", "product")

        if profile.get("description"):
            self.set("company_description", profile["description"], "onboarding", "product")

        if profile.get("industry"):
            self.set("industry", profile["industry"], "onboarding", "product")

        if profile.get("website"):
            self.set("website", profile["website"], "onboarding", "product")

        # Brand
        if profile.get("voice_tone"):
            self.set("voice_tone", profile["voice_tone"], "onboarding", "brand")

        if profile.get("voice_description"):
            self.set("voice_description", profile["voice_description"], "onboarding", "brand")

        if profile.get("prohibited_words"):
            self.set(
                "prohibited_words",
                ", ".join(profile["prohibited_words"]),
                "onboarding",
                "brand",
            )

        if profile.get("target_audience"):
            audience = profile["target_audience"]
            if isinstance(audience, dict):
                audience = json.dumps(audience)
            self.set("target_audience", audience, "onboarding", "brand")

        # Goals
        if profile.get("goals"):
            for i, goal in enumerate(profile["goals"]):
                self.set(f"goal_{i+1}", goal, "onboarding", "metrics")

        # Competitors
        if profile.get("competitors"):
            self.set(
                "competitors",
                ", ".join(profile["competitors"]) if isinstance(profile["competitors"], list) else str(profile["competitors"]),
                "onboarding",
                "product",
            )

        # Products
        if profile.get("products"):
            for i, product in enumerate(profile["products"]):
                if isinstance(product, dict):
                    self.set(f"product_{i+1}", json.dumps(product), "onboarding", "product")
                else:
                    self.set(f"product_{i+1}", str(product), "onboarding", "product")

    # --- Stats ---

    def stats(self) -> dict:
        """Get state statistics."""
        facts = self.get_all()
        by_category = defaultdict(int)
        by_source = defaultdict(int)
        for f in facts:
            by_category[f.category] += 1
            by_source[f.source] += 1

        return {
            "total_facts": len(facts),
            "by_category": dict(by_category),
            "by_source": dict(by_source),
        }
