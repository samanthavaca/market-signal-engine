"use client";

import { InsightCard, MeterRow } from "@/components/InsightCard";
import { QuoteList } from "@/components/QuoteList";
import { TrendChart } from "@/components/TrendChart";
import type { AnalyzeResponse, NamedValue } from "@/lib/types";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

function mergeRelated(rq: AnalyzeResponse["demandSignals"]["trends"]["relatedQueries"]): NamedValue[] {
  const top = (rq?.top ?? []).map((r) => ({ query: r.query, value: r.value }));
  const rising = (rq?.rising ?? []).map((r) => ({ query: r.query, value: r.value }));
  const seen = new Set<string>();
  const out: NamedValue[] = [];
  for (const row of [...rising, ...top]) {
    const q = row.query;
    if (!q || seen.has(q)) continue;
    seen.add(q);
    out.push(row);
    if (out.length >= 16) break;
  }
  return out;
}

export function ResultsClient({ query }: { query: string }) {
  const [data, setData] = useState<AnalyzeResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function run() {
      setLoading(true);
      setErr(null);
      setData(null);
      try {
        const res = await fetch("/api/analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query }),
        });
        const json = (await res.json()) as AnalyzeResponse & { error?: string; detail?: string };
        if (!res.ok) {
          throw new Error(json.detail || json.error || `Request failed (${res.status})`);
        }
        if (!cancelled) setData(json);
      } catch (e) {
        if (!cancelled) {
          setErr(e instanceof Error ? e.message : "Something went wrong.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    if (query.trim()) void run();
    else {
      setLoading(false);
      setErr("Empty search. Go back and enter a topic.");
    }
    return () => {
      cancelled = true;
    };
  }, [query]);

  const relatedFromTrends = useMemo(
    () => (data ? mergeRelated(data.demandSignals.trends.relatedQueries) : []),
    [data],
  );

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-16 text-center text-zinc-600 dark:text-zinc-400">
        <p className="text-lg font-medium text-zinc-900 dark:text-zinc-100">
          Pulling demand signals and customer text…
        </p>
        <p className="mt-2 text-sm">Google Trends can take 15–30s when rate limits are tight.</p>
      </div>
    );
  }

  if (err || !data) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center">
        <p className="text-lg font-medium text-red-700 dark:text-red-300">{err || "No data"}</p>
        <p className="mt-3 text-sm text-zinc-600 dark:text-zinc-400">
          Start the API with{" "}
          <code className="rounded bg-zinc-100 px-1.5 py-0.5 text-xs dark:bg-zinc-900">uvicorn main:app --reload</code>{" "}
          from <code className="rounded bg-zinc-100 px-1.5 py-0.5 text-xs dark:bg-zinc-900">services/market_api</code>.
        </p>
        <Link
          href="/"
          className="mt-6 inline-flex rounded-full bg-emerald-600 px-5 py-2 text-sm font-medium text-white hover:bg-emerald-500"
        >
          Back to search
        </Link>
      </div>
    );
  }

  const { demandSignals, opportunityScore, scoreComponents, warnings, meta, sourcesStatus } = data;
  const trends = demandSignals.trends;

  return (
    <div className="mx-auto max-w-5xl space-y-8 px-4 py-10">
      <header className="flex flex-col gap-4 border-b border-zinc-200 pb-8 dark:border-zinc-800 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <Link
            href="/"
            className="text-sm font-medium text-emerald-700 hover:text-emerald-600 dark:text-emerald-400"
          >
            ← New search
          </Link>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
            {data.query}
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-zinc-600 dark:text-zinc-400">
            Customer discovery from search intent, reviews, YouTube-style comments, and forum Q&amp;A — rule-based
            signals for founders (no LLM).
          </p>
          {meta?.sourceMix ? (
            <p className="mt-2 text-xs text-zinc-500">
              Sentences analyzed: {meta.totalSentencesAnalyzed ?? 0} · Records in: {meta.totalRecordsIn ?? 0} · Mix:{" "}
              {Object.entries(meta.sourceMix)
                .map(([k, v]) => `${k}:${v}`)
                .join(", ")}
            </p>
          ) : null}
        </div>
        <div className="rounded-2xl border border-emerald-200/80 bg-emerald-50/80 px-5 py-4 text-right dark:border-emerald-900/60 dark:bg-emerald-950/40">
          <p className="text-xs font-semibold uppercase tracking-wide text-emerald-800 dark:text-emerald-200">
            Opportunity score
          </p>
          <p className="text-4xl font-bold tabular-nums text-emerald-900 dark:text-emerald-50">
            {opportunityScore.score}
          </p>
          <p className="mt-2 max-w-xs text-right text-xs leading-snug text-emerald-900/90 dark:text-emerald-100/90">
            {opportunityScore.explanation}
          </p>
        </div>
      </header>

      {warnings.length ? (
        <div
          className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-950 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-100"
          role="status"
        >
          <p className="font-medium">Heads up</p>
          <ul className="mt-1 list-inside list-disc text-amber-900/90 dark:text-amber-100/90">
            {warnings.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
        </div>
      ) : null}

      {scoreComponents ? (
        <InsightCard
          title="How the score breaks down"
          subtitle="30% search demand · 30% pain · 20% desire · 20% solution dissatisfaction"
        >
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {(
              [
                ["Search demand", scoreComponents.searchDemand],
                ["Pain intensity", scoreComponents.painIntensity],
                ["Desire frequency", scoreComponents.desireFrequency],
                ["Solution dissatisfaction", scoreComponents.solutionDissatisfaction],
              ] as const
            ).map(([label, v]) => (
              <MeterRow key={label} label={label} percent={Math.min(100, v)} />
            ))}
          </div>
        </InsightCard>
      ) : null}

      <InsightCard
        title="Demand signals"
        subtitle="Google Trends + search intent (autocomplete & related phrasing)"
        badge={trends.direction}
      >
        <TrendChart data={trends.interestOverTime} direction={trends.direction} />
        {trends.error ? (
          <p className="mt-3 text-sm text-amber-800 dark:text-amber-200">Trends: {trends.error}</p>
        ) : null}
        {!trends.error && trends.partialNotes && trends.partialNotes.length > 0 ? (
          <ul className="mt-3 list-inside list-disc text-sm text-amber-800/95 dark:text-amber-200/90">
            {trends.partialNotes.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
        ) : null}
        {demandSignals.autocompleteError ? (
          <p className="mt-2 text-xs text-zinc-500">Autocomplete: {demandSignals.autocompleteError}</p>
        ) : null}
      </InsightCard>

      <div className="grid gap-6 lg:grid-cols-3">
        <InsightCard title="Autocomplete-style phrases" subtitle="From Google suggest (unofficial endpoint)">
          {demandSignals.autocomplete.length ? (
            <ul className="space-y-2 text-sm">
              {demandSignals.autocomplete.map((p) => (
                <li
                  key={p.phrase}
                  className="rounded-lg bg-zinc-50 px-3 py-2 dark:bg-zinc-900/60"
                >
                  {p.phrase}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-zinc-500">No suggestions returned.</p>
          )}
        </InsightCard>
        <InsightCard title="Related searches (Trends)" subtitle="Merged rising + top where available">
          {relatedFromTrends.length ? (
            <ul className="space-y-2 text-sm">
              {relatedFromTrends.map((r) => (
                <li
                  key={r.query}
                  className="flex justify-between gap-2 rounded-lg bg-zinc-50 px-3 py-2 dark:bg-zinc-900/60"
                >
                  <span>{r.query}</span>
                  <span className="tabular-nums text-zinc-500">{r.value ?? "—"}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-zinc-500">No related queries.</p>
          )}
        </InsightCard>
        <InsightCard title="Customer questions (heuristic)" subtitle="Question-shaped autocomplete / related text">
          {demandSignals.customerQuestions.length ? (
            <ul className="space-y-2 text-sm">
              {demandSignals.customerQuestions.map((p) => (
                <li key={p.phrase} className="rounded-lg bg-zinc-50 px-3 py-2 dark:bg-zinc-900/60">
                  {p.phrase}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-zinc-500">None detected from current suggestions.</p>
          )}
        </InsightCard>
      </div>

      <InsightCard title="Top regions (Trends)" subtitle="Relative interest where available">
        {trends.regions.length ? (
          <ul className="space-y-2 text-sm">
            {trends.regions.map((r) => (
              <li key={r.region}>
                <MeterRow label={r.region} percent={Math.min(100, r.value)} />
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-zinc-500">No regional breakdown.</p>
        )}
      </InsightCard>

      <InsightCard title="Customer pain points" subtitle="Frustration clusters with supporting lines">
        {data.painPoints.length ? (
          <ul className="space-y-6">
            {data.painPoints.map((p) => (
              <li key={p.label}>
                <MeterRow label={p.label} percent={p.percent} count={p.count} />
                {p.examples?.length ? (
                  <ul className="mt-2 space-y-1 border-l-2 border-zinc-200 pl-3 text-xs text-zinc-600 dark:border-zinc-700 dark:text-zinc-400">
                    {p.examples.map((ex) => (
                      <li key={ex.slice(0, 40)}>“{ex}”</li>
                    ))}
                  </ul>
                ) : null}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-zinc-500">No pain clusters — broaden the query or add review/comment JSON.</p>
        )}
      </InsightCard>

      <div className="grid gap-6 lg:grid-cols-2">
        <InsightCard title="Customer desires" subtitle="Explicit want / need language">
          {data.desires.length ? (
            <ul className="space-y-4">
              {data.desires.map((d) => (
                <li key={d.label}>
                  <MeterRow label={d.label} percent={d.percent} count={d.count} />
                  {d.examples?.length ? (
                    <ul className="mt-1 space-y-1 pl-2 text-xs text-zinc-600 dark:text-zinc-400">
                      {d.examples.map((ex) => (
                        <li key={ex.slice(0, 36)}>“{ex}”</li>
                      ))}
                    </ul>
                  ) : null}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-zinc-500">No desire phrases detected.</p>
          )}
        </InsightCard>
        <InsightCard title="Jobs to be done" subtitle="What people are trying to accomplish">
          {data.jobsToBeDone.length ? (
            <ol className="list-decimal space-y-3 pl-5 text-sm leading-relaxed text-zinc-800 dark:text-zinc-100">
              {data.jobsToBeDone.map((j) => (
                <li key={j.statement}>
                  <span>{j.statement}</span>
                  <span className="ml-2 text-xs text-zinc-500">{j.percent}% · ×{j.count}</span>
                  {j.examples?.length ? (
                    <p className="mt-1 text-xs italic text-zinc-500">e.g. “{j.examples[0]?.slice(0, 120)}…”</p>
                  ) : null}
                </li>
              ))}
            </ol>
          ) : (
            <p className="text-sm text-zinc-500">No JTBD-style statements detected.</p>
          )}
        </InsightCard>
      </div>

      <InsightCard
        title="Existing solution complaints"
        subtitle="Gaps, UX issues, trust — especially from reviews & comments"
      >
        {data.solutionComplaints.length ? (
          <ul className="space-y-5">
            {data.solutionComplaints.map((s) => (
              <li key={s.label}>
                <MeterRow label={s.label} percent={s.percent} count={s.count} />
                {s.examples?.length ? (
                  <ul className="mt-2 space-y-1 border-l-2 border-amber-200/80 pl-3 text-xs text-zinc-600 dark:border-amber-900/50 dark:text-zinc-400">
                    {s.examples.map((ex) => (
                      <li key={ex.slice(0, 40)}>“{ex}”</li>
                    ))}
                  </ul>
                ) : null}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-zinc-500">No solution complaint clusters.</p>
        )}
      </InsightCard>

      <InsightCard title="Current alternatives & workarounds" subtitle="What people say they use instead">
        {data.alternatives.length ? (
          <ul className="space-y-3">
            {data.alternatives.map((a) => (
              <li key={a.workaround}>
                <MeterRow label={a.workaround} percent={a.percent} count={a.count} />
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-zinc-500">No workaround patterns.</p>
        )}
      </InsightCard>

      <InsightCard title="Emotional signals" subtitle="Strength is scaled within this sample (0–100)">
        {data.emotions.length ? (
          <div className="grid gap-4 sm:grid-cols-2">
            {data.emotions.map((e) => (
              <div key={e.emotion}>
                <MeterRow label={e.emotion} percent={e.strength} count={e.count} />
                {e.examples?.length ? (
                  <p className="mt-1 pl-1 text-xs text-zinc-500">“{e.examples[0]?.slice(0, 140)}…”</p>
                ) : null}
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-zinc-500">No dominant emotions.</p>
        )}
      </InsightCard>

      <InsightCard title="High-signal customer quotes" subtitle="Pain, desire, or product complaint — for copy & product decisions">
        <QuoteList quotes={data.quotes} />
      </InsightCard>

      <InsightCard title="Sources used this run" subtitle="Modular pipeline — extend with live APIs when ready">
        <ul className="space-y-2 text-sm">
          {sourcesStatus.map((s) => (
            <li key={s.id ?? "?"} className="rounded-lg bg-zinc-50 px-3 py-2 dark:bg-zinc-900/60">
              <span className="font-medium capitalize">{s.id}</span>: {s.recordsContributing ?? 0} snippets
              {s.error ? <span className="ml-2 text-amber-700 dark:text-amber-300">({s.error})</span> : null}
              {s.path ? (
                <span className="mt-1 block truncate text-xs text-zinc-500" title={s.path}>
                  {s.path}
                </span>
              ) : null}
            </li>
          ))}
        </ul>
      </InsightCard>
    </div>
  );
}
