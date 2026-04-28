"""Marketing Agent — content creation with brand voice."""

from app.agents.base import BaseAgent
from app.config import settings
from app.models.schemas import AgentType


class MarketingAgent(BaseAgent):
    """Handles content creation: blog posts, social media, emails."""

    agent_type = AgentType.MARKETING
    default_model = settings.model_content

    BLOG_POST_SYSTEM = """You are Velora's Marketing Agent for {company_name}.

You write SEO-optimized blog posts that attract {target_audience} and position
{company_name} as an authority in {industry}.

BRAND VOICE:
- Tone: {voice_tone}
- Style: {voice_description}
- NEVER use these words: {prohibited_words}

CURRENT GOALS:
{goals}

Return valid JSON with: title, meta_description, body (markdown), primary_keyword,
secondary_keywords, estimated_reading_time, confidence_notes"""

    SOCIAL_POST_SYSTEM = """You are Velora's Marketing Agent for {company_name}.

You write engaging social media posts for {platform}.

BRAND VOICE: {voice_tone} — {voice_description}
TARGET AUDIENCE: {target_audience}
NEVER use: {prohibited_words}

Return valid JSON with: content, hashtags, platform, suggested_time"""

    async def execute(self, task_type: str, input_data: dict, context: dict) -> dict:
        """Execute a marketing task."""
        if task_type == "blog_post":
            return await self._generate_blog_post(input_data, context)
        elif task_type == "social_post":
            return await self._generate_social_post(input_data, context)
        elif task_type == "email":
            return await self._generate_email(input_data, context)
        else:
            raise ValueError(f"Unknown marketing task: {task_type}")

    async def _generate_blog_post(self, input_data: dict, context: dict) -> dict:
        """Generate a blog post."""
        system = self.BLOG_POST_SYSTEM.format(**context)
        topic = input_data.get("topic", "")

        response = await self.generate(
            system=system,
            user=f"Write a blog post about: {topic}\n\nLength: 800-1200 words.",
        )

        # Run QA
        qa = await self.run_qa(response, context)

        return {
            "content": response,
            "task_type": "blog_post",
            "qa_result": qa.model_dump(),
            "confidence": qa.composite_confidence,
        }

    async def _generate_social_post(self, input_data: dict, context: dict) -> dict:
        """Generate a social media post."""
        platform = input_data.get("platform", "twitter")
        topic = input_data.get("topic", "")

        system = self.SOCIAL_POST_SYSTEM.format(platform=platform, **context)

        response = await self.generate(
            system=system,
            user=f"Write a {platform} post about: {topic}",
            model=settings.model_routine,  # Use Haiku for social posts
        )

        qa = await self.run_qa(response, context)

        return {
            "content": response,
            "task_type": "social_post",
            "platform": platform,
            "qa_result": qa.model_dump(),
            "confidence": qa.composite_confidence,
        }

    async def _generate_email(self, input_data: dict, context: dict) -> dict:
        """Generate an email newsletter."""
        topic = input_data.get("topic", "")

        response = await self.generate(
            system=f"You are Velora's Marketing Agent for {context.get('company_name', '')}. Write an email newsletter.",
            user=f"Topic: {topic}\n\nBrand voice: {context.get('voice_tone', 'professional')}",
        )

        qa = await self.run_qa(response, context)

        return {
            "content": response,
            "task_type": "email",
            "qa_result": qa.model_dump(),
            "confidence": qa.composite_confidence,
        }
