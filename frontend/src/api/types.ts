export type RiskLevel = "critical" | "high" | "middle" | "low" | "safe";

export interface SummaryStats {
  total_products: number;
  total_reviews: number;
  average_risk_score: number;
  risk_distribution: Record<RiskLevel, number>;
  top_risk_product_ids: string[];
  generated_at?: string | null;
  report_updated_at?: string | null;
}

export interface ProductSummary {
  product_id: string;
  cat: string;
  promo_text: string;
  review_count: number;
  total_score: number;
  risk_level: RiskLevel;
  risk_level_label: string;
  confidence: number;
}

export interface ProductListResponse {
  items: ProductSummary[];
  total: number;
  page: number;
  page_size: number;
}

export interface ModuleScore {
  name: string;
  score: number;
  risk_level: RiskLevel;
  risk_level_label: string;
}

export interface ProductDetailResponse {
  product: ProductSummary;
  risk: {
    product_id: string;
    cat: string;
    promo_text: string;
    total_score: number;
    risk_level: RiskLevel;
    risk_level_label: string;
    confidence: number;
    strategy: string;
    llm_insight: string;
    modules: Record<string, unknown>;
  };
  module_breakdown: {
    consistency: ModuleScore;
    spam: ModuleScore;
    price: ModuleScore;
  };
  review_samples: Array<Record<string, unknown>>;
  price_history: Array<Record<string, unknown>>;
  raw_report_item: Record<string, unknown>;
}

export interface ConsistencyPreview {
  product_id: string;
  sim_threshold: number;
  topn: number;
  consistency_score: number;
  risk_level: RiskLevel;
  risk_level_label: string;
  semantic_signal: number;
  semantic_score: number;
  candidates_kept: number;
  weights: Record<string, number>;
  semantic_evidence: Array<Record<string, unknown>>;
}

export interface LlmAnswer {
  product_id: string;
  enabled: boolean;
  answer: string;
  source: string;
}
