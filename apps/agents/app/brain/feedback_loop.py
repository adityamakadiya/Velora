"""Feedback Loop — how Velora learns from every user interaction.

The feedback loop is what separates Velora from "ChatGPT with a wrapper."
Every approve/edit/reject action teaches the system.

APPROVE without edit → Output was good. Increase confidence for similar tasks.
APPROVE with edit → Output was okay but needed correction. Learn the diff.
REJECT → Output was bad. Decrease confidence, analyze what went wrong.

Over time, this creates a personalized model of what works for EACH business.
"""

from enum import Enum
from typing import Optional
from uuid import UUID

from app.brain.company_brain import CompanyBrain


class FeedbackType(str, Enum):
    APPROVED = "approved"           # Used as-is
    APPROVED_WITH_EDIT = "edited"   # Used after edits
    REJECTED = "rejected"           # Discarded


class FeedbackProcessor:
    """Process user feedback to improve future agent outputs."""

    def __init__(self, company_id: UUID):
        self.company_id = company_id
        self.brain = CompanyBrain(company_id)

    async def process_feedback(
        self,
        task_id: str,
        agent_type: str,
        task_type: str,
        original_output: str,
        feedback_type: FeedbackType,
        edited_output: Optional[str] = None,
        rejection_reason: Optional[str] = None,
    ) -> dict:
        """Process user feedback on an agent output.

        Returns metrics about what was learned.
        """
        learned = {"corrections": 0, "insights": []}

        if feedback_type == FeedbackType.APPROVED:
            # Output was perfect — no corrections needed
            # TODO: Store this as a positive signal for prompt optimization
            learned["insights"].append("Output approved without changes")

        elif feedback_type == FeedbackType.APPROVED_WITH_EDIT:
            # User edited the output — extract and learn the diffs
            if edited_output and original_output:
                corrections = self._extract_corrections(
                    original_output, edited_output
                )
                for correction in corrections:
                    await self.brain.learn_correction(
                        original=correction["original"],
                        corrected=correction["corrected"],
                        context=f"Agent: {agent_type}, Task: {task_type}",
                    )
                    learned["corrections"] += 1

                learned["insights"].append(
                    f"Learned {len(corrections)} corrections from edit"
                )

        elif feedback_type == FeedbackType.REJECTED:
            # Output was rejected — log the failure for analysis
            if rejection_reason:
                await self.brain.ingest(
                    content=(
                        f"REJECTED OUTPUT — Do not repeat this pattern.\n"
                        f"Agent: {agent_type}, Task: {task_type}\n"
                        f"Reason: {rejection_reason}\n"
                        f"Original output (rejected): {original_output[:500]}"
                    ),
                    source="rejection",
                    doc_type="correction",
                )
                learned["corrections"] += 1
                learned["insights"].append(f"Learned from rejection: {rejection_reason}")

        return learned

    def _extract_corrections(
        self, original: str, edited: str
    ) -> list[dict]:
        """Extract meaningful corrections from an edit.

        Instead of doing a character-level diff (which is noisy),
        we compare sentence by sentence and find substantive changes.
        """
        corrections = []

        # Split into sentences
        original_sentences = self._split_sentences(original)
        edited_sentences = self._split_sentences(edited)

        # Find changed sentences (simple approach — works for most edits)
        # For a more sophisticated approach, use difflib.SequenceMatcher
        original_set = set(s.strip().lower() for s in original_sentences)
        edited_set = set(s.strip().lower() for s in edited_sentences)

        # Sentences that were removed (in original but not in edited)
        removed = original_set - edited_set
        # Sentences that were added (in edited but not in original)
        added = edited_set - original_set

        # If roughly the same number were removed and added,
        # they're likely corrections (not wholesale rewrites)
        if removed and added and len(removed) <= 5 and len(added) <= 5:
            # Pair them by similarity (simple: by position)
            removed_list = sorted(list(removed))
            added_list = sorted(list(added))

            for i in range(min(len(removed_list), len(added_list))):
                corrections.append({
                    "original": removed_list[i],
                    "corrected": added_list[i],
                })

        return corrections

    @staticmethod
    def _split_sentences(text: str) -> list[str]:
        """Split text into sentences."""
        # Simple sentence splitting — works for most business content
        sentences = []
        current = ""
        for char in text:
            current += char
            if char in ".!?\n" and len(current.strip()) > 10:
                sentences.append(current.strip())
                current = ""
        if current.strip():
            sentences.append(current.strip())
        return sentences
