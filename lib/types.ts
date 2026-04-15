export type TrendDirection = "rising" | "flat" | "declining";

export interface InterestPoint {
  date: string;
  value: number;
}

export interface NamedValue {
  query?: string;
  region?: string;
  value: number;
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
}

export interface PainPointInsight {
  label: string;
  count: number;
  percent: number;
}

export interface DesireInsight {
  text: string;
  count: number;
  percent: number;
}

export interface JobInsight {
  statement: string;
  count: number;
}

export interface WorkaroundInsight {
  text: string;
  count: number;
  percent: number;
}

export interface EmotionInsight {
  emotion: string;
  strength: number;
  count: number;
}

export interface CustomerQuote {
  text: string;
  tag: "pain" | "desire";
}

export interface RedditInsights {
  totalPosts: number;
  totalComments: number;
  totalSentencesAnalyzed?: number;
  painPoints: PainPointInsight[];
  desires: DesireInsight[];
  jobs: JobInsight[];
  willingnessToPay: { count: number; intensity: number };
  workarounds: WorkaroundInsight[];
  emotions: EmotionInsight[];
  quotes: CustomerQuote[];
  redditError?: string | null;
}

export interface OpportunityScore {
  score: number;
  explanation: string;
}

export interface ScoreComponents {
  trendsStrength: number;
  painIntensity: number;
  desireFrequency: number;
  wtpSignals: number;
}

export interface AnalyzeResponse {
  query: string;
  trends: TrendsPayload;
  reddit: RedditInsights;
  opportunityScore: OpportunityScore;
  scoreComponents?: ScoreComponents;
  warnings: string[];
}

export interface AnalyzeErrorBody {
  error: string;
  detail?: string;
}
