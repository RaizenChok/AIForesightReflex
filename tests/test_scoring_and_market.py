import pytest

from aiforesightreflex.scoring.tafgs import (
    apply_risk_adjustment,
    calculate_margin_score,
    calculate_tafgs,
    calculate_risk_adjustment,
)
from aiforesightreflex.services.market_service import (
    get_segment_weight,
    get_segment_weights,
)
from aiforesightreflex.services.market_map_service import summarize_market_map
from aiforesightreflex.services.financial_service import build_forecast_scenarios
from aiforesightreflex.services.screener_service import (
    JsonPublicCompanyProvider,
    discover_public_companies,
)
from aiforesightreflex.services.eligibility_service import validate_public_company


@pytest.mark.parametrize(
    ("operating_margin", "expected_score"),
    [
        (40.01, 5),
        (40.0, 4),
        (30.0, 4),
        (29.99, 3),
        (20.0, 3),
        (19.99, 2),
        (10.0, 2),
        (9.99, 1),
    ],
)
def test_margin_score_boundaries(operating_margin, expected_score):
    assert calculate_margin_score(operating_margin) == expected_score


def test_tafgs_uses_percentage_point_cagr():
    assert calculate_tafgs(5, 5, 30) == 750.0


def test_risk_adjustment_is_bounded():
    assert apply_risk_adjustment(100, 1.5) == 100.0
    assert apply_risk_adjustment(100, 0.2) == 50.0


def test_component_risk_discounts_are_transparent_and_bounded():
    assert calculate_risk_adjustment({"execution": 0.05, "weak_evidence": 0.10}) == 0.85
    assert calculate_risk_adjustment({"risk": 1.0}) == 0.75


def test_market_map_reports_weighted_coverage_and_gaps():
    summary = summarize_market_map([
        {"role": "Compute", "ai_factory_exposure": 80},
        {"primary_infrastructure_role": "Networking", "ai_factory_exposure": 50,
         "secondary_infrastructure_roles": ["Cooling"]},
    ])
    assert summary["coverage"]["Compute"] == 1
    assert summary["coverage"]["Cooling"] == 1
    assert "Power Infrastructure" in summary["supply_chain_gaps"]


def test_screener_fallback_deduplicates_public_candidates(monkeypatch):
    monkeypatch.delenv("PUBLIC_COMPANY_SCREENER_URL", raising=False)
    candidates = discover_public_companies(limit=100)
    assert len(candidates) == len({item["ticker"] for item in candidates})


def test_json_provider_paginates_and_retries(monkeypatch):
    calls = []

    class Response:
        def __init__(self, companies):
            self.companies = companies

        def raise_for_status(self):
            return None

        def json(self):
            return {"companies": self.companies}

    def fake_get(_endpoint, params, timeout):
        calls.append((params, timeout))
        if len(calls) == 1:
            raise httpx.TimeoutException("temporary")
        if params["page"] == 1:
            return Response([{"ticker": "NVDA"}, {"ticker": "AMD"}])
        return Response([{"ticker": "AMD"}, {"ticker": "INTC"}])

    import httpx
    monkeypatch.setattr("aiforesightreflex.services.screener_service.httpx.get", fake_get)
    candidates = discover_public_companies(
        limit=4,
        provider=JsonPublicCompanyProvider("https://example.test", retries=1, page_size=2),
    )
    assert [item["ticker"] for item in candidates] == ["NVDA", "AMD", "INTC"]
    assert len(calls) == 3
    assert calls[0][1] == 120.0


def test_forecast_scenarios_capture_historical_trends():
    scenarios = build_forecast_scenarios(
        20,
        [{"growth": 30}, {"growth": 10}],
        [{"operating_margin": 25}, {"operating_margin": 20}],
    )
    assert scenarios["base"] == pytest.approx(21.0)
    assert scenarios["inputs"]["average_revenue_growth"] == 20
    assert scenarios["formula_version"] == "historical-trends-v1"


@pytest.mark.parametrize(
    ("candidate", "expected"),
    [
        ({"ticker": "NVDA", "exchange": "NASDAQ", "country": "United States", "is_publicly_listed": True}, True),
        ({"ticker": "NVDA", "exchange": "NMS", "country": "United States", "is_publicly_listed": True}, True),
        ({"ticker": "NVDA", "exchange": "OTC", "country": "United States", "is_publicly_listed": True}, False),
        ({"ticker": "PRIVATE", "exchange": "NYSE", "country": "United States", "is_publicly_listed": False}, False),
    ],
)
def test_public_company_validation(candidate, expected):
    assert validate_public_company(candidate)[0] is expected


def test_default_segment_weights_are_complete():
    weights = get_segment_weights()

    assert set(weights) == {
        "Compute",
        "Networking",
        "Power Infrastructure",
        "Cooling",
        "Engineering & Construction",
    }
    assert sum(weights.values()) == pytest.approx(1.0)
    assert get_segment_weight("Compute") == pytest.approx(0.4)
    assert get_segment_weight("Unknown") == 0.0