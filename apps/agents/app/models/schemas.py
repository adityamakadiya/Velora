"""Pydantic models for API requests and responses."""

from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field


class AgentType(str, Enum):
    MARKETING = "marketing"
    SALES = "sales"
    FINANCE = "finance"
    HR = "hr"
    OPS = "ops"
    CEO = "ceo"


class TaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    APPROVED = "approved"
    REJECTED = "rejected"


class ConfidenceLevel(str, Enum):
    GREEN = "green"      # >90% — auto-execute
    YELLOW = "yellow"    # 70-90% — execute + notify
    ORANGE = "orange"    # 50-70% — wait for approval
    RED = "red"          # <50% — block


class CompanyCreate(BaseModel):
    name: str
    description: str
    industry: str | None = None
    website: str | None = None


class BrandConfig(BaseModel):
    voice_tone: str = "professional"
    voice_description: str = ""
    values: list[str] = []
    prohibited_words: list[str] = []
    prohibited_topics: list[str] = []
    target_audience: dict = {}
    competitors: list[dict] = []


class AgentTask(BaseModel):
    company_id: UUID
    agent_type: AgentType
    task_type: str
    input_data: dict = {}


class AgentTaskResponse(BaseModel):
    id: UUID
    company_id: UUID
    agent_type: AgentType
    task_type: str
    status: TaskStatus
    confidence: float | None = None
    output_data: dict | None = None
    created_at: datetime


class QAResult(BaseModel):
    factual_accuracy: float = Field(ge=0, le=1)
    brand_alignment: float = Field(ge=0, le=1)
    goal_alignment: float = Field(ge=0, le=1)
    risk_level: float = Field(ge=0, le=1)
    reversibility: float = Field(ge=0, le=1)

    @property
    def composite_confidence(self) -> float:
        base = (
            self.factual_accuracy * 0.3
            + self.brand_alignment * 0.25
            + self.goal_alignment * 0.25
        )
        risk_penalty = (1 - self.risk_level) * 0.1
        reversibility_bonus = self.reversibility * 0.1
        return min(1.0, base + risk_penalty + reversibility_bonus)

    @property
    def confidence_level(self) -> ConfidenceLevel:
        score = self.composite_confidence
        if score >= 0.9:
            return ConfidenceLevel.GREEN
        elif score >= 0.7:
            return ConfidenceLevel.YELLOW
        elif score >= 0.5:
            return ConfidenceLevel.ORANGE
        return ConfidenceLevel.RED


class BriefingResponse(BaseModel):
    id: UUID
    company_id: UUID
    date: str
    summary: str
    metrics: dict = {}
    decisions_pending: int = 0
    agent_activity: list[dict] = []


class DecisionRequest(BaseModel):
    decision_id: UUID
    action: str  # "approve", "reject", "edit"
    edits: dict | None = None
