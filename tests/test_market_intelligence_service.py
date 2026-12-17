from services import market_intelligence_service as market


def test_detect_countries_deduplicates_and_limits_results():
    assert market.detect_countries("India, USA, India and Canada") == ["IN", "US"]


def test_build_market_analysis_marks_ai_estimates_unverified(monkeypatch):
    monkeypatch.setattr(
        market,
        "analyze",
        lambda project: {
            "tam": "$2B",
            "sam": "$500M",
            "som": "$20M",
            "trends": [{"year": 2025, "market_size_usd_m": 100}],
            "competitors": [{"name": "Example Competitor", "type": "Direct"}],
            "industry_insights": ["Demand is increasing."],
        },
    )
    monkeypatch.setattr(market, "fetch_country_indicators", lambda target: ([], []))

    result = market.build_market_analysis({"target_market": "India"})

    assert result["tam"] == "$2B"
    assert result["competitors"][0]["verified"] is False
    assert result["competitors"][0]["data_status"] == market.AI_STATUS
    assert result["source_metadata"]["estimates"]["verified"] is False


def test_fetch_country_indicators_can_be_disabled(monkeypatch):
    monkeypatch.setenv("WORLD_BANK_ENABLED", "false")
    indicators, warnings = market.fetch_country_indicators("India")
    assert indicators == []
    assert warnings
