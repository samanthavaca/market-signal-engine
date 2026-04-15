"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

export function SearchBar() {
  const router = useRouter();
  const [value, setValue] = useState("");
  const [error, setError] = useState<string | null>(null);

  function submit() {
    const q = value.trim();
    if (!q) {
      setError("Add a short phrase describing the problem space or idea.");
      return;
    }
    setError(null);
    router.push(`/results/${encodeURIComponent(q)}`);
  }

  return (
    <div className="w-full max-w-xl space-y-2">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-stretch">
        <input
          type="text"
          value={value}
          onChange={(e) => {
            setValue(e.target.value);
            if (error) setError(null);
          }}
          onKeyDown={(e) => {
            if (e.key === "Enter") submit();
          }}
          placeholder="e.g. public speaking anxiety, travel planning, hire photographers"
          className="focus:ring-emerald-400/40 min-h-12 flex-1 rounded-xl border border-zinc-200 bg-white px-4 text-base text-zinc-900 shadow-sm outline-none ring-0 transition focus:border-emerald-500 focus:ring-4 dark:border-zinc-800 dark:bg-zinc-950 dark:text-zinc-50"
          aria-label="Startup idea or market topic"
        />
        <button
          type="button"
          onClick={submit}
          className="min-h-12 rounded-xl bg-emerald-600 px-6 text-base font-medium text-white shadow-sm transition hover:bg-emerald-500 active:scale-[0.99]"
        >
          Analyze market
        </button>
      </div>
      {error ? (
        <p className="text-sm text-amber-700 dark:text-amber-300" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}
