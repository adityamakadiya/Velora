"""Task Store — in-memory task storage (replaced by PostgreSQL/Supabase in production).

This is a simple in-memory store for development. In production,
all task data is stored in Supabase PostgreSQL via the Drizzle schema.

The interface is designed to be swapped to a database-backed implementation
without changing any calling code.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class TaskRecord:
    """A record of an agent task execution."""
    id: str
    company_id: str
    agent_type: str
    task_type: str
    input_data: dict = field(default_factory=dict)
    output_data: Optional[dict] = None
    confidence: Optional[float] = None
    qa_result: Optional[dict] = None
    status: str = "queued"
    error: Optional[str] = None
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    decided_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "company_id": self.company_id,
            "agent_type": self.agent_type,
            "task_type": self.task_type,
            "input_data": self.input_data,
            "output_data": self.output_data,
            "confidence": self.confidence,
            "qa_result": self.qa_result,
            "status": self.status,
            "error": self.error,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "decided_at": self.decided_at.isoformat() if self.decided_at else None,
        }


class TaskStore:
    """In-memory task storage. Replace with Supabase in production."""

    def __init__(self):
        self._tasks: dict[str, TaskRecord] = {}

    def save(self, task: TaskRecord):
        """Save or update a task."""
        self._tasks[task.id] = task

    def get(self, task_id: str) -> Optional[TaskRecord]:
        """Get a task by ID."""
        return self._tasks.get(task_id)

    def get_by_company(
        self, company_id: str, limit: int = 50
    ) -> list[TaskRecord]:
        """Get recent tasks for a company."""
        tasks = [
            t for t in self._tasks.values()
            if t.company_id == company_id
        ]
        # Sort by created_at descending
        tasks.sort(
            key=lambda t: t.created_at or datetime.min,
            reverse=True,
        )
        return tasks[:limit]

    def get_pending(self, company_id: str) -> list[TaskRecord]:
        """Get tasks pending human approval."""
        return [
            t for t in self._tasks.values()
            if t.company_id == company_id and t.status == "queued"
        ]

    def count(self, company_id: str) -> dict:
        """Get task counts by status."""
        counts = {"queued": 0, "running": 0, "completed": 0, "failed": 0, "approved": 0, "rejected": 0}
        for task in self._tasks.values():
            if task.company_id == company_id and task.status in counts:
                counts[task.status] += 1
        return counts
