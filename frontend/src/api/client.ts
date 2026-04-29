import type {
  ConsistencyPreview,
  LlmAnswer,
  ProductDetailResponse,
  ProductListResponse,
  SummaryStats
} from "./types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {})
    },
    ...init
  });

  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    const message = payload?.error?.message ?? `Request failed with status ${response.status}`;
    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

export function getSummary() {
  return request<SummaryStats>("/dashboard/summary");
}

export function getProducts(params: Record<string, string | number | Array<string> | undefined>) {
  const searchParams = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === "") {
      return;
    }
    if (Array.isArray(value)) {
      value.forEach((item) => {
        if (item) {
          searchParams.append(key, item);
        }
      });
      return;
    }
    searchParams.set(key, String(value));
  });
  return request<ProductListResponse>(`/products?${searchParams.toString()}`);
}

export function getProductDetail(productId: string) {
  return request<ProductDetailResponse>(`/products/${productId}`);
}

export function getConsistencyPreview(productId: string, simThreshold: number, topn: number) {
  return request<ConsistencyPreview>(
    `/products/${productId}/consistency-preview?sim_threshold=${simThreshold}&topn=${topn}`
  );
}

export function askQuestion(productId: string, question: string) {
  return request<LlmAnswer>(`/products/${productId}/qa`, {
    method: "POST",
    body: JSON.stringify({ question, history: [] })
  });
}
