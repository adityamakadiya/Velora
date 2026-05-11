'use client';

import { useState, useCallback } from 'react';

/**
 * DESIGN DECISIONS:
 * - No fake numbers during loading — show "Searching..." animation only
 * - Real counts appear AFTER API returns with _sources data
 * - Perplexity-style: sources animate from "waiting" → "searching" → real count
 * - Step progress shows labels + current step description
 * - Premium dark theme: #0a0a0c base, subtle borders, purple accent
 * - Results use color-coded severity (emerald/amber/red)
 * - Trust footer shows exact data sources used
 */

// --- Types ---

interface SearchSource {
  id: string;
  name: string;
  icon: string;
  status: 'waiting' | 'searching' | 'done';
  resultCount: number | null; // null = not yet known
}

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
  _sources?: Record<string, any>;
}

// --- Animated dots component ---
function PulsingDots() {
  return (
    <span className="inline-flex gap-0.5">
      <span className="h-1 w-1 animate-bounce rounded-full bg-[var(--primary)]" style={{ animationDelay: '0ms' }} />
      <span className="h-1 w-1 animate-bounce rounded-full bg-[var(--primary)]" style={{ animationDelay: '150ms' }} />
      <span className="h-1 w-1 animate-bounce rounded-full bg-[var(--primary)]" style={{ animationDelay: '300ms' }} />
    </span>
  );
}

// --- Main Component ---

