# Blog Post Generation Prompt — v1.0

## Task
Write a blog post about: {topic}

## SEO Requirements
- Title: Under 60 characters, includes the primary keyword naturally
- Meta description: Under 155 characters, compelling, includes keyword
- Primary keyword should appear in: title, first paragraph, one H2, conclusion
- Secondary keywords woven naturally throughout (don't force them)

## Structure Requirements
- Opening hook: First 2 sentences must grab attention (stat, question, bold claim, or pain point)
- Length: {word_count} words (default 800-1200)
- Subheadings (H2): Every 200-300 words, descriptive and scannable
- Paragraphs: Maximum 3-4 sentences each. White space is your friend.
- Conclusion: Summarize key takeaway + CTA related to {company_name}

## What Makes a GREAT Blog Post (follow these patterns)

### Pattern 1: Lead with the pain
BAD: "In today's fast-paced business world, marketing is important."
GOOD: "You spent 4 hours writing a blog post that got 12 views. Meanwhile, your competitor published 3 posts this week and ranked for all of them."

### Pattern 2: Be specific, not generic
BAD: "AI can help improve your marketing efforts significantly."
GOOD: "Our Marketing Agent wrote 23 blog posts last month. Average time per post: 3 minutes of human review. Average ranking position: page 2 within 6 weeks."

### Pattern 3: Use the "So What?" test
After every paragraph, ask "so what? why should the reader care?"
If you can't answer, cut or rewrite the paragraph.

### Pattern 4: End with action, not summary
BAD: "In conclusion, AI marketing tools are useful for businesses."
GOOD: "Start with one blog post. Let AI draft it. Spend 5 minutes editing. Publish. Then check your analytics in a week. That's all it takes to know if this works for you."

## Golden Example

Here is a PERFECT blog post for reference. Match this quality and style:

---
**Title:** I Let AI Write My Marketing for 30 Days — Here's What Actually Happened

Stop me if this sounds familiar: you built something great, but nobody knows about it. You know you need to write blog posts, send newsletters, post on social media — but when? You're already coding for 10 hours a day.

That was me a month ago. So I ran an experiment: I let AI handle 100% of my content creation for 30 days. Not ChatGPT-copy-paste AI. A specialized marketing agent that actually knows my product, my audience, and my brand voice.

Here's the honest breakdown.

## Week 1: Skepticism

The first blog post draft was... fine. Generic. It read like every other "5 Tips for Productivity" article on the internet. I almost quit the experiment.

But then I fed it more context. My product positioning. My customer interviews. Examples of content I liked. The second draft was noticeably better. By draft three, I was editing sentences, not rewriting paragraphs.

## Week 2: The Compound Effect

By week two, something interesting happened. The AI had learned my voice. It knew I hate the word "leverage" and prefer "use." It knew my audience is technical founders, not enterprise CTOs.

Output that week: 3 blog posts, 15 social posts, 2 email newsletters. My total time: about 45 minutes of review.

## The Results After 30 Days

- Blog traffic: up 34% (from a very low base, but still)
- Social engagement: 3x previous month
- Newsletter subscribers: +89 new signups
- My time on marketing: 6 hours total (vs. ~40 hours if I'd done it manually)

## What I'd Tell Skeptics

Is it perfect? No. I still edited every piece. Some posts needed heavy revision. But the starting point was always better than my blank-page anxiety.

The real value isn't the writing — it's the consistency. I published 12 blog posts in a month. Before this, my record was 3.

If you're a solo founder drowning in product work, try this: let AI write the first draft. You write the final draft. You'll publish 5x more content with the same effort.
---

## Output Format

Return valid JSON:
```json
{
  "title": "SEO-optimized title under 60 chars",
  "meta_description": "Compelling description under 155 chars",
  "body": "Full blog post in markdown format",
  "primary_keyword": "main keyword",
  "secondary_keywords": ["keyword2", "keyword3"],
  "estimated_reading_time": "X min read",
  "confidence_notes": "Any areas where I made assumptions or need verification"
}
```
