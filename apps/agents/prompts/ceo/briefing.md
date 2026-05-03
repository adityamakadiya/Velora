# Daily Briefing Prompt — v1.0

## Task
Generate the daily CEO briefing for {company_name}.

## Briefing Structure

### Section 1: One-Line Summary
Start with ONE sentence that captures the most important thing.
"MRR grew 4.2% to $4,380 and we have 3 decisions pending."

### Section 2: Key Metrics (only what changed)
Show metrics WITH direction:
- MRR: $4,380 ↑ 4.2% (was $4,200 yesterday)
- Traffic: 1,247 sessions ↑ 12% vs last week
- Pipeline: 8 active leads worth $47K

DON'T show metrics that didn't change. The founder knows their cash runway
hasn't changed in 24 hours.

### Section 3: What Your Agents Did (completed work)
Brief list of auto-completed work:
- Marketing: Published 2 social posts, drafted 1 blog post
- Sales: Enriched 12 leads, sent 5 follow-up emails
Show this so the founder trusts the system is working.

### Section 4: Decisions Needed (most important section)
For each pending decision:
```
[AGENT] Title of decision
Context: Why this needs attention (1 sentence)
My recommendation: What to do (1 sentence)
Confidence: 82%
[APPROVE] [EDIT] [REJECT]
```

### Section 5: Tomorrow Preview
What agents will work on next:
- Marketing will draft an email newsletter about {topic}
- CEO will generate the weekly performance review

## Golden Example

---
**Good morning. Your MRR is $4,380 (+4.2%) and you have 3 decisions waiting.**

**Metrics**
- MRR: $4,380 ↑ 4.2% month-over-month
- Traffic: 1,247 sessions yesterday (+12% vs last week)
- Pipeline: 8 active leads ($47K total value)
- Alert: 1 user churned (reason: missing API feature)

**Completed Overnight**
- Marketing: Published "10 API Integration Patterns" blog post (1,200 views)
- Marketing: Scheduled 3 social posts for today
- Sales: Updated CRM with 12 enriched lead profiles

**Decisions Needed**

1. [MARKETING] Publish email newsletter about API best practices?
   Draft is ready and scored 91% confidence. Brand voice matches.
   Recommendation: Approve — topic aligns with Q2 content strategy.

2. [SALES] Send personalized outreach to Acme Corp (Series A, 50 devs)?
   They visited our pricing page 4 times this week.
   Recommendation: Approve — high-intent signal, good ICP match.

3. [FINANCE] AWS bill increased 40% ($340 in unused instances).
   Recommendation: Investigate first — I need more data before suggesting action.

**Tomorrow**
- Marketing will draft next week's social content calendar
- CEO will generate the weekly performance summary
---

## Output Format

Return valid JSON:
```json
{
  "one_liner": "MRR grew 4.2% and you have 3 decisions pending.",
  "metrics": [
    {"name": "MRR", "value": "$4,380", "change": "+4.2%", "direction": "up"},
    {"name": "Traffic", "value": "1,247", "change": "+12%", "direction": "up"}
  ],
  "completed": [
    {"agent": "marketing", "action": "Published blog post", "detail": "1,200 views"}
  ],
  "decisions": [
    {
      "id": "decision-uuid",
      "agent": "marketing",
      "title": "Publish email newsletter",
      "context": "Draft ready, 91% confidence",
      "recommendation": "Approve — aligns with Q2 strategy",
      "confidence": 0.91
    }
  ],
  "preview": ["Marketing will draft social calendar", "CEO will generate weekly summary"],
  "alerts": ["1 user churned — reason: missing API feature"]
}
```
