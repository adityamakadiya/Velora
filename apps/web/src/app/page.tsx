export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-4">
      <div className="max-w-3xl text-center">
        <div className="mb-6 inline-flex items-center rounded-full border border-[var(--border)] bg-[var(--muted)] px-4 py-1.5 text-sm text-[var(--muted-foreground)]">
          Now in Early Access
        </div>

        <h1 className="mb-6 text-5xl font-bold tracking-tight sm:text-7xl">
          Run your entire business in{' '}
          <span className="text-[var(--primary)]">12 minutes</span> a day.
        </h1>

        <p className="mb-8 text-lg text-[var(--muted-foreground)] sm:text-xl">
          Velora deploys AI agents across your marketing, sales, and operations.
          A CEO Agent synthesizes everything into a daily briefing. You just make
          the decisions.
        </p>

        <div className="flex flex-col items-center gap-4 sm:flex-row sm:justify-center">
          <a
            href="/dashboard"
            className="rounded-lg bg-[var(--primary)] px-8 py-3 text-lg font-semibold text-white transition-opacity hover:opacity-90"
          >
            Start Free — 14 Day Trial
          </a>
          <a
            href="#how-it-works"
            className="rounded-lg border border-[var(--border)] px-8 py-3 text-lg font-semibold text-[var(--muted-foreground)] transition-colors hover:bg-[var(--muted)]"
          >
            See How It Works
          </a>
        </div>

        <p className="mt-6 text-sm text-[var(--muted-foreground)]">
          No credit card required. 500+ founders on the waitlist.
        </p>
      </div>
    </main>
  );
}
