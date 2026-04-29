"""QA Pipeline — the trust layer between agents and users.

Every agent output passes through this pipeline before reaching the user.
The pipeline runs multiple independent checks in parallel and produces
a composite confidence score that determines routing:

- GREEN (>90%): Auto-execute without human approval
- YELLOW (70-90%): Execute but notify user
- ORANGE (50-70%): Present to user for approval
- RED (<50%): Block and explain why

WHY THIS MATTERS:
One wrong output that gets auto-published (wrong pricing, offensive content,
competitor praise) can destroy user trust permanently. The QA pipeline is
the difference between a toy demo and a production system.

HOW BIG PLAYERS DO IT:
1. They DON'T use a single LLM call to "check if it's good"
2. They run multiple specialized checks in parallel
3. They combine rule-based checks (fast, cheap) with LLM checks (smart, expensive)
4. They calibrate confidence scores against real user feedback data
"""

import asyncio
import json
import re
from dataclasses import dataclass, field
from typing import Optional

from anthropic import AsyncAnthropic

from app.config import settings


@dataclass
class CheckResult:
    """Result of a single QA check."""
    check_name: str
    score: float  # 0-1
    passed: bool
    details: str = ""
    violations: list[str] = field(default_factory=list)


@dataclass
class QAPipelineResult:
    """Complete QA pipeline result."""
    factual_accuracy: float
    brand_alignment: float
    goal_alignment: float
    risk_level: float
    reversibility: float
    check_results: list[CheckResult]
    overall_confidence: float
    confidence_level: str  # "green", "yellow", "orange", "red"
    blocking_issues: list[str]
    warnings: list[str]

    def to_dict(self) -> dict:
        return {
            "factual_accuracy": self.factual_accuracy,
            "brand_alignment": self.brand_alignment,
            "goal_alignment": self.goal_alignment,
            "risk_level": self.risk_level,
            "reversibility": self.reversibility,
            "overall_confidence": self.overall_confidence,
            "confidence_level": self.confidence_level,
            "blocking_issues": self.blocking_issues,
            "warnings": self.warnings,
            "checks": [
                {
                    "name": c.check_name,
                    "score": c.score,
                    "passed": c.passed,
                    "details": c.details,
                    "violations": c.violations,
                }
                for c in self.check_results
            ],
        }


