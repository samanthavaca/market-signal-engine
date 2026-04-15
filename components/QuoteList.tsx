import type { CustomerQuote } from "@/lib/types";

export function QuoteList({ quotes }: { quotes: CustomerQuote[] }) {
  if (!quotes.length) {
    return (
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        No strong pain or desire quotes surfaced in the sampled threads. Try a different
        phrasing or ensure Reddit credentials are configured.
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
            {q.tag === "pain" ? "Pain signal" : "Desire signal"}
          </p>
        </li>
      ))}
    </ul>
  );
}
