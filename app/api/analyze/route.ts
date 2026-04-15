import { NextResponse } from "next/server";
import type { AnalyzeResponse } from "@/lib/types";

const DEFAULT_API = "http://127.0.0.1:8000";

export async function POST(req: Request) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "invalid_json" }, { status: 400 });
  }

  const query =
    typeof body === "object" &&
    body !== null &&
    "query" in body &&
    typeof (body as { query: unknown }).query === "string"
      ? (body as { query: string }).query.trim()
      : "";

  if (!query) {
    return NextResponse.json(
      { error: "empty_query", detail: "Enter an idea or topic to analyze." },
      { status: 400 },
    );
  }

  const base = (process.env.MARKET_API_URL || DEFAULT_API).replace(/\/$/, "");

  try {
    const upstream = await fetch(`${base}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
      cache: "no-store",
    });

    const text = await upstream.text();
    if (!upstream.ok) {
      return NextResponse.json(
        {
          error: "backend_error",
          detail: text.slice(0, 400) || `HTTP ${upstream.status}`,
        },
        { status: 502 },
      );
    }

    const data = JSON.parse(text) as AnalyzeResponse;
    return NextResponse.json(data);
  } catch (e) {
    const message = e instanceof Error ? e.message : "unknown_error";
    return NextResponse.json(
      {
        error: "backend_unreachable",
        detail: `Could not reach Market API at ${base}. ${message}`,
      },
      { status: 503 },
    );
  }
}
