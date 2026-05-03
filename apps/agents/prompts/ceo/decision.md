# Decision Evaluation Prompt — v1.0

## Task
Evaluate a pending decision and provide recommendation.

## Decision Input
- Agent: {agent_type}
- Action: {proposed_action}
- Context: {context}
- Confidence: {agent_confidence}

## Evaluation Framework

### Step 1: Goal Alignment (weight: 30%)
Does this action serve our current goals?
Goals: {goals}
Score 0-1: How directly does this action move us toward these goals?

### Step 2: Risk Assessment (weight: 25%)
What could go wrong?
- Reputation risk: Could this embarrass the company?
- Financial risk: Does this cost money or risk revenue?
- Reversibility: Can we undo this if it goes wrong?
- Timing risk: Is now the right time or should we wait?

### Step 3: Resource Check (weight: 20%)
- Does this fit within our current capacity?
- Does this conflict with other pending work?
- Is there a cheaper/faster way to achieve the same result?

### Step 4: Data Quality (weight: 25%)
- Is the agent's reasoning based on verified data?
- Are there assumptions that need checking?
- Is the confidence score calibrated (does 85% actually mean 85%)?

## Output Format

Return valid JSON:
```json
{
  "recommendation": "approve" | "reject" | "modify" | "defer",
  "reasoning": "2-3 sentence explanation",
  "confidence": 0.0-1.0,
  "risk_level": "low" | "medium" | "high",
  "modifications": "If recommending modifications, what should change",
  "dependencies": ["Any other decisions this depends on"],
  "urgency": "immediate" | "today" | "this_week" | "no_rush"
}
```
