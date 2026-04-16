import { SearchBar } from "@/components/SearchBar";

export default function Home() {
  return (
    <div className="flex min-h-full flex-1 flex-col bg-gradient-to-b from-zinc-50 to-white dark:from-zinc-950 dark:to-black">
      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col items-center justify-center px-4 py-20 text-center">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-emerald-700 dark:text-emerald-400">
          MVP
        </p>
        <h1 className="mt-3 text-4xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50 sm:text-5xl">
          Market Signal Engine
        </h1>
        <p className="mt-4 max-w-xl text-lg leading-relaxed text-zinc-600 dark:text-zinc-400">
          Turn a rough idea into{" "}
          <span className="font-medium text-zinc-800 dark:text-zinc-200">search demand</span>,{" "}
          <span className="font-medium text-zinc-800 dark:text-zinc-200">review &amp; comment pain</span>, and{" "}
          <span className="font-medium text-zinc-800 dark:text-zinc-200">plain-language desires</span>{" "}
          — with an opportunity score you can sanity-check in minutes.
        </p>
        <div className="mt-10 w-full">
          <SearchBar />
        </div>
        <p className="mt-10 max-w-lg text-xs leading-relaxed text-zinc-500 dark:text-zinc-500">
          Runs against a local FastAPI service: Google Trends + suggest, plus file-based reviews
          / YouTube comments / forum JSON you control. No database, no auth, no LLM.
        </p>
        <p className="mt-4 text-xs text-zinc-500">
          Stack reminder: start API with{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 font-mono text-[11px] dark:bg-zinc-900">
            uvicorn main:app --reload
          </code>{" "}
          from{" "}
          <code className="rounded bg-zinc-100 px-1 py-0.5 font-mono text-[11px] dark:bg-zinc-900">
            services/market_api
          </code>
          , then <span className="font-medium text-emerald-700 dark:text-emerald-400">npm run dev</span> for this UI.
        </p>
      </main>
    </div>
  );
}
