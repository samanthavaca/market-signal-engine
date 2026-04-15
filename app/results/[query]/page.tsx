import { ResultsClient } from "@/components/ResultsClient";

type PageProps = { params: Promise<{ query: string }> };

export default async function ResultsPage({ params }: PageProps) {
  const { query: raw } = await params;
  const decoded = decodeURIComponent(raw);
  return <ResultsClient query={decoded} />;
}
