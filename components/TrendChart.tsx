"use client";

import type { InterestPoint, TrendDirection } from "@/lib/types";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

function directionLabel(d: TrendDirection): string {
  if (d === "rising") return "Rising interest";
  if (d === "declining") return "Declining interest";
  return "Mostly flat";
}

export function TrendChart({
  data,
  direction,
}: {
  data: InterestPoint[];
  direction: TrendDirection;
}) {
  if (!data.length) {
    return (
      <div className="rounded-xl border border-dashed border-zinc-300 bg-zinc-50/80 p-8 text-center text-sm text-zinc-600 dark:border-zinc-700 dark:bg-zinc-900/40 dark:text-zinc-400">
        No Google Trends time series returned for this query. Try a broader or more
        common keyword phrase.
      </div>
    );
  }

  const chartData = data.map((p) => ({ ...p }));

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-zinc-600 dark:text-zinc-400">
        <span className="font-medium text-zinc-800 dark:text-zinc-200">
          {directionLabel(direction)}
        </span>
        <span className="text-xs uppercase tracking-wide text-zinc-500">
          Relative interest (0–100)
        </span>
      </div>
      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" className="stroke-zinc-200 dark:stroke-zinc-800" />
            <XAxis
              dataKey="date"
              tick={{ fontSize: 11 }}
              minTickGap={16}
              tickFormatter={(v) => String(v).slice(5)}
            />
            <YAxis width={32} tick={{ fontSize: 11 }} domain={[0, "auto"]} />
            <Tooltip
              contentStyle={{
                borderRadius: 12,
                borderColor: "#e4e4e7",
                fontSize: 12,
              }}
              labelFormatter={(label) => String(label)}
            />
            <Line
              type="monotone"
              dataKey="value"
              stroke="#059669"
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
