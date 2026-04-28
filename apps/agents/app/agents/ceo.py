"""CEO Agent — synthesizes all agent outputs into briefings and decisions."""

from app.agents.base import BaseAgent
from app.config import settings
from app.models.schemas import AgentType


class CEOAgent(BaseAgent):
    """Orchestrates all agents, generates briefings, manages decision queue."""

    agent_type = AgentType.CEO
    default_model = settings.model_strategic

    BRIEFING_SYSTEM = """You are Velora's CEO Agent for {company_name}.

Your role is to synthesize information from all department agents and present
a clear, actionable daily briefing to the founder.

COMPANY CONTEXT:
{company_description}

CURRENT GOALS:
{goals}

Generate a briefing that includes:
1. Overnight summary (what happened since last briefing)
2. Key metrics with trends (up/down/stable)
3. Items requiring human decision
4. Auto-completed items (for awareness)
5. Tomorrow's preview (what agents will work on)

Be concise. The founder should read this in under 3 minutes.
Return valid JSON with: summary, metrics, decisions_pending, auto_completed, preview"""

    async def execute(self, task_type: str, input_data: dict, context: dict) -> dict:
        """Execute a CEO task."""
        if task_type == "daily_briefing":
            return await self._generate_briefing(input_data, context)
        elif task_type == "evaluate_decision":
            return await self._evaluate_decision(input_data, context)
        else:
            raise ValueError(f"Unknown CEO task: {task_type}")

    async def _generate_briefing(self, input_data: dict, context: dict) -> dict:
        """Generate the daily CEO briefing."""
        agent_reports = input_data.get("agent_reports", [])
        metrics = input_data.get("metrics", {})

        system = self.BRIEFING_SYSTEM.format(**context)

        response = await self.generate(
            system=system,
            user=f"""Generate today's briefing based on:

AGENT REPORTS:
{agent_reports}

METRICS:
{metrics}

PENDING DECISIONS:
{input_data.get('pending_decisions', [])}""",
        )

        return {
            "briefing": response,
            "task_type": "daily_briefing",
        }

    async def _evaluate_decision(self, input_data: dict, context: dict) -> dict:
        """Evaluate a decision from another agent."""
        response = await self.generate(
            system=f"You are the CEO Agent for {context.get('company_name', '')}. Evaluate this decision.",
            user=f"""
Decision: {input_data.get('decision', '')}
Context: {input_data.get('context', '')}
Options: {input_data.get('options', [])}

Evaluate and return JSON with:
- recommendation: your recommended option
- reasoning: why this option is best
- risk_assessment: potential risks
- confidence: 0-1 how confident you are
""",
            model=settings.model_strategic,
        )

        return {
            "evaluation": response,
            "task_type": "evaluate_decision",
        }
