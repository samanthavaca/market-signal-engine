export type TrendDirection = "rising" | "flat" | "declining";

export interface InterestPoint {
  date: string;
  value: number;
}

export interface NamedValue {
  query?: string;
  region?: string;
  value?: number;
}

export interface RelatedQueriesBlock {
  top: NamedValue[];
  rising: NamedValue[];
}

export interface TrendsPayload {
  interestOverTime: InterestPoint[];
  direction: TrendDirection;
  relatedQueries: RelatedQueriesBlock;
  regions: { region: string; value: number }[];
  keyword?: string;
  timeframe?: string;
  error: string | null;
  partialNotes?: string[];
}

export interface PhraseItem {
  phrase: string;
}

export interface DemandSignals {
  trends: TrendsPayload;
  autocomplete: PhraseItem[];
  relatedSearches: PhraseItem[];
  customerQuestions: PhraseItem[];
  autocompleteError?: string | null;
}

export interface ExampleInsight {
  label: string;
  count: number;
  percent: number;
  examples: string[];
}

export interface DesireRow {
  label: string;
  count: number;
  percent: number;
  examples: string[];
}

export interface JobRow {
  statement: string;
  count: number;
  percent: number;
  examples: string[];
}

export interface AlternativeRow {
  workaround: string;
  count: number;
  percent: number;
  examples: string[];
}

export interface EmotionRow {
  emotion: string;
  count: number;
  strength: number;
  examples: string[];
}

export interface CustomerQuote {
  text: string;
  tag: "pain" | "desire" | "complaint";
}

export interface OpportunityScore {
  score: number;
  explanation: string;
}

export interface ScoreComponentsV2 {
  searchDemand: number;
  painIntensity: number;
  desireFrequency: number;
  solutionDissatisfaction: number;
}

export interface SourceStatus {
  id?: string;
  recordsContributing?: number;
  error?: string | null;
  path?: string;
  note?: string | null;
}

export interface AnalyzeMeta {
  totalSentencesAnalyzed?: number;
  totalRecordsIn?: number;
  sourceMix?: Record<string, number>;
}

export interface AnalyzeResponse {
  query: string;
  demandSignals: DemandSignals;
  painPoints: ExampleInsight[];
  desires: DesireRow[];
  jobsToBeDone: JobRow[];
  solutionComplaints: ExampleInsight[];
  alternatives: AlternativeRow[];
  emotions: EmotionRow[];
  quotes: CustomerQuote[];
  opportunityScore: OpportunityScore;
  scoreComponents?: ScoreComponentsV2;
  meta?: AnalyzeMeta;
  sourcesStatus: SourceStatus[];
  warnings: string[];
}

export interface AnalyzeErrorBody {
  error: string;
  detail?: string;
}
