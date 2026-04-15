"use client";

import { InsightCard, MeterRow } from "@/components/InsightCard";
import { QuoteList } from "@/components/QuoteList";
import { TrendChart } from "@/components/TrendChart";
import type { AnalyzeResponse, NamedValue } from "@/lib/types";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

function mergeRelated(rq: AnalyzeResponse["trends"]["relatedQueries"]): NamedValue[] {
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

  const related = useMemo(() => (data ? mergeRelated(data.trends.relatedQueries) : []), [data]);

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-16 text-center text-zinc-600 dark:text-zinc-400">
        <p className="text-lg font-medium text-zinc-900 dark:text-zinc-100">
          Pulling live trends and Reddit discussions…
        </p>
        <p className="mt-2 text-sm">This can take a few seconds.</p>
      </div>
    );
  }

  if (err || !data) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center">
        <p className="text-lg font-medium text-red-700 dark:text-red-300">
          {err || "No data"}
        </p>
        <p className="mt-3 text-sm text-zinc-600 dark:text-zinc-400">
          Start the Python API with{" "}
          <code className="rounded bg-zinc-100 px-1.5 py-0.5 text-xs dark:bg-zinc-900">
            uvicorn main:app --reload
          </code>{" "}
          from <code className="rounded bg-zinc-100 px-1.5 py-0.5 text-xs dark:bg-zinc-900">services/market_api</code> and
          set <code className="rounded bg-zinc-100 px-1.5 py-0.5 text-xs dark:bg-zinc-900">MARKET_API_URL</code> if needed.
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

  const { trends, reddit, opportunityScore, scoreComponents, warnings } = data;
  const redditLocked = reddit.redditError === "reddit_credentials_missing";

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
            Live Google Trends plus Reddit-derived customer language — rule-based signals for
            same-day discovery (not generative AI).
          </p>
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
          subtitle="Weights: 30% trends strength · 30% pain intensity · 20% desire frequency · 20% willingness to pay"
        >
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {(
              [
                ["Trends strength", scoreComponents.trendsStrength],
                ["Pain intensity", scoreComponents.painIntensity],
                ["Desire frequency", scoreComponents.desireFrequency],
                ["WTP signals", scoreComponents.wtpSignals],
              ] as const
            ).map(([label, v]) => (
              <MeterRow key={label} label={label} percent={Math.min(100, v)} />
            ))}
          </div>
        </InsightCard>
      ) : null}

      <InsightCard
        title="Market demand (Google Trends)"
        subtitle="Interest over the last ~3 months where available"
        badge={trends.direction}
      >
        <TrendChart data={trends.interestOverTime} direction={trends.direction} />
        {trends.error ? (
          <p className="mt-3 text-sm text-amber-800 dark:text-amber-200">Trends note: {trends.error}</p>
        ) : null}
      </InsightCard>

      <div className="grid gap-6 lg:grid-cols-2">
        <InsightCard title="Related searches" subtitle="Merged rising + top queries">
          {related.length ? (
            <ul className="space-y-2 text-sm">
              {related.map((r) => (
                <li
                  key={r.query}
                  className="flex items-center justify-between gap-2 rounded-lg bg-zinc-50 px-3 py-2 dark:bg-zinc-900/60"
                >
                  <span className="font-medium text-zinc-800 dark:text-zinc-100">{r.query}</span>
                  <span className="tabular-nums text-zinc-500">{r.value}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-zinc-600 dark:text-zinc-400">No related queries returned.</p>
          )}
        </InsightCard>

        <InsightCard title="Top regions" subtitle="Relative interest by region">
          {trends.regions.length ? (
            <ul className="space-y-2 text-sm">
              {trends.regions.map((r) => (
                <li key={r.region}>
                  <MeterRow label={r.region} percent={Math.min(100, r.value)} />
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-zinc-600 dark:text-zinc-400">No regional breakdown returned.</p>
          )}
        </InsightCard>
      </div>

      <InsightCard
        title="Pain points (from Reddit)"
        subtitle={
          redditLocked
            ? "Reddit not queried — add API credentials in services/market_api/.env"
            : `Sampled ${reddit.totalPosts} posts · ${reddit.totalComments} comments`
        }
      >
        {reddit.painPoints.length ? (
          <div className="space-y-3">
            {reddit.painPoints.map((p) => (
              <MeterRow key={p.label} label={p.label} percent={p.percent} count={p.count} />
            ))}
          </div>
        ) : (
          <p className="text-sm text-zinc-600 dark:text-zinc-400">
            {redditLocked
              ? "Configure Reddit OAuth (script app) to unlock discussion mining."
              : "No clear pain clusters in this sample — try a more specific problem phrase."}
          </p>
        )}
      </InsightCard>

      <div className="grid gap-6 lg:grid-cols-2">
        <InsightCard title="Customer desires" subtitle="Explicit “I want / need / wish…” language">
          {reddit.desires.length ? (
            <div className="space-y-3">
              {reddit.desires.map((d) => (
                <MeterRow key={d.text} label={d.text} percent={d.percent} count={d.count} />
              ))}
            </div>
          ) : (
            <p className="text-sm text-zinc-600 dark:text-zinc-400">No desire phrases detected.</p>
          )}
        </InsightCard>

        <InsightCard title="Jobs to be done" subtitle="Inferred outcomes people are pursuing">
          {reddit.jobs.length ? (
            <ol className="list-decimal space-y-3 pl-5 text-sm leading-relaxed text-zinc-800 dark:text-zinc-100">
              {reddit.jobs.map((j) => (
                <li key={j.statement}>
                  <span>{j.statement}</span>
                  <span className="ml-2 text-xs text-zinc-500">×{j.count}</span>
                </li>
              ))}
            </ol>
          ) : (
            <p className="text-sm text-zinc-600 dark:text-zinc-400">No JTBD-style phrases detected.</p>
          )}
        </InsightCard>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <InsightCard
          title="Willingness to pay"
          subtitle="Heuristic intensity from pay/buy language"
          badge={`${reddit.willingnessToPay.count} hits`}
        >
          <p className="text-sm text-zinc-700 dark:text-zinc-300">
            Intensity index:{" "}
            <span className="font-semibold tabular-nums">{reddit.willingnessToPay.intensity}</span>{" "}
            (weighted by phrase strength in the rule engine).
          </p>
          {reddit.willingnessToPay.count === 0 ? (
            <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">
              No explicit payment intent language in this slice.
            </p>
          ) : null}
        </InsightCard>

        <InsightCard title="Current solutions & workarounds" subtitle="What people say they use today">
          {reddit.workarounds.length ? (
            <div className="space-y-3">
              {reddit.workarounds.map((w) => (
                <MeterRow key={w.text} label={w.text} percent={w.percent} count={w.count} />
              ))}
            </div>
          ) : (
            <p className="text-sm text-zinc-600 dark:text-zinc-400">No workaround patterns detected.</p>
          )}
        </InsightCard>
      </div>

      <InsightCard title="Emotional signals" subtitle="Strength is scaled within this sample (0–100)">
        {reddit.emotions.length ? (
          <div className="grid gap-4 sm:grid-cols-2">
            {reddit.emotions.map((e) => (
              <MeterRow
                key={e.emotion}
                label={e.emotion}
                percent={e.strength}
                count={e.count}
              />
            ))}
          </div>
        ) : (
          <p className="text-sm text-zinc-600 dark:text-zinc-400">No dominant emotional words found.</p>
        )}
      </InsightCard>

      <InsightCard
        title="Customer quotes"
        subtitle="Verbatim lines that read as pain or desire — useful for product decisions"
      >
        <QuoteList quotes={reddit.quotes} />
      </InsightCard>
    </div>
  );
}
