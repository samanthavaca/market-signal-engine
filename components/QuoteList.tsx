import type { CustomerQuote } from "@/lib/types";

export function QuoteList({ quotes }: { quotes: CustomerQuote[] }) {
  if (!quotes.length) {
    return (
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        No high-signal quotes matched this query. Try a broader phrase, add curated JSON under
        services/market_api/data/, or wait if Google Trends is rate-limiting.
      </p>
    );
  }

  return (
    <ul className="space-y-4">
      {quotes.map((q, i) => (
        <li
          key={`${i}-${q.text.slice(0, 24)}`}
          className="border-l-4 border-emerald-500/70 pl-4"
        >
          <p className="text-sm leading-relaxed text-zinc-800 dark:text-zinc-100">
            “{q.text}”
          </p>
          <p className="mt-1 text-xs font-medium uppercase tracking-wide text-zinc-500">
            {q.tag === "pain"
              ? "Pain signal"
              : q.tag === "complaint"
                ? "Solution complaint"
                : "Desire signal"}
          </p>
        </li>
      ))}
    </ul>
  );
}
