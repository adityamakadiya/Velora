"""Follow-Up Chain — handles multi-turn agent conversations.

PROBLEM 3: FOLLOW-UP PROMPTS
When a user says "make it shorter" or "add more about pricing" on an agent output,
the agent needs to:
1. Remember the original output
2. Remember the original context (company data, brand voice)
3. Understand WHAT to change without losing everything else
4. Not degrade quality with each iteration

WHAT BREAKS IN PRODUCTION:
- Each follow-up re-sends the entire conversation → token costs grow linearly
- After 3-4 rounds, the context window is mostly old messages → quality drops
- The agent "forgets" the original task requirements by round 4
- No limit on iterations → infinite loop risk

HOW BIG PLAYERS SOLVE IT:
1. Cursor/GitHub Copilot: "apply model" — small model applies diffs, not regeneration
2. Google Docs AI: Tracks the DIFF, not the full history
3. Notion AI: Each iteration is independent with original context + diff instruction

VELORA'S APPROACH: Diff-based Follow-ups
- Store the ORIGINAL context + ORIGINAL output
- Each follow-up is: original context + current output + user instruction
- This means round 5 costs the same as round 1 (no growing context)
- Maximum 5 rounds before forcing a fresh generation
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from anthropic import AsyncAnthropic
from app.config import settings


@dataclass
class FollowUpRound:
    """A single round of follow-up editing."""
    instruction: str          # What the user wants changed
    output_before: str        # Content before this edit
    output_after: str = ""    # Content after this edit
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class FollowUpChain:
    """Track a chain of follow-up edits on one piece of content."""
    task_id: str
    agent_type: str
    task_type: str
    original_context: dict    # The context used for the original generation
    original_output: str      # The first generation
    current_output: str       # The latest version
    rounds: list[FollowUpRound] = field(default_factory=list)
    max_rounds: int = 5

    @property
    def round_count(self) -> int:
        return len(self.rounds)

    @property
    def can_continue(self) -> bool:
        return self.round_count < self.max_rounds


class FollowUpEngine:
    """Handle multi-turn refinement of agent outputs.

    Usage:
        engine = FollowUpEngine()

        # Start a chain from an existing task output
        chain = engine.start_chain(
            task_id="abc",
            agent_type="marketing",
            task_type="blog_post",
            context=original_context,
            output=original_output,
        )

        # User says "make it shorter"
        new_output = await engine.follow_up(chain, "Make it shorter and more punchy")

        # User says "add a section about pricing"
        new_output = await engine.follow_up(chain, "Add a section about our pricing tiers")

        # After 5 rounds, user must approve or start fresh
    """

    def __init__(self):
        self.client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        self._chains: dict[str, FollowUpChain] = {}

    def start_chain(
        self,
        task_id: str,
        agent_type: str,
        task_type: str,
        context: dict,
        output: str,
    ) -> FollowUpChain:
        """Start a new follow-up chain from a task output."""
        chain = FollowUpChain(
            task_id=task_id,
            agent_type=agent_type,
            task_type=task_type,
            original_context=context,
            original_output=output,
            current_output=output,
        )
        self._chains[task_id] = chain
        return chain

    def get_chain(self, task_id: str) -> Optional[FollowUpChain]:
        """Get an existing chain."""
        return self._chains.get(task_id)

    async def follow_up(
        self,
        chain: FollowUpChain,
        instruction: str,
    ) -> str:
        """Apply a follow-up instruction to the current output.

        KEY DESIGN: We always send:
        1. Original task context (brand voice, goals, etc.) — STABLE, not growing
        2. Current output (the latest version) — FIXED SIZE
        3. User instruction (what to change) — SMALL

        Total token cost is roughly constant regardless of which round we're on.
        Round 5 costs the same as round 1.
        """
        if not chain.can_continue:
            raise ValueError(
                f"Maximum {chain.max_rounds} follow-up rounds reached. "
                "Please approve the current version or start a new generation."
            )

        # Build the follow-up prompt
        # Note: we include edit HISTORY as a compact summary, not full outputs
        history_summary = ""
        if chain.rounds:
            history_lines = [
                f"  Round {i+1}: \"{r.instruction}\""
                for i, r in enumerate(chain.rounds)
            ]
            history_summary = (
                "PREVIOUS EDIT REQUESTS (already applied):\n"
                + "\n".join(history_lines)
                + "\n\nThe current content already reflects these changes."
            )

        context = chain.original_context
        system_prompt = f"""You are Velora's {chain.agent_type.title()} Agent.
You are refining existing content based on user feedback.

BRAND VOICE: {context.get('voice_tone', 'professional')}
COMPANY: {context.get('company_name', '')}
GOALS: {context.get('goals', '')}

RULES:
1. Apply the user's requested change precisely
2. Keep everything else unchanged unless directly affected
3. Maintain the same brand voice and formatting
4. Do not add disclaimers about what you changed
5. Return ONLY the updated content, no explanations"""

        user_prompt = f"""CURRENT CONTENT:
{chain.current_output}

{history_summary}

NEW EDIT REQUEST: {instruction}

Return the complete updated content with this change applied."""

        response = await self.client.messages.create(
            model=settings.model_content,  # Sonnet for follow-ups
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )

        new_output = response.content[0].text

        # Record the round
        round_record = FollowUpRound(
            instruction=instruction,
            output_before=chain.current_output,
            output_after=new_output,
        )
        chain.rounds.append(round_record)
        chain.current_output = new_output

        return new_output

    async def regenerate_fresh(
        self,
        chain: FollowUpChain,
        additional_instructions: str = "",
    ) -> str:
        """Start fresh generation incorporating all learned corrections.

        Used when follow-up chain is exhausted (5 rounds) or user wants
        a completely new take. The original context + all correction history
        is used but the generation starts from scratch.
        """
        # Compile all instructions from the chain into a "lessons learned" block
        lessons = []
        for round_record in chain.rounds:
            lessons.append(f"- {round_record.instruction}")

        lessons_text = ""
        if lessons:
            lessons_text = (
                "\n\nLESSONS FROM PREVIOUS ATTEMPTS (apply these to the new version):\n"
                + "\n".join(lessons)
            )

        context = chain.original_context
        system_prompt = f"""You are Velora's {chain.agent_type.title()} Agent.
Generate fresh content for this task.

BRAND VOICE: {context.get('voice_tone', 'professional')}
COMPANY: {context.get('company_name', '')}
GOALS: {context.get('goals', '')}{lessons_text}"""

        user_prompt = f"""Task: {chain.task_type}
{additional_instructions if additional_instructions else 'Generate a fresh version.'}"""

        response = await self.client.messages.create(
            model=settings.model_content,
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )

        new_output = response.content[0].text

        # Reset chain with new output
        chain.original_output = new_output
        chain.current_output = new_output
        chain.rounds = []

        return new_output
