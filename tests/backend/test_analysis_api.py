from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_dashboard_summary_endpoint():
    response = client.get("/api/dashboard/summary")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total_products"] > 0
    assert "risk_distribution" in payload


def test_product_detail_endpoint():
    products = client.get("/api/products?page_size=1")
    assert products.status_code == 200
    payload = products.json()
    assert payload["items"]
    product_id = payload["items"][0]["product_id"]

    detail = client.get(f"/api/products/{product_id}")
    assert detail.status_code == 200
    detail_payload = detail.json()
    assert detail_payload["product"]["product_id"] == product_id
    assert "raw_report_item" in detail_payload


def test_consistency_preview_endpoint():
    products = client.get("/api/products?page_size=1").json()
    product_id = products["items"][0]["product_id"]
    response = client.get(f"/api/products/{product_id}/consistency-preview?sim_threshold=0.45&topn=5")
    assert response.status_code == 200
    payload = response.json()
    assert payload["product_id"] == product_id
    assert "semantic_evidence" in payload


def test_qa_endpoint_degrades_when_llm_is_disabled():
    products = client.get("/api/products?page_size=1").json()
    product_id = products["items"][0]["product_id"]
    response = client.post(f"/api/products/{product_id}/qa", json={"question": "风险点是什么？", "history": []})
    assert response.status_code == 200
    payload = response.json()
    assert payload["product_id"] == product_id
    assert "answer" in payload