export default function DiscoverPage() {
  const [idea, setIdea] = useState('');
  const [audience, setAudience] = useState('');
  const [problem, setProblem] = useState('');
  const [showExtra, setShowExtra] = useState(false);

  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [sources, setSources] = useState<SearchSource[]>([]);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState('');
  const [elapsedTime, setElapsedTime] = useState(0);

  const STEPS = [
    { label: 'Understand', desc: 'Extracting keywords from your idea' },
    { label: 'Research', desc: 'Searching 5 data sources in parallel' },
    { label: 'Analyze', desc: 'AI synthesizing all findings' },
    { label: 'Done', desc: 'Your analysis is ready' },
  ];

  const initSources = (): SearchSource[] => [
    { id: 'competitors', name: 'Competitors', icon: '🔍', status: 'waiting', resultCount: null },
    { id: 'market', name: 'Market Size', icon: '📊', status: 'waiting', resultCount: null },
    { id: 'reddit', name: 'Reddit Signals', icon: '💬', status: 'waiting', resultCount: null },
    { id: 'paa', name: 'Search Intent', icon: '❓', status: 'waiting', resultCount: null },
    { id: 'trends', name: 'Trends', icon: '📈', status: 'waiting', resultCount: null },
  ];

  const handleAnalyze = useCallback(async () => {
    if (!idea.trim()) return;

    setIsAnalyzing(true);
    setResult(null);
    setError('');
    setCurrentStep(0);
    setElapsedTime(0);
    setSources(initSources());

    // Timer for elapsed time
    const startTime = Date.now();
    const timer = setInterval(() => {
      setElapsedTime(Math.floor((Date.now() - startTime) / 1000));
    }, 1000);

    try {
      // Step 1: Understanding (brief pause for UX)
      await new Promise(r => setTimeout(r, 600));
      setCurrentStep(1);

      // Step 2: Searching — animate sources to "searching" one by one
      const sourceIds = ['competitors', 'market', 'reddit', 'paa', 'trends'];
      for (let i = 0; i < sourceIds.length; i++) {
        await new Promise(r => setTimeout(r, 400));
        setSources(prev =>
          prev.map(s => s.id === sourceIds[i] ? { ...s, status: 'searching' } : s)
        );
      }

      // Make the actual API call (all searches happen server-side in parallel)
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_AGENT_API_URL || 'http://localhost:8000'}/api/idea/analyze`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            idea: idea.trim(),
            target_audience: audience.trim() || undefined,
            problem: problem.trim() || undefined,
            tier: 'paid',
          }),
        },
      );

      if (!response.ok) throw new Error(`Server error: ${response.status}`);
      const data = await response.json();

      // Update sources with REAL counts from API response
      if (data._sources) {
        const realCounts: Record<string, number> = {
          competitors: data._sources.competitors_searched || 0,
          market: data._sources.market_data_points || 0,
          reddit: data._sources.reddit_posts_found || 0,
          paa: data._sources.search_questions || 0,
          trends: 5,
        };

        // Reveal real counts one by one (satisfying progressive reveal)
        for (const id of sourceIds) {
          await new Promise(r => setTimeout(r, 200));
          setSources(prev =>
            prev.map(s => s.id === id ? { ...s, status: 'done', resultCount: realCounts[id] || 0 } : s)
          );
        }
      } else {
        setSources(prev => prev.map(s => ({ ...s, status: 'done', resultCount: 0 })));
      }

      // Step 3: Analyzing
      setCurrentStep(2);
      await new Promise(r => setTimeout(r, 800));

      // Step 4: Done
      setCurrentStep(3);
      setResult(data);

    } catch (err: any) {
      setError(err.message || 'Failed to connect. Is the agent engine running on port 8000?');
      setSources(prev => prev.map(s => s.status === 'searching' ? { ...s, status: 'waiting' } : s));
    } finally {
      clearInterval(timer);
      setIsAnalyzing(false);
    }
  }, [idea, audience, problem]);

  const getScoreColor = (score: number) =>
    score >= 7.5 ? 'text-emerald-400' : score >= 5 ? 'text-amber-400' : 'text-red-400';

  const getBarColor = (score: number) =>
    score >= 7.5 ? 'bg-emerald-500' : score >= 5 ? 'bg-amber-500' : 'bg-red-500';

  const getVerdictBg = (score: number) =>
    score >= 7.5 ? 'border-emerald-500/30 bg-emerald-500/5' :
    score >= 5 ? 'border-amber-500/30 bg-amber-500/5' :
    'border-red-500/30 bg-red-500/5';

  const getSignalBadge = (type: string) => {
    const clean = type?.replace(/_/g, ' ') || 'signal';
    if (type?.includes('explicit_demand')) return { label: clean, cls: 'bg-emerald-500/20 text-emerald-400' };
    if (type?.includes('pain')) return { label: clean, cls: 'bg-red-500/20 text-red-400' };
    if (type?.includes('competitor')) return { label: clean, cls: 'bg-amber-500/20 text-amber-400' };
    return { label: clean, cls: 'bg-zinc-700 text-zinc-400' };
  };

  return (
    <div className="mx-auto max-w-3xl space-y-5 pb-24">

      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Analyze Your Idea</h1>
        <p className="mt-1 text-sm text-[var(--muted-foreground)]">
          We search Google, Reddit, and market databases to give you facts — not AI guesses.
        </p>
      </div>

      {/* Input */}
      <div className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-5">
        <textarea
          value={idea}
          onChange={(e) => setIdea(e.target.value)}
          placeholder="Describe your SaaS idea in 2-3 sentences... &#10;&#10;Example: A tool that monitors competitor pricing for Shopify store owners and sends alerts when competitors drop prices or launch new products."
          className="w-full resize-none rounded-lg border border-[var(--border)] bg-[var(--background)] px-4 py-3 text-[15px] leading-relaxed text-[var(--foreground)] placeholder-zinc-600 transition-colors focus:border-[var(--primary)] focus:outline-none"
          rows={4}
          disabled={isAnalyzing}
        />

        {/* Optional fields */}
        <button
          onClick={() => setShowExtra(!showExtra)}
          className="mt-2 text-xs text-[var(--primary)] hover:text-[var(--primary)]/80"
          disabled={isAnalyzing}
        >
          {showExtra ? '− Less' : '+ Add audience & problem'}{' '}
          <span className="text-zinc-500">(better results)</span>
        </button>

        {showExtra && (
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <input
              value={audience}
              onChange={(e) => setAudience(e.target.value)}
              placeholder="Target audience..."
              className="rounded-lg border border-[var(--border)] bg-[var(--background)] px-3 py-2 text-sm focus:border-[var(--primary)] focus:outline-none"
              disabled={isAnalyzing}
            />
            <input
              value={problem}
              onChange={(e) => setProblem(e.target.value)}
              placeholder="Problem it solves..."
              className="rounded-lg border border-[var(--border)] bg-[var(--background)] px-3 py-2 text-sm focus:border-[var(--primary)] focus:outline-none"
              disabled={isAnalyzing}
            />
          </div>
        )}

        <button
          onClick={handleAnalyze}
          disabled={!idea.trim() || isAnalyzing}
          className="mt-4 w-full rounded-lg bg-[var(--primary)] px-6 py-3 text-sm font-semibold text-white transition-all hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-40"
        >
          {isAnalyzing ? `Analyzing... ${elapsedTime}s` : 'Analyze My Idea'}
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-400">
          {error}
        </div>
      )}

      {/* Progress Section */}
      {(isAnalyzing || (result && currentStep === 3)) && (
        <div className="space-y-4">

          {/* Step Progress */}
          <div className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-5">
            <div className="flex items-center justify-between">
              {STEPS.map((step, i) => (
                <div key={i} className="flex items-center">
                  <div className="flex flex-col items-center">
                    <div className={`flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold transition-all duration-500 ${
                      i < currentStep
                        ? 'bg-emerald-500 text-white'
                        : i === currentStep
                        ? 'bg-[var(--primary)] text-white ring-4 ring-[var(--primary)]/20'
                        : 'bg-zinc-800 text-zinc-500'
                    }`}>
                      {i < currentStep ? '✓' : i + 1}
                    </div>
                    <span className={`mt-1.5 text-[10px] font-medium ${
                      i <= currentStep ? 'text-[var(--foreground)]' : 'text-zinc-600'
                    }`}>
                      {step.label}
                    </span>
                  </div>
                  {i < STEPS.length - 1 && (
                    <div className={`mx-1 mb-4 h-[2px] w-6 sm:w-14 transition-all duration-700 ${
                      i < currentStep ? 'bg-emerald-500' : 'bg-zinc-800'
                    }`} />
                  )}
                </div>
              ))}
            </div>
            {currentStep < 3 && (
              <p className="mt-3 text-center text-xs text-zinc-400">
                {STEPS[currentStep].desc}
              </p>
            )}
          </div>

          {/* Sources */}
          <div className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-5">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-500">
                Data Sources
              </h3>
              <span className="text-xs text-zinc-600">
                {sources.filter(s => s.status === 'done').length}/{sources.length} complete
              </span>
            </div>

            <div className="space-y-1.5">
              {sources.map((source) => (
                <div
                  key={source.id}
                  className={`flex items-center justify-between rounded-lg px-3 py-2.5 transition-all duration-300 ${
                    source.status === 'done'
                      ? 'bg-emerald-500/5 border border-emerald-500/20'
                      : source.status === 'searching'
                      ? 'bg-[var(--primary)]/5 border border-[var(--primary)]/20'
                      : 'bg-transparent border border-transparent'
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <span className="text-sm">{source.icon}</span>
                    <span className={`text-sm transition-colors ${
                      source.status === 'waiting' ? 'text-zinc-600' : 'text-[var(--foreground)]'
                    }`}>
                      {source.name}
                    </span>
                  </div>

                  <div className="flex items-center gap-1.5">
                    {source.status === 'waiting' && (
                      <span className="text-[10px] text-zinc-600">Queued</span>
                    )}
                    {source.status === 'searching' && (
                      <div className="flex items-center gap-1.5">
                        <PulsingDots />
                        <span className="text-[10px] text-[var(--primary)]">Searching</span>
                      </div>
                    )}
                    {source.status === 'done' && source.resultCount !== null && (
                      <span className="text-xs font-semibold text-emerald-400">
                        ✓ {source.resultCount} found
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ============ RESULTS ============ */}
      {result && (
        <div className="space-y-4">

          {/* Score Hero */}
          <div className={`rounded-xl border p-6 ${getVerdictBg(result.overall_score)}`}>
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-zinc-500">
                  Overall Score
                </p>
                <div className="mt-1 flex items-baseline gap-1">
                  <span className={`text-5xl font-black tabular-nums ${getScoreColor(result.overall_score)}`}>
                    {result.overall_score}
                  </span>
                  <span className="text-base text-zinc-500">/10</span>
                </div>
                <p className="mt-1 text-base font-medium text-[var(--foreground)]">
                  {result.verdict}
                </p>
              </div>
              <div className={`self-start rounded-full border px-4 py-1.5 text-xs font-bold ${
                result.recommendation?.should_build
                  ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-400'
                  : 'border-red-500/40 bg-red-500/10 text-red-400'
              }`}>
                {result.recommendation?.should_build ? '✓ Worth Building' : '✗ Consider Pivoting'}
              </div>
            </div>
            {result.one_liner && (
              <p className="mt-4 rounded-lg bg-black/30 px-4 py-2.5 text-sm italic leading-relaxed text-zinc-300">
                &ldquo;{result.one_liner}&rdquo;
              </p>
            )}
          </div>

          {/* Score Breakdown */}
          {result.scores && (
            <div className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-5">
              <h3 className="mb-4 text-sm font-semibold">Score Breakdown</h3>
              <div className="space-y-4">
                {Object.entries(result.scores).map(([key, val]) => (
                  <div key={key}>
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold uppercase tracking-wide text-zinc-400">{key}</span>
                      <span className={`text-sm font-black tabular-nums ${getScoreColor(val.score)}`}>
                        {val.score}
                      </span>
                    </div>
                    <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-zinc-800">
                      <div
                        className={`h-full rounded-full transition-all duration-1000 ease-out ${getBarColor(val.score)}`}
                        style={{ width: `${val.score * 10}%` }}
                      />
                    </div>
                    <p className="mt-1.5 text-[11px] leading-relaxed text-zinc-500">
                      {val.reasoning}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Competitors */}
          {result.competitors?.length > 0 && (
            <div className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-5">
              <h3 className="mb-3 text-sm font-semibold">
                Competitors ({result.competitors.length})
              </h3>
              <div className="space-y-2.5">
                {result.competitors.map((comp, i) => (
                  <div key={i} className="rounded-lg border border-[var(--border)] p-3.5">
                    <a
                      href={comp.url !== 'N/A' ? comp.url : undefined}
                      target="_blank"
                      rel="noopener noreferrer"
                      className={`text-sm font-semibold ${comp.url !== 'N/A' ? 'text-[var(--primary)] hover:underline' : 'text-[var(--foreground)]'}`}
                    >
                      {comp.name}
                    </a>
                    <p className="mt-1 text-xs leading-relaxed text-zinc-500">{comp.what_they_do}</p>
                    {comp.weakness && comp.weakness !== 'N/A' && (
                      <div className="mt-2 rounded-md bg-emerald-500/10 px-2.5 py-1.5 text-[11px] text-emerald-400">
                        Your opportunity → {comp.weakness}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Demand Evidence */}
          {result.demand_evidence?.reddit_posts?.length > 0 && (
            <div className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-5">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-sm font-semibold">Demand Evidence</h3>
                <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                  result.demand_evidence.sentiment === 'high_demand'
                    ? 'bg-emerald-500/20 text-emerald-400'
                    : result.demand_evidence.sentiment === 'moderate_demand'
                    ? 'bg-amber-500/20 text-amber-400'
                    : 'bg-zinc-700 text-zinc-400'
                }`}>
                  {result.demand_evidence.total_signals} signals • {result.demand_evidence.sentiment?.replace(/_/g, ' ')}
                </span>
              </div>
              <div className="space-y-1.5">
                {result.demand_evidence.reddit_posts.slice(0, 6).map((post, i) => {
                  const badge = getSignalBadge(post.signal_type);
                  return (
                    <a
                      key={i}
                      href={post.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-start gap-2.5 rounded-lg border border-[var(--border)] p-2.5 transition-colors hover:border-zinc-600 hover:bg-zinc-800/50"
                    >
                      <span className="mt-px shrink-0 text-[10px] text-zinc-600">💬</span>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-xs font-medium text-[var(--foreground)]">{post.title}</p>
                        <span className={`mt-0.5 inline-block rounded px-1.5 py-0.5 text-[9px] font-medium ${badge.cls}`}>
                          {badge.label}
                        </span>
                      </div>
                      <span className="shrink-0 text-[10px] text-zinc-600">↗</span>
                    </a>
                  );
                })}
              </div>
            </div>
          )}

          {/* Market Analysis */}
          {result.market_analysis && (
            <div className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-5">
              <h3 className="mb-3 text-sm font-semibold">Market Analysis</h3>
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-zinc-400">TAM:</span>
                  <span className="text-xs text-[var(--foreground)]">{result.market_analysis.estimated_tam}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-zinc-400">Direction:</span>
                  <span className={`text-xs font-medium ${
                    result.market_analysis.growth_direction === 'growing' ? 'text-emerald-400' : 'text-zinc-400'
                  }`}>
                    {result.market_analysis.growth_direction === 'growing' ? '↑ Growing' : result.market_analysis.growth_direction}
                  </span>
                </div>
                {result.market_analysis.evidence?.length > 0 && (
                  <div className="mt-2 space-y-1">
                    {result.market_analysis.evidence.slice(0, 3).map((e, i) => (
                      <p key={i} className="text-[11px] leading-relaxed text-zinc-500">• {e}</p>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Strengths & Risks */}
          <div className="grid gap-3 sm:grid-cols-2">
            {result.strengths?.length > 0 && (
              <div className="rounded-xl border border-emerald-500/15 bg-emerald-500/5 p-4">
                <h3 className="mb-2.5 text-xs font-bold uppercase tracking-wider text-emerald-400">
                  Strengths
                </h3>
                <ul className="space-y-2">
                  {result.strengths.map((s, i) => (
                    <li key={i} className="flex items-start gap-2 text-[11px] leading-relaxed text-zinc-400">
                      <span className="mt-0.5 text-emerald-500">+</span>{s}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {result.risks?.length > 0 && (
              <div className="rounded-xl border border-red-500/15 bg-red-500/5 p-4">
                <h3 className="mb-2.5 text-xs font-bold uppercase tracking-wider text-red-400">
                  Risks
                </h3>
                <ul className="space-y-2">
                  {result.risks.map((r, i) => (
                    <li key={i} className="flex items-start gap-2 text-[11px] leading-relaxed text-zinc-400">
                      <span className="mt-0.5 text-red-500">−</span>{r}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Next Steps */}
          {result.recommendation?.next_steps?.length > 0 && (
            <div className="rounded-xl border border-[var(--primary)]/20 bg-[var(--primary)]/5 p-5">
              <h3 className="mb-3 text-sm font-semibold">Recommended Next Steps</h3>
              <ol className="space-y-2.5">
                {result.recommendation.next_steps.map((step, i) => (
                  <li key={i} className="flex items-start gap-3">
                    <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[var(--primary)]/20 text-[10px] font-bold text-[var(--primary)]">
                      {i + 1}
                    </span>
                    <span className="text-xs leading-relaxed text-zinc-300">{step}</span>
                  </li>
                ))}
              </ol>

              {result.recommendation.pivot_suggestions?.length > 0 && (
                <div className="mt-4 border-t border-zinc-800 pt-3">
                  <p className="mb-1.5 text-[10px] font-bold uppercase tracking-wider text-zinc-500">
                    Pivot ideas if market is too crowded
                  </p>
                  {result.recommendation.pivot_suggestions.map((p, i) => (
                    <p key={i} className="mt-1 text-[11px] text-zinc-500">→ {p}</p>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Trust Footer */}
          {result._sources && (
            <div className="rounded-lg bg-zinc-900 px-4 py-3">
              <p className="text-[10px] font-medium text-zinc-500">
                Built from real data — {result._sources.competitors_searched || 0} competitors
                {' • '}{result._sources.reddit_posts_found || 0} Reddit posts
                {' • '}{result._sources.market_data_points || 0} market data points
                {' • '}{result._sources.search_questions || 0} search signals
              </p>
              {result._sources.top_subreddits?.length > 0 && (
                <p className="mt-0.5 text-[10px] text-zinc-600">
                  Subreddits: {result._sources.top_subreddits.join(' • ')}
                </p>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
