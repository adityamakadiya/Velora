# Velora Agent Prompts

This directory contains versioned prompt templates for each agent.
Prompts are the "training" of our agents — they define behavior, quality, and accuracy.

## Structure
```
prompts/
├── marketing/          # Marketing Agent prompts
│   ├── system.md       # Agent identity + rules (Layer 1-2)
│   ├── blog_post.md    # Blog post generation prompt
│   ├── social_post.md  # Social media post prompt
│   └── email.md        # Email newsletter prompt
├── ceo/                # CEO Agent prompts
│   ├── system.md       # Agent identity + rules
│   ├── briefing.md     # Daily briefing prompt
│   └── decision.md     # Decision evaluation prompt
├── sales/              # (Future)
├── finance/            # (Future)
└── shared/             # Shared rules across all agents
    ├── quality.md      # Quality standards
    └── safety.md       # Safety rules
```

## How to Improve Agent Quality
1. Find a bad output
2. Identify WHY it's bad (wrong tone? wrong facts? wrong structure?)
3. Add a rule or example to the relevant prompt file
4. Test against 10 sample outputs
5. If quality improves, bump version
