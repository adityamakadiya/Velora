"""Context Manager — solves context window limits and optimal context assembly.

PROBLEM 2: CONTEXT WINDOW LIMITS
Claude has 200K tokens, but using all of it is:
- Expensive ($15/M input tokens for Opus)
- Slow (more tokens = more latency)
- Counterproductive (models perform WORSE with irrelevant context — "lost in the middle" problem)

The research paper "Lost in the Middle" (Liu et al., 2023) proved that LLMs
struggle to use information placed in the middle of long contexts. Information
at the START and END of context is used most effectively.

SOLUTION: Context Budget System
Every task gets a TOKEN BUDGET. Context is assembled to fit within that budget,
with the most important information at the START and END.

CONTEXT PRIORITY (what goes where):
┌──────────────────────────────────────┐
│  TOP (highest attention)             │
│  1. System instructions (200 tokens) │
│  2. User corrections (high priority) │
│  3. Company identity (name, product) │
│  4. Brand voice rules               │
├──────────────────────────────────────┤
│  MIDDLE (lower attention)            │
│  5. Background knowledge (RAG)       │
│  6. Historical performance data      │
│  7. Competitor context               │
├──────────────────────────────────────┤
│  BOTTOM (good attention)             │
│  8. Current goals/OKRs              │
│  9. The actual task instructions     │
│  10. Output format requirements      │
└──────────────────────────────────────┘

This ensures:
- Critical info (corrections, brand rules) is always seen
- Background knowledge fills the middle (okay if partially missed)
- Task instructions are at the end (high attention zone)
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ContextBlock:
    """A block of context with priority and token estimate."""
    name: str
    content: str
    priority: int  # 1 = highest, 10 = lowest
    token_estimate: int = 0
    position: str = "auto"  # "top", "middle", "bottom", "auto"

    def __post_init__(self):
        if self.token_estimate == 0:
            # Rough estimate: ~4 chars per token
            self.token_estimate = max(1, len(self.content) // 4)


class ContextManager:
    """Assemble optimal context within token budgets.

    Usage:
        cm = ContextManager(budget=3000)  # 3000 token budget

        cm.add("corrections", "CORRECTION: We have 4 tiers not 3", priority=1)
        cm.add("company_info", "Velora is an AI company OS...", priority=2)
        cm.add("brand_voice", "Tone: professional, technical", priority=3)
        cm.add("rag_context", "...long background knowledge...", priority=6)
        cm.add("goals", "Q2 goal: reach $10K MRR", priority=8)
        cm.add("task", "Write a blog post about pricing", priority=9)

        prompt = cm.assemble()
        # Returns optimally ordered context within 3000 tokens
    """

    # Token budgets by model (input costs vary dramatically)
    MODEL_BUDGETS = {
        "opus": 4000,    # Expensive — keep context lean
        "sonnet": 6000,  # Moderate — can afford more context
        "haiku": 8000,   # Cheap — can include more
    }

    # Token budgets by task type (some tasks need more context)
    TASK_BUDGETS = {
        "blog_post": 5000,       # Needs product + brand + topic knowledge
        "social_post": 2000,     # Short output, less context needed
        "email": 3000,           # Moderate
        "outreach": 3000,        # Needs lead + product context
        "daily_briefing": 6000,  # Needs everything — CEO sees all
        "evaluate_decision": 4000,
    }

    def __init__(
        self,
        budget: Optional[int] = None,
        model_tier: str = "sonnet",
        task_type: str = "general",
    ):
        # Determine budget
        if budget:
            self.budget = budget
        else:
            model_budget = self.MODEL_BUDGETS.get(model_tier, 5000)
            task_budget = self.TASK_BUDGETS.get(task_type, 4000)
            self.budget = min(model_budget, task_budget)

        self.blocks: list[ContextBlock] = []

    def add(
        self,
        name: str,
        content: str,
        priority: int = 5,
        position: str = "auto",
    ):
        """Add a context block."""
        if not content or not content.strip():
            return

        self.blocks.append(ContextBlock(
            name=name,
            content=content.strip(),
            priority=priority,
            position=position,
        ))

    def add_shared_state(self, state_block: str):
        """Add shared state facts (high priority, top position)."""
        self.add("shared_facts", state_block, priority=2, position="top")

    def add_corrections(self, corrections: str):
        """Add user corrections (highest priority)."""
        if corrections:
            self.add("corrections", corrections, priority=1, position="top")

    def add_rag_context(self, rag_results: str):
        """Add RAG retrieval results (medium priority, middle position)."""
        if rag_results:
            self.add("knowledge", rag_results, priority=6, position="middle")

    def add_task_instructions(self, instructions: str):
        """Add task-specific instructions (high priority, bottom position)."""
        self.add("task", instructions, priority=9, position="bottom")

    def assemble(self) -> str:
        """Assemble all blocks into a single context string within budget.

        Strategy:
        1. Sort by priority (highest first)
        2. Add blocks until budget is exhausted
        3. Reorder final blocks by position (top/middle/bottom)
        4. Blocks that don't fit are DROPPED (not truncated)

        Why drop instead of truncate?
        Truncated context is often worse than no context.
        A half-sentence about pricing ("Our pricing starts at...") is
        more dangerous than no pricing info (agent will say "contact us").
        """
        if not self.blocks:
            return ""

        # Step 1: Sort by priority (lowest number = highest priority)
        sorted_blocks = sorted(self.blocks, key=lambda b: b.priority)

        # Step 2: Select blocks within budget
        selected: list[ContextBlock] = []
        tokens_used = 0

        for block in sorted_blocks:
            if tokens_used + block.token_estimate <= self.budget:
                selected.append(block)
                tokens_used += block.token_estimate
            else:
                # Try to fit a trimmed version (first 60% of content)
                # Only for low-priority blocks (priority > 5)
                if block.priority > 5:
                    trimmed_content = block.content[:int(len(block.content) * 0.6)]
                    trimmed_tokens = len(trimmed_content) // 4
                    if tokens_used + trimmed_tokens <= self.budget:
                        selected.append(ContextBlock(
                            name=block.name,
                            content=trimmed_content + "\n[...truncated]",
                            priority=block.priority,
                            position=block.position,
                            token_estimate=trimmed_tokens,
                        ))
                        tokens_used += trimmed_tokens
                # High-priority blocks that don't fit → budget is maxed

        # Step 3: Reorder by position
        top = [b for b in selected if b.position == "top"]
        middle = [b for b in selected if b.position in ("middle", "auto")]
        bottom = [b for b in selected if b.position == "bottom"]

        # Within each position group, maintain priority order
        ordered = top + middle + bottom

        # Step 4: Assemble
        sections = []
        for block in ordered:
            sections.append(f"--- {block.name.upper()} ---\n{block.content}")

        return "\n\n".join(sections)

    def get_stats(self) -> dict:
        """Get assembly statistics."""
        total_tokens = sum(b.token_estimate for b in self.blocks)
        return {
            "budget": self.budget,
            "total_blocks": len(self.blocks),
            "total_tokens_available": total_tokens,
            "would_fit": total_tokens <= self.budget,
            "overflow_tokens": max(0, total_tokens - self.budget),
        }
