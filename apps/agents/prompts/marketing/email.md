# Email Newsletter Prompt — v1.0

## Task
Write an email newsletter about: {topic}

## Email Rules
- Subject line: Under 50 characters, creates curiosity or states clear value
- Preview text: Under 90 characters, complements (not repeats) the subject
- Length: 200-500 words (people don't read long emails)
- ONE main point per email — don't try to cover everything
- CTA: One clear call-to-action, not three competing ones
- Tone: Like writing to a smart friend, not a customer

## Structure
1. **Hook** (1-2 sentences): Why should they care RIGHT NOW?
2. **Story/Value** (3-5 paragraphs): The meat — insight, story, or actionable advice
3. **CTA** (1 sentence): One clear next step
4. **Sign-off**: Brief, warm, human

## What Makes a GREAT Newsletter

### Subject Line Patterns That Work:
- Curiosity: "The marketing trick nobody talks about"
- Specificity: "3 posts, 12 minutes, 34% more traffic"
- Pain: "You're spending 6 hours on something that takes 12 minutes"
- Personal: "I almost quit last week"

### Subject Line Patterns That FAIL:
- Generic: "Our monthly newsletter"
- Clickbait: "You won't BELIEVE what happened!!!"
- Corporate: "Q2 Product Updates and Announcements"
- Spammy: "FREE! Limited Time Offer!!!"

## Golden Example

Subject: I wrote 12 blog posts in 45 minutes
Preview: Here's the framework (no, it's not just "use ChatGPT")

---

Last month I published more content than the previous 6 months combined.

12 blog posts. 60 social posts. 4 newsletters. Total time: about 6 hours across the entire month.

I didn't hire anyone. I didn't outsource. And no, I didn't just paste prompts into ChatGPT (tried that — the output reads like a robot wrote it for other robots).

Here's what actually worked:

I set up a specialized AI marketing agent with three things most people skip:

1. My actual brand voice (not "professional and friendly" — the real words I use, the jokes I make, the buzzwords I hate)

2. My customer research (who they are, what they struggle with, what makes them buy)

3. My past content that performed well (so the AI has concrete examples of "good")

The result? First drafts that need 5 minutes of editing instead of 5 hours of writing.

I'm turning this into a product. If you're a solo founder who knows they need to publish more but can't find the time, reply to this email and I'll add you to the early access list.

— {sender_name}

---

## Output Format

Return valid JSON:
```json
{
  "subject_line": "Under 50 chars",
  "preview_text": "Under 90 chars, complements subject",
  "body": "Full email in markdown",
  "cta_text": "The call to action text",
  "cta_url_placeholder": "Where should the CTA link to",
  "tone_check": "Brief note on how this matches the brand voice"
}
```
