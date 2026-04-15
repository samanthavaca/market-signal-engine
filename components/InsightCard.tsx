import type { ReactNode } from "react";

export function InsightCard({
  title,
  subtitle,
  children,
  badge,
}: {
  title: string;
  subtitle?: string;
  children: ReactNode;
  badge?: string;
}) {
  return (
    <section className="rounded-2xl border border-zinc-200/80 bg-white/90 p-5 shadow-sm dark:border-zinc-800 dark:bg-zinc-950/80">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="text-lg font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
            {title}
          </h2>
          {subtitle ? (
            <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">{subtitle}</p>
          ) : null}
        </div>
        {badge ? (
          <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-200">
            {badge}
          </span>
        ) : null}
      </div>
      {children}
    </section>
  );
}

export function MeterRow({
  label,
  percent,
  count,
}: {
  label: string;
  percent: number;
  count?: number;
}) {
  const w = Math.max(0, Math.min(100, percent));
  return (
    <div className="space-y-1">
      <div className="flex items-baseline justify-between gap-2 text-sm">
        <span className="font-medium text-zinc-800 dark:text-zinc-100">{label}</span>
        <span className="tabular-nums text-zinc-500 dark:text-zinc-400">
          {percent.toFixed(1)}%
          {count !== undefined ? ` · ${count}` : ""}
        </span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-zinc-100 dark:bg-zinc-900">
        <div
          className="h-full rounded-full bg-emerald-500/90 transition-all"
          style={{ width: `${w}%` }}
        />
      </div>
    </div>
  );
}