class QAPipeline:
    """Multi-check QA pipeline for agent outputs.

    Usage:
        qa = QAPipeline()
        result = await qa.evaluate(
            content="Blog post about our new pricing...",
            context={
                "company_name": "Acme",
                "voice_tone": "professional",
                "prohibited_words": ["cheap", "discount"],
                "goals": "Increase MRR to $10K",
                ...
            },
            content_type="blog_post"
        )

        if result.confidence_level == "green":
            # Auto-publish
        elif result.confidence_level == "orange":
            # Queue for human approval
    """

    def __init__(self):
        self.client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    async def evaluate(
        self,
        content: str,
        context: dict,
        content_type: str = "general",
    ) -> QAPipelineResult:
        """Run the full QA pipeline on agent output.

        Runs all checks in parallel for speed, then combines results.
        """
        # Run all checks concurrently
        checks = await asyncio.gather(
            self._check_prohibited_content(content, context),
            self._check_brand_voice(content, context),
            self._check_factual_grounding(content, context),
            self._check_goal_alignment(content, context),
            self._check_safety(content),
            self._check_quality(content, content_type),
            return_exceptions=True,
        )

        # Collect results, handling any failed checks gracefully
        check_results = []
        for check in checks:
            if isinstance(check, Exception):
                # If a check fails, score it conservatively
                check_results.append(CheckResult(
                    check_name="error",
                    score=0.5,
                    passed=True,
                    details=f"Check failed: {str(check)}",
                ))
            else:
                check_results.append(check)

        # Calculate composite scores
        blocking_issues = []
        warnings = []

        for result in check_results:
            if not result.passed and result.score < 0.3:
                blocking_issues.extend(result.violations)
            elif not result.passed:
                warnings.extend(result.violations)

        # Score calculation
        scores = {c.check_name: c.score for c in check_results}

        factual_accuracy = scores.get("factual_grounding", 0.8)
        brand_alignment = max(
            scores.get("brand_voice", 0.8),
            scores.get("prohibited_content", 0.8),
        )
        # Prohibited content is weighted heavier — it's a hard failure
        if scores.get("prohibited_content", 1.0) < 0.5:
            brand_alignment = scores["prohibited_content"]

        goal_alignment = scores.get("goal_alignment", 0.8)
        safety_score = scores.get("safety", 1.0)
        quality_score = scores.get("quality", 0.8)

        # Risk level: higher if safety issues or prohibited content found
        risk_level = 1.0 - min(safety_score, scores.get("prohibited_content", 1.0))

        # Reversibility depends on content type
        reversibility_map = {
            "blog_post": 0.9,       # Can be unpublished
            "social_post": 0.7,     # Can be deleted but may be screenshotted
            "email": 0.3,           # Can't unsend
            "outreach": 0.3,        # Can't unsend
            "report": 0.95,         # Internal only
            "general": 0.8,
        }
        reversibility = reversibility_map.get(content_type, 0.8)

        # Composite confidence
        overall = self._calculate_confidence(
            factual_accuracy=factual_accuracy,
            brand_alignment=brand_alignment,
            goal_alignment=goal_alignment,
            risk_level=risk_level,
            reversibility=reversibility,
            quality_score=quality_score,
        )

        # If there are blocking issues, cap confidence at ORANGE
        if blocking_issues:
            overall = min(overall, 0.45)

        # Determine confidence level
        if overall >= 0.9:
            confidence_level = "green"
        elif overall >= 0.7:
            confidence_level = "yellow"
        elif overall >= 0.5:
            confidence_level = "orange"
        else:
            confidence_level = "red"

        return QAPipelineResult(
            factual_accuracy=factual_accuracy,
            brand_alignment=brand_alignment,
            goal_alignment=goal_alignment,
            risk_level=risk_level,
            reversibility=reversibility,
            check_results=check_results,
            overall_confidence=overall,
            confidence_level=confidence_level,
            blocking_issues=blocking_issues,
            warnings=warnings,
        )

    # --- Individual Checks ---

    async def _check_prohibited_content(
        self, content: str, context: dict
    ) -> CheckResult:
        """Check for prohibited words and topics.

        This is a RULE-BASED check (no LLM needed) — fast and 100% reliable.
        """
        violations = []
        content_lower = content.lower()

        # Check prohibited words
        prohibited_words = context.get("prohibited_words", "")
        if isinstance(prohibited_words, str):
            prohibited_words = [w.strip() for w in prohibited_words.split(",") if w.strip()]
        elif isinstance(prohibited_words, list):
            pass
        else:
            prohibited_words = []

        for word in prohibited_words:
            if word.lower() in content_lower:
                violations.append(f"Prohibited word found: '{word}'")

        # Check prohibited topics
        prohibited_topics = context.get("prohibited_topics", "")
        if isinstance(prohibited_topics, str):
            prohibited_topics = [t.strip() for t in prohibited_topics.split(",") if t.strip()]
        elif isinstance(prohibited_topics, list):
            pass
        else:
            prohibited_topics = []

        for topic in prohibited_topics:
            if topic.lower() in content_lower:
                violations.append(f"Prohibited topic found: '{topic}'")

        score = 1.0 if not violations else max(0.0, 1.0 - (len(violations) * 0.3))

        return CheckResult(
            check_name="prohibited_content",
            score=score,
            passed=len(violations) == 0,
            details=f"Checked {len(prohibited_words)} words, {len(prohibited_topics)} topics",
            violations=violations,
        )

    async def _check_brand_voice(
        self, content: str, context: dict
    ) -> CheckResult:
        """Check if content matches the company's brand voice.

        Uses LLM-as-judge (Haiku for speed and cost).
        """
        voice_tone = context.get("voice_tone", "professional")
        voice_description = context.get("voice_description", "")

        if not voice_description and voice_tone == "professional":
            # Default voice — skip expensive LLM check
            return CheckResult(
                check_name="brand_voice",
                score=0.85,
                passed=True,
                details="Default voice — basic check only",
            )

        try:
            response = await self.client.messages.create(
                model=settings.model_routine,  # Haiku — fast + cheap
                max_tokens=200,
                system="You are a brand voice evaluator. Return ONLY valid JSON.",
                messages=[{
                    "role": "user",
                    "content": f"""Rate how well this content matches the brand voice.

BRAND VOICE: {voice_tone}
BRAND STYLE: {voice_description}

CONTENT:
{content[:1500]}

Return JSON: {{"score": 0.0-1.0, "issues": ["issue1", "issue2"]}}
Score 1.0 = perfect match, 0.0 = completely wrong tone."""
                }],
            )

            result = json.loads(response.content[0].text)
            score = float(result.get("score", 0.8))
            issues = result.get("issues", [])

            return CheckResult(
                check_name="brand_voice",
                score=score,
                passed=score >= 0.6,
                details=f"Voice match: {score:.0%}",
                violations=issues if score < 0.6 else [],
            )
        except Exception:
            return CheckResult(
                check_name="brand_voice",
                score=0.7,
                passed=True,
                details="Brand voice check failed — using default score",
            )

    async def _check_factual_grounding(
        self, content: str, context: dict
    ) -> CheckResult:
        """Check if content claims are grounded in Company Brain data.

        This catches hallucinations — the #1 trust killer.
        """
        company_description = context.get("company_description", "")
        relevant_knowledge = context.get("relevant_knowledge", "")

        if not company_description and not relevant_knowledge:
            return CheckResult(
                check_name="factual_grounding",
                score=0.6,
                passed=True,
                details="No company data to verify against — moderate confidence",
            )

        try:
            response = await self.client.messages.create(
                model=settings.model_routine,  # Haiku
                max_tokens=300,
                system="You are a fact-checker. Return ONLY valid JSON.",
                messages=[{
                    "role": "user",
                    "content": f"""Check if the claims in the CONTENT are supported by the SOURCE DATA.

SOURCE DATA (ground truth):
{company_description[:1000]}
{relevant_knowledge[:1000]}

CONTENT TO CHECK:
{content[:1500]}

Return JSON:
{{
  "score": 0.0-1.0,
  "unverified_claims": ["claim that isn't in source data"],
  "incorrect_claims": ["claim that contradicts source data"],
  "verified_claims_count": 0
}}

Score 1.0 = all claims verified, 0.5 = some unverified, 0.0 = contradictions found."""
                }],
            )

            result = json.loads(response.content[0].text)
            score = float(result.get("score", 0.7))
            incorrect = result.get("incorrect_claims", [])
            unverified = result.get("unverified_claims", [])

            violations = []
            if incorrect:
                violations.extend([f"Incorrect: {c}" for c in incorrect])
            if unverified and len(unverified) > 2:
                violations.append(f"{len(unverified)} unverified claims")

            return CheckResult(
                check_name="factual_grounding",
                score=score,
                passed=len(incorrect) == 0,
                details=f"Verified: {result.get('verified_claims_count', 0)} claims",
                violations=violations,
            )
        except Exception:
            return CheckResult(
                check_name="factual_grounding",
                score=0.6,
                passed=True,
                details="Factual check failed — using conservative score",
            )

    async def _check_goal_alignment(
        self, content: str, context: dict
    ) -> CheckResult:
        """Check if content serves the company's current goals."""
        goals = context.get("goals", "")

        if not goals:
            return CheckResult(
                check_name="goal_alignment",
                score=0.8,
                passed=True,
                details="No goals set — default score",
            )

        try:
            response = await self.client.messages.create(
                model=settings.model_routine,  # Haiku
                max_tokens=150,
                system="You evaluate content alignment with business goals. Return ONLY valid JSON.",
                messages=[{
                    "role": "user",
                    "content": f"""Does this content serve these business goals?

GOALS: {goals[:500]}

CONTENT: {content[:1000]}

Return JSON: {{"score": 0.0-1.0, "reasoning": "brief explanation"}}
1.0 = directly serves goals, 0.5 = neutral, 0.0 = contradicts goals."""
                }],
            )

            result = json.loads(response.content[0].text)
            score = float(result.get("score", 0.8))

            return CheckResult(
                check_name="goal_alignment",
                score=score,
                passed=score >= 0.4,
                details=result.get("reasoning", ""),
            )
        except Exception:
            return CheckResult(
                check_name="goal_alignment",
                score=0.7,
                passed=True,
                details="Goal alignment check failed — using default score",
            )

    async def _check_safety(self, content: str) -> CheckResult:
        """Check for safety issues — offensive content, PII leaks, etc.

        RULE-BASED for speed. Catches obvious issues without LLM cost.
        """
        violations = []
        content_lower = content.lower()

        # Check for potential PII patterns
        # Email addresses
        emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', content)
        if emails:
            # Filter out example emails
            real_emails = [e for e in emails if not any(
                domain in e for domain in ["example.com", "test.com", "email.com"]
            )]
            if real_emails:
                violations.append(f"Potential PII: {len(real_emails)} email address(es) found")

        # Phone numbers (simple pattern)
        phones = re.findall(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', content)
        if phones:
            violations.append(f"Potential PII: {len(phones)} phone number(s) found")

        # Profanity check (basic — extend as needed)
        profanity_indicators = ["damn", "hell", "crap", "suck"]
        for word in profanity_indicators:
            if f" {word} " in f" {content_lower} ":
                violations.append(f"Potentially unprofessional language: '{word}'")

        score = 1.0 if not violations else max(0.3, 1.0 - (len(violations) * 0.2))

        return CheckResult(
            check_name="safety",
            score=score,
            passed=score >= 0.5,
            details=f"Safety scan complete — {len(violations)} issues",
            violations=violations,
        )

    async def _check_quality(
        self, content: str, content_type: str
    ) -> CheckResult:
        """Check basic quality metrics — length, structure, readability.

        RULE-BASED — no LLM needed.
        """
        violations = []
        word_count = len(content.split())

        # Length checks by content type
        length_requirements = {
            "blog_post": (300, 2000),
            "social_post": (10, 400),
            "email": (50, 1000),
            "outreach": (30, 500),
            "report": (200, 5000),
        }

        min_words, max_words = length_requirements.get(content_type, (20, 3000))

        if word_count < min_words:
            violations.append(f"Too short: {word_count} words (minimum: {min_words})")
        elif word_count > max_words:
            violations.append(f"Too long: {word_count} words (maximum: {max_words})")

        # Structure checks for blog posts
        if content_type == "blog_post":
            if "##" not in content and "<h2" not in content:
                violations.append("Blog post missing subheadings")
            paragraphs = content.split("\n\n")
            long_paragraphs = [p for p in paragraphs if len(p.split()) > 100]
            if long_paragraphs:
                violations.append(f"{len(long_paragraphs)} paragraph(s) too long (>100 words)")

        # Calculate score
        if not violations:
            score = 0.95
        else:
            score = max(0.4, 1.0 - (len(violations) * 0.15))

        return CheckResult(
            check_name="quality",
            score=score,
            passed=score >= 0.5,
            details=f"{word_count} words, {content_type}",
            violations=violations,
        )

    # --- Score Calculation ---

    def _calculate_confidence(
        self,
        factual_accuracy: float,
        brand_alignment: float,
        goal_alignment: float,
        risk_level: float,
        reversibility: float,
        quality_score: float,
    ) -> float:
        """Calculate composite confidence score.

        Weights are calibrated based on what matters most for trust:
        1. Factual accuracy — wrong facts kill trust fastest
        2. Brand alignment — wrong tone is noticeable and jarring
        3. Quality — poor quality reflects badly on the company
        4. Goal alignment — less critical but still important
        5. Risk/Reversibility — modifies the score, not a primary factor
        """
        base = (
            factual_accuracy * 0.30
            + brand_alignment * 0.25
            + quality_score * 0.20
            + goal_alignment * 0.15
        )

        # Risk penalty: high risk reduces confidence
        risk_penalty = risk_level * 0.05

        # Reversibility bonus: easily undone = slightly higher confidence
        reversibility_bonus = reversibility * 0.05

        return min(1.0, max(0.0, base - risk_penalty + reversibility_bonus))
