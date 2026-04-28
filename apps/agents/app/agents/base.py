"""Base agent class for all Velora agents."""

from abc import ABC, abstractmethod
from typing import Any

from anthropic import AsyncAnthropic

from app.config import settings
from app.models.schemas import AgentType, QAResult


class BaseAgent(ABC):
    """Base class for all Velora AI agents."""

    agent_type: AgentType
    default_model: str = settings.model_content

    def __init__(self):
        self.client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    @abstractmethod
    async def execute(self, task_type: str, input_data: dict, context: dict) -> dict:
        """Execute a task. Must be implemented by each agent."""
        ...

    async def generate(
        self,
        system: str,
        user: str,
        model: str | None = None,
        max_tokens: int = 4096,
    ) -> str:
        """Generate a response from Claude."""
        response = await self.client.messages.create(
            model=model or self.default_model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return response.content[0].text

    async def run_qa(self, content: str, context: dict) -> QAResult:
        """Run QA pipeline on agent output."""
        # TODO: Implement full QA pipeline
        # For now, return moderate confidence
        return QAResult(
            factual_accuracy=0.8,
            brand_alignment=0.8,
            goal_alignment=0.8,
            risk_level=0.2,
            reversibility=0.9,
        )
