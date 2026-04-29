import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { DashboardPage } from "./DashboardPage";

vi.mock("@tanstack/react-query", () => ({
  useQuery: vi.fn(({ queryKey }: { queryKey: Array<unknown> }) => {
    const key = String(queryKey[0]);
    if (key === "summary") {
      return {
        isLoading: false,
        isError: false,
        data: {
          total_products: 10,
          total_reviews: 200,
          average_risk_score: 0.42,
          risk_distribution: { critical: 1, high: 2, middle: 3, low: 2, safe: 2 },
          top_risk_product_ids: ["p1"],
          generated_at: "2026-01-01",
          report_updated_at: "2026-01-02"
        }
      };
    }
    if (key === "products") {
      return {
        isLoading: false,
        isError: false,
        data: {
          items: [
            {
              product_id: "p1",
              cat: "手机",
              promo_text: "宣传文案",
              review_count: 12,
              total_score: 0.82,
              risk_level: "critical",
              risk_level_label: "熔断",
              confidence: 1
            }
          ]
        }
      };
    }
    if (key === "dashboard-product-detail") {
      return {
        isLoading: false,
        isError: false,
        data: {
          product: {
            product_id: "p1",
            cat: "手机",
            promo_text: "宣传文案",
            review_count: 12,
            total_score: 0.82,
            risk_level: "critical",
            risk_level_label: "熔断",
            confidence: 1
          },
          risk: {
            llm_insight: "离线研判",
            risk_level_label: "熔断",
            strategy: "default",
            modules: {
              consistency: { score: 0.8 },
              spam: { score: 0.2, stats: {}, template_clusters: [], duplicate_examples: [], short_examples: [], extreme_examples: [] },
              price: { score: 0.1, evidence: [] }
            }
          },
          module_breakdown: {
            consistency: { score: 0.8 },
            spam: { score: 0.2 },
            price: { score: 0.1 }
          },
          price_history: [],
          raw_report_item: {}
        }
      };
    }
    return {
      isLoading: false,
      isError: false,
      data: {
        consistency_score: 0.8,
        semantic_score: 0.7,
        semantic_signal: 0.4,
        candidates_kept: 3,
        semantic_evidence: [],
        weights: {}
      }
    };
  })
}));

vi.mock("echarts-for-react", () => ({
  default: () => <div data-testid="chart" />
}));

describe("DashboardPage", () => {
  it("renders streamlit-like dashboard summary and current product", () => {
    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );
    expect(screen.getByText("智能消费风控天眼控制台")).toBeInTheDocument();
    expect(screen.getAllByText("p1").length).toBeGreaterThan(0);
  });
});
