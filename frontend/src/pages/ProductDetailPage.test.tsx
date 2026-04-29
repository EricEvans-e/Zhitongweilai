import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { ProductDetailPage } from "./ProductDetailPage";

vi.mock("@tanstack/react-query", () => ({
  useQuery: vi
    .fn()
    .mockReturnValueOnce({
      isLoading: false,
      isError: false,
      data: {
        product: {
          product_id: "p1",
          cat: "手机",
          promo_text: "宣传文案",
          review_count: 12,
          total_score: 0.75,
          risk_level: "high",
          risk_level_label: "高风险",
          confidence: 1
        },
        risk: {
          llm_insight: "离线结论",
          strategy: "default"
        },
        module_breakdown: {
          consistency: { score: 0.8 },
          spam: { score: 0.3 },
          price: { score: 0.2 }
        },
        review_samples: [],
        price_history: [],
        raw_report_item: {}
      }
    })
    .mockReturnValueOnce({
      isLoading: false,
      isError: false,
      data: {
        consistency_score: 0.8,
        semantic_signal: 0.4,
        candidates_kept: 3,
        semantic_evidence: []
      }
    })
}));

vi.mock("echarts-for-react", () => ({
  default: () => <div data-testid="chart" />
}));

describe("ProductDetailPage", () => {
  it("renders product detail panels", () => {
    render(
      <MemoryRouter initialEntries={["/products/p1"]}>
        <Routes>
          <Route path="/products/:productId" element={<ProductDetailPage />} />
        </Routes>
      </MemoryRouter>
    );
    expect(screen.getByText("p1")).toBeInTheDocument();
    expect(screen.getByText("AI 智能风控研判")).toBeInTheDocument();
  });
});
