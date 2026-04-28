# Velora

AI-powered company operating system for solopreneurs.

## Structure

```
velora/
├── apps/
│   ├── web/          # Next.js 15 frontend (dashboard + landing)
│   └── agents/       # Python FastAPI (AI agent engine)
├── packages/
│   ├── db/           # Drizzle ORM schema + migrations
│   ├── shared/       # Shared TypeScript types
│   └── ui/           # Shared UI components (shadcn/ui)
```

## Getting Started

```bash
pnpm install
pnpm dev:web      # Start Next.js frontend
pnpm dev:agents   # Start Python agent engine
```

## Tech Stack

- **Frontend:** Next.js 15, React, Tailwind CSS, shadcn/ui
- **Agent Engine:** Python, FastAPI, LangGraph, Claude API
- **Database:** Supabase (PostgreSQL + Auth + Storage), Qdrant (vectors), Redis (cache/queue)
- **Auth:** Supabase Auth
- **Payments:** Stripe
