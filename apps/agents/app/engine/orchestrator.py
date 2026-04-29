"""Agent Orchestrator — the central nervous system of Velora.

This is where everything comes together:
1. Tasks come in (from cron jobs, user requests, or other agents)
2. Orchestrator routes them to the right agent
3. Agent generates output using Company Brain context
4. Output goes through QA pipeline
5. Based on confidence, output is auto-executed, queued for approval, or blocked
6. User feedback flows back to improve future outputs

KEY DESIGN DECISIONS:
- Agents NEVER call each other directly (prevents cascade failures)
- Every task goes through the same pipeline (consistency)
- All context is fetched ONCE and passed to the agent (efficiency)
- QA runs on EVERY output, no exceptions (safety)
"""

import asyncio
import traceback
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

from app.agents.base import BaseAgent
from app.agents.ceo import CEOAgent
from app.agents.marketing import MarketingAgent
from app.brain.company_brain import CompanyBrain
from app.brain.feedback_loop import FeedbackProcessor, FeedbackType
from app.engine.task_store import TaskStore, TaskRecord
from app.models.schemas import AgentType, TaskStatus
from app.qa.pipeline import QAPipeline
from app.qa.calibrator import ConfidenceCalibrator


class Orchestrator:
    """Central orchestrator for all Velora agent operations.

    Usage:
        orch = Orchestrator()

        # Execute a task
        result = await orch.execute_task(
            company_id=uuid,
            agent_type="marketing",
            task_type="blog_post",
            input_data={"topic": "AI automation tips"}
        )

        # Process user feedback
        await orch.process_feedback(
            task_id=result.id,
            feedback_type="edited",
            edited_output="...",
        )
    """

    def __init__(self):
        self.qa = QAPipeline()
        self.calibrator = ConfidenceCalibrator()
        self.task_store = TaskStore()

        # Agent registry
        self._agents: dict[str, BaseAgent] = {
            AgentType.MARKETING: MarketingAgent(),
            AgentType.CEO: CEOAgent(),
            # AgentType.SALES: SalesAgent(),     # Future
            # AgentType.FINANCE: FinanceAgent(),  # Future
        }

    def get_agent(self, agent_type: str) -> BaseAgent:
        """Get the agent instance for a given type."""
        agent = self._agents.get(agent_type)
        if not agent:
            raise ValueError(
                f"Unknown agent type: {agent_type}. "
                f"Available: {list(self._agents.keys())}"
            )
        return agent

    # --- Core Execution Pipeline ---

    async def execute_task(
        self,
        company_id: UUID,
        agent_type: str,
        task_type: str,
        input_data: dict = None,
        auto_execute_threshold: float = 0.9,
        notify_threshold: float = 0.7,
    ) -> TaskRecord:
        """Execute a task through the full pipeline.

        Pipeline:
        1. Create task record
        2. Fetch context from Company Brain
        3. Execute agent
        4. Run QA pipeline
        5. Calibrate confidence
        6. Route based on confidence level
        7. Return result
        """
        input_data = input_data or {}
        task_id = str(uuid4())

        # 1. Create task record
        task = TaskRecord(
            id=task_id,
            company_id=str(company_id),
            agent_type=agent_type,
            task_type=task_type,
            input_data=input_data,
            status=TaskStatus.RUNNING,
            created_at=datetime.now(timezone.utc),
        )
        self.task_store.save(task)

        try:
            # 2. Fetch context from Company Brain
            brain = CompanyBrain(company_id)
            context = await brain.get_context_for_task(
                task_type=task_type,
                topic=input_data.get("topic", ""),
            )

            # 3. Execute agent
            agent = self.get_agent(agent_type)
            raw_output = await asyncio.wait_for(
                agent.execute(task_type, input_data, context),
                timeout=90.0,  # 90 second max per task
            )

            # 4. Run QA pipeline
            content = raw_output.get("content", "")
            qa_result = await self.qa.evaluate(
                content=content,
                context=context,
                content_type=task_type,
            )

            # 5. Calibrate confidence based on historical accuracy
            calibrated_confidence = self.calibrator.calibrate(
                raw_confidence=qa_result.overall_confidence,
                agent_type=agent_type,
                task_type=task_type,
            )

            # 6. Route based on confidence
            if calibrated_confidence >= auto_execute_threshold:
                status = TaskStatus.COMPLETED
                routing = "auto_executed"
            elif calibrated_confidence >= notify_threshold:
                status = TaskStatus.COMPLETED
                routing = "executed_with_notification"
            elif calibrated_confidence >= 0.5:
                status = TaskStatus.QUEUED  # Queued for human approval
                routing = "pending_approval"
            else:
                status = TaskStatus.FAILED
                routing = "blocked"

            # 7. Update task record
            task.status = status
            task.output_data = {
                "content": content,
                "raw_output": raw_output,
                "routing": routing,
            }
            task.confidence = calibrated_confidence
            task.qa_result = qa_result.to_dict()
            task.completed_at = datetime.now(timezone.utc)
            self.task_store.save(task)

            return task

        except asyncio.TimeoutError:
            task.status = TaskStatus.FAILED
            task.error = "Task timed out after 90 seconds"
            task.completed_at = datetime.now(timezone.utc)
            self.task_store.save(task)
            return task

        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error = f"{type(e).__name__}: {str(e)}"
            task.completed_at = datetime.now(timezone.utc)
            self.task_store.save(task)
            return task

    # --- Feedback Processing ---

    async def process_feedback(
        self,
        company_id: UUID,
        task_id: str,
        feedback_type: str,
        edited_output: Optional[str] = None,
        rejection_reason: Optional[str] = None,
    ) -> dict:
        """Process user feedback on a task output.

        This is the learning loop. Every feedback signal improves future outputs.
        """
        task = self.task_store.get(task_id)
        if not task:
            return {"error": "Task not found"}

        # Map string to enum
        fb_type = FeedbackType(feedback_type)

        # Update task status
        if fb_type == FeedbackType.APPROVED:
            task.status = TaskStatus.APPROVED
        elif fb_type == FeedbackType.APPROVED_WITH_EDIT:
            task.status = TaskStatus.APPROVED
        elif fb_type == FeedbackType.REJECTED:
            task.status = TaskStatus.REJECTED

        task.decided_at = datetime.now(timezone.utc)
        self.task_store.save(task)

        # Process through feedback loop
        processor = FeedbackProcessor(company_id)
        original_content = task.output_data.get("content", "") if task.output_data else ""

        learned = await processor.process_feedback(
            task_id=task_id,
            agent_type=task.agent_type,
            task_type=task.task_type,
            original_output=original_content,
            feedback_type=fb_type,
            edited_output=edited_output,
            rejection_reason=rejection_reason,
        )

        # Update confidence calibrator
        self.calibrator.record_outcome(
            agent_type=task.agent_type,
            task_type=task.task_type,
            predicted_confidence=task.confidence or 0.5,
            was_approved=fb_type != FeedbackType.REJECTED,
            was_edited=fb_type == FeedbackType.APPROVED_WITH_EDIT,
        )

        return {
            "task_id": task_id,
            "feedback_type": feedback_type,
            "learned": learned,
        }

    # --- Briefing Generation ---

    async def generate_briefing(self, company_id: UUID) -> dict:
        """Generate the daily CEO briefing.

        Collects all agent activity and produces a summary.
        """
        # Get recent tasks for this company
        recent_tasks = self.task_store.get_by_company(
            str(company_id), limit=50
        )

        # Separate by status
        completed = [t for t in recent_tasks if t.status == TaskStatus.COMPLETED]
        pending = [t for t in recent_tasks if t.status == TaskStatus.QUEUED]
        failed = [t for t in recent_tasks if t.status == TaskStatus.FAILED]

        # Format agent reports
        agent_reports = []
        for task in completed[-10:]:  # Last 10 completed tasks
            agent_reports.append({
                "agent": task.agent_type,
                "task": task.task_type,
                "status": "completed",
                "confidence": task.confidence,
            })

        # Generate briefing via CEO agent
        ceo = self.get_agent(AgentType.CEO)
        brain = CompanyBrain(company_id)
        context = await brain.get_context_for_task(
            task_type="daily_briefing"
        )

        briefing_result = await ceo.execute(
            task_type="daily_briefing",
            input_data={
                "agent_reports": agent_reports,
                "pending_decisions": len(pending),
                "failed_tasks": len(failed),
                "metrics": {},  # TODO: Pull from metrics store
            },
            context=context,
        )

        return {
            "briefing": briefing_result.get("briefing", ""),
            "pending_decisions": len(pending),
            "completed_today": len(completed),
            "failed_today": len(failed),
            "tasks_pending_approval": [
                {
                    "id": t.id,
                    "agent": t.agent_type,
                    "task": t.task_type,
                    "confidence": t.confidence,
                    "content_preview": (
                        t.output_data.get("content", "")[:200]
                        if t.output_data else ""
                    ),
                }
                for t in pending
            ],
        }

    # --- Task Queries ---

    def get_pending_tasks(self, company_id: str) -> list[TaskRecord]:
        """Get all tasks pending human approval."""
        tasks = self.task_store.get_by_company(company_id)
        return [t for t in tasks if t.status == TaskStatus.QUEUED]

    def get_task(self, task_id: str) -> Optional[TaskRecord]:
        """Get a specific task."""
        return self.task_store.get(task_id)
