'use client';

import { useState } from 'react';

type AnalysisPhase =
  | 'idle'
  | 'extracting'
  | 'searching'
  | 'competitors'
  | 'reddit'
  | 'analyzing'
  | 'complete';

interface AnalysisResult {
  overall_score: number;
  verdict: string;
  scores: Record<string, { score: number; reasoning: string }>;
  competitors: Array<{ name: string; url: string; what_they_do: string; weakness: string }>;
  demand_evidence: {
    total_signals: number;
    reddit_posts: Array<{ title: string; url: string; signal_type: string }>;
    sentiment: string;
  };
  market_analysis: {
    estimated_tam: string;
    growth_direction: string;
    evidence: string[];
  };
  strengths: string[];
  risks: string[];
  recommendation: {
    should_build: boolean;
    next_steps: string[];
    pivot_suggestions: string[];
  };
  one_liner: string;
}

export default function DiscoverPage() {
  const [idea, setIdea] = useState('');
  const [audience, setAudience] = useState('');
  const [problem, setProblem] = useState('');
  const [showExtra, setShowExtra] = useState(false);
  const [phase, setPhase] = useState<AnalysisPhase>('idle');
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [liveData, setLiveData] = useState<any>({});

  const phaseMessages: Record<AnalysisPhase, string> = {
    idle: '',
    extracting: 'Understanding your idea...',
    searching: 'Searching Google for competitors and market data...',
    competitors: 'Found competitors! Scanning Reddit for demand...',
    reddit: 'Found demand signals! Running final analysis...',
    analyzing: 'AI is synthesizing all data into your report...',
    complete: 'Analysis complete!',
  };

  async function handleAnalyze() {
    if (!idea.trim()) return;
    setPhase('extracting');
    setResult(null);
    setLiveData({});

    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_AGENT_API_URL}/api/idea/analyze/stream`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            idea: idea.trim(),
            target_audience: audience.trim(),
            problem: problem.trim(),
            tier: 'paid', // TODO: check actual subscription
          }),
        },
      );

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) return;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const text = decoder.decode(value);
        const lines = text.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ') && line !== 'data: [DONE]') {
            try {
              const data = JSON.parse(line.slice(6));
              setPhase(data.phase as AnalysisPhase);

              if (data.data) {
                setLiveData((prev: any) => ({
                  ...prev,
                  [data.phase]: data.data,
                }));
              }

              if (data.phase === 'complete' && data.result) {
                setResult(data.result);
              }
            } catch {}
          }
        }
      }
    } catch (error) {
      setPhase('idle');
      alert('Analysis failed. Make sure the agent engine is running.');
    }
  }

  function getScoreColor(score: number) {
    if (score >= 7.5) return 'text-green-400';
    if (score >= 5) return 'text-yellow-400';
    return 'text-red-400';
  }

  return (
    <div className="mx-auto max-w-4xl space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold">Discover Your Idea</h1>
        <p className="mt-2 text-[var(--muted-foreground)]">
          Describe your SaaS idea and we&apos;ll analyze it using real market
          data — competitors, demand signals, and market size.
        </p>
      </div>

      {/* Input Section */}
      <div className="rounded-lg border border-[var(--border)] bg-[var(--card)] p-6">
        <div className="space-y-4">
          {/* Main Input */}
          <div>
            <label className="mb-2 block text-sm font-medium">
              What&apos;s your SaaS idea? *
            </label>
            <textarea
              value={idea}
              onChange={(e) => setIdea(e.target.value)}
              placeholder="Example: A tool that helps developers automatically generate API documentation from their codebase, keeping docs always up-to-date..."
              className="w-full rounded-md border border-[var(--border)] bg-[var(--background)] px-4 py-3 text-base text-[var(--foreground)] placeholder-[var(--muted-foreground)] focus:border-[var(--primary)] focus:outline-none focus:ring-1 focus:ring-[var(--primary)]"
              rows={4}
            />
            <p className="mt-1 text-xs text-[var(--muted-foreground)]">
              Be specific — the more detail, the better the analysis.
            </p>
          </div>

          {/* Optional Fields Toggle */}
          <button
            onClick={() => setShowExtra(!showExtra)}
            className="text-sm text-[var(--primary)] hover:underline"
          >
            {showExtra ? '− Hide' : '+ Add'} target audience & problem
            (improves accuracy)
          </button>

          {showExtra && (
            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <label className="mb-1 block text-sm font-medium">
                  Target audience
                </label>
                <input
                  value={audience}
                  onChange={(e) => setAudience(e.target.value)}
                  placeholder="e.g., solo developers at startups"
                  className="w-full rounded-md border border-[var(--border)] bg-[var(--background)] px-3 py-2 text-sm focus:border-[var(--primary)] focus:outline-none"
                />
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium">
                  Problem it solves
                </label>
                <input
                  value={problem}
                  onChange={(e) => setProblem(e.target.value)}
                  placeholder="e.g., API docs are always outdated"
                  className="w-full rounded-md border border-[var(--border)] bg-[var(--background)] px-3 py-2 text-sm focus:border-[var(--primary)] focus:outline-none"
                />
              </div>
            </div>
          )}

          {/* Analyze Button */}
          <button
            onClick={handleAnalyze}
            disabled={!idea.trim() || (phase !== 'idle' && phase !== 'complete')}
            className="w-full rounded-lg bg-[var(--primary)] px-6 py-3 text-lg font-semibold text-white transition-opacity hover:opacity-90 disabled:opacity-50"
          >
            {phase === 'idle' || phase === 'complete'
              ? 'Analyze My Idea'
              : phaseMessages[phase]}
          </button>
        </div>
      </div>

      {/* Live Progress */}
      {phase !== 'idle' && phase !== 'complete' && (
        <div className="rounded-lg border border-[var(--border)] bg-[var(--card)] p-6">
          <div className="space-y-3">
            <div className="flex items-center gap-3">
              <div className="h-3 w-3 animate-pulse rounded-full bg-[var(--primary)]" />
              <span className="text-sm font-medium">
                {phaseMessages[phase]}
              </span>
            </div>

            {/* Show live competitor data as it arrives */}
            {liveData.competitors && (
              <div className="mt-3 space-y-1">
                <p className="text-xs font-medium text-[var(--muted-foreground)]">
                  Competitors found:
                </p>
                {liveData.competitors.slice(0, 3).map((c: any, i: number) => (
                  <p key={i} className="text-sm text-[var(--muted-foreground)]">
                    • {c.name || c.title}
                  </p>
                ))}
              </div>
            )}

            {/* Show live Reddit data */}
            {liveData.reddit && (
              <div className="mt-3 space-y-1">
                <p className="text-xs font-medium text-[var(--muted-foreground)]">
                  Reddit signals:
                </p>
                {liveData.reddit.slice(0, 3).map((p: any, i: number) => (
                  <p key={i} className="text-sm text-[var(--muted-foreground)]">
                    • {p.title?.slice(0, 80)}...
                  </p>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="space-y-6">
          {/* Score Card */}
          <div className="rounded-lg border border-[var(--border)] bg-[var(--card)] p-6">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-2xl font-bold">
                  Score:{' '}
                  <span className={getScoreColor(result.overall_score)}>
                    {result.overall_score}/10
                  </span>
                </h2>
                <p className="mt-1 text-lg text-[var(--muted-foreground)]">
                  {result.verdict}
                </p>
              </div>
              <div
                className={`rounded-full px-4 py-2 text-sm font-bold ${
                  result.recommendation?.should_build
                    ? 'bg-green-500/20 text-green-400'
                    : 'bg-red-500/20 text-red-400'
                }`}
              >
                {result.recommendation?.should_build
                  ? 'Worth Building'
                  : 'Needs Pivot'}
              </div>
            </div>

            {result.one_liner && (
              <p className="mt-4 rounded-md bg-[var(--muted)] p-3 text-sm italic">
                &ldquo;{result.one_liner}&rdquo;
              </p>
            )}
          </div>

          {/* Score Breakdown */}
          {result.scores && (
            <div className="rounded-lg border border-[var(--border)] bg-[var(--card)] p-6">
              <h3 className="mb-4 text-lg font-semibold">Score Breakdown</h3>
              <div className="space-y-3">
                {Object.entries(result.scores).map(([key, val]) => (
                  <div key={key}>
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium capitalize">
                        {key}
                      </span>
                      <span
                        className={`text-sm font-bold ${getScoreColor(val.score)}`}
                      >
                        {val.score}/10
                      </span>
                    </div>
                    <div className="mt-1 h-2 overflow-hidden rounded-full bg-[var(--muted)]">
                      <div
                        className="h-full rounded-full bg-[var(--primary)]"
                        style={{ width: `${val.score * 10}%` }}
                      />
                    </div>
                    <p className="mt-1 text-xs text-[var(--muted-foreground)]">
                      {val.reasoning}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Competitors */}
          {result.competitors && result.competitors.length > 0 && (
            <div className="rounded-lg border border-[var(--border)] bg-[var(--card)] p-6">
              <h3 className="mb-4 text-lg font-semibold">
                Competitors Found ({result.competitors.length})
              </h3>
              <div className="space-y-3">
                {result.competitors.map((comp, i) => (
                  <div
                    key={i}
                    className="rounded-md border border-[var(--border)] p-3"
                  >
                    <div className="flex items-center justify-between">
                      <a
                        href={comp.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="font-medium text-[var(--primary)] hover:underline"
                      >
                        {comp.name}
                      </a>
                    </div>
                    <p className="mt-1 text-sm text-[var(--muted-foreground)]">
                      {comp.what_they_do}
                    </p>
                    {comp.weakness && (
                      <p className="mt-1 text-sm text-green-400">
                        Your opportunity: {comp.weakness}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Demand Evidence */}
          {result.demand_evidence &&
            result.demand_evidence.reddit_posts?.length > 0 && (
              <div className="rounded-lg border border-[var(--border)] bg-[var(--card)] p-6">
                <h3 className="mb-4 text-lg font-semibold">
                  Demand Signals ({result.demand_evidence.total_signals} found)
                </h3>
                <div className="space-y-2">
                  {result.demand_evidence.reddit_posts
                    .slice(0, 5)
                    .map((post, i) => (
                      <a
                        key={i}
                        href={post.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="block rounded-md border border-[var(--border)] p-2 text-sm hover:bg-[var(--muted)]"
                      >
                        <span className="text-[var(--foreground)]">
                          {post.title}
                        </span>
                        <span className="ml-2 rounded bg-[var(--muted)] px-1.5 py-0.5 text-xs text-[var(--muted-foreground)]">
                          {post.signal_type}
                        </span>
                      </a>
                    ))}
                </div>
              </div>
            )}

          {/* Strengths & Risks */}
          <div className="grid gap-4 md:grid-cols-2">
            {result.strengths && (
              <div className="rounded-lg border border-[var(--border)] bg-[var(--card)] p-6">
                <h3 className="mb-3 text-lg font-semibold text-green-400">
                  Strengths
                </h3>
                <ul className="space-y-2">
                  {result.strengths.map((s, i) => (
                    <li
                      key={i}
                      className="text-sm text-[var(--muted-foreground)]"
                    >
                      + {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {result.risks && (
              <div className="rounded-lg border border-[var(--border)] bg-[var(--card)] p-6">
                <h3 className="mb-3 text-lg font-semibold text-red-400">
                  Risks
                </h3>
                <ul className="space-y-2">
                  {result.risks.map((r, i) => (
                    <li
                      key={i}
                      className="text-sm text-[var(--muted-foreground)]"
                    >
                      - {r}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Next Steps */}
          {result.recommendation && (
            <div className="rounded-lg border border-[var(--primary)] bg-[var(--primary)]/10 p-6">
              <h3 className="mb-3 text-lg font-semibold">
                Recommended Next Steps
              </h3>
              <ol className="space-y-2">
                {result.recommendation.next_steps?.map((step, i) => (
                  <li key={i} className="text-sm">
                    <span className="mr-2 font-bold text-[var(--primary)]">
                      {i + 1}.
                    </span>
                    {step}
                  </li>
                ))}
              </ol>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
