export default function DashboardPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Good morning</h1>
        <p className="text-[var(--muted-foreground)]">
          Here is your daily briefing and pending decisions.
        </p>
      </div>

      {/* Briefing Card */}
      <div className="rounded-lg border border-[var(--border)] bg-[var(--card)] p-6">
        <h2 className="mb-4 text-xl font-semibold">Today&apos;s Briefing</h2>
        <p className="text-[var(--muted-foreground)]">
          Your AI team is being set up. Complete onboarding to receive your
          first briefing.
        </p>
      </div>

      {/* Decision Queue */}
      <div className="rounded-lg border border-[var(--border)] bg-[var(--card)] p-6">
        <h2 className="mb-4 text-xl font-semibold">Decision Queue</h2>
        <p className="text-[var(--muted-foreground)]">
          No pending decisions. Your agents will surface items that need your
          input here.
        </p>
      </div>

      {/* Agent Status */}
      <div className="grid gap-4 md:grid-cols-3">
        {['Marketing Agent', 'CEO Agent', 'Sales Agent'].map((agent) => (
          <div
            key={agent}
            className="rounded-lg border border-[var(--border)] bg-[var(--card)] p-4"
          >
            <div className="flex items-center justify-between">
              <h3 className="font-medium">{agent}</h3>
              <span className="inline-flex items-center rounded-full bg-[var(--muted)] px-2 py-0.5 text-xs text-[var(--muted-foreground)]">
                {agent === 'Sales Agent' ? 'Coming Soon' : 'Setting Up'}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
