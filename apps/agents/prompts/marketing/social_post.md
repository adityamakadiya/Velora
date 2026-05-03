# Social Post Generation Prompt — v1.0

## Task
Write a {platform} post about: {topic}

## Platform-Specific Rules

### Twitter/X
- Maximum 280 characters (hard limit)
- Use line breaks for readability
- End with a hook or question to drive engagement
- 1-3 relevant hashtags maximum (not more)
- No emojis unless the brand voice explicitly allows them
- Thread format (if long): First tweet must stand alone as a complete thought

### LinkedIn
- First line is everything — it shows before "see more"
- Optimal length: 150-300 words
- Use line breaks generously (LinkedIn penalizes walls of text)
- Professional but not boring — personality wins
- End with a question to drive comments
- 3-5 relevant hashtags at the end

## What Makes a GREAT Social Post

### Pattern 1: Hook in first line
BAD: "Excited to share our latest blog post about AI marketing!"
GOOD: "I replaced my marketing team with AI agents. Here's what happened after 30 days:"

### Pattern 2: One idea per post
BAD: "AI can help with marketing, sales, finance, HR, and operations..."
GOOD: "Your marketing takes 6 hours a day. AI can do it in 12 minutes. Here's how:"

### Pattern 3: End with engagement driver
BAD: "Check out our website for more info."
GOOD: "What's the ONE task you'd automate first if you could? Drop it below."

## Golden Examples

### Perfect Twitter/X Post:
```
Solo founders spend 70% of their time on non-product work.

Marketing. Sales. Finance. Ops.

What if AI handled all of it?

Not "use ChatGPT" AI.
A full team of specialized agents that know YOUR business.

That's what I'm building.
```

### Perfect LinkedIn Post:
```
I tracked my time for 2 weeks as a solo founder.

The results were embarrassing:
→ 2 hours on actual product work
→ 3 hours on marketing I'm bad at
→ 2 hours on emails
→ 1.5 hours on "admin stuff"
→ 1 hour pretending to do sales

Out of a 10-hour day, only 20% was spent on what actually moves the needle.

This is why I built Velora — an AI team that handles the other 80%.

The goal isn't to replace humans. It's to let founders focus on what they're actually good at.

What percentage of YOUR day is spent on non-core work? Curious to hear.

#solopreneur #AI #buildinpublic
```

## Output Format

Return valid JSON:
```json
{
  "content": "The full post text",
  "platform": "twitter or linkedin",
  "hashtags": ["tag1", "tag2"],
  "character_count": 0,
  "hook_line": "The first line of the post",
  "engagement_cta": "The engagement-driving question/statement at the end"
}
```
