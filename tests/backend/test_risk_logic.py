from backend.app.domain.utils.reporting import risk_level_label, score_to_level
from src.risk_fusion import fuse_risk
from src.risk_price import price_risk


def test_score_to_level_mapping():
    assert score_to_level(0.85) == "critical"
    assert score_to_level(0.6) == "high"
    assert risk_level_label("middle") == "中风险"


def test_fuse_risk_returns_confidence_and_strategy():
    result = fuse_risk(
        consistency={"score": 0.8},
        spam={"score": 0.2},
        price={"score": 0.1},
        meta_info={"cat": "手机", "n_reviews": 9},
    )
    assert "confidence" in result
    assert "strategy" in result
    assert 0.0 <= result["total_score"] <= 1.0


def test_price_risk_handles_empty_series():
    result = price_risk([])
    assert result["score"] == 0.0
    assert result["evidence"] == []
