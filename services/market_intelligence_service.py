"""Market intelligence with explicit provenance for AI estimates and external data."""
import os
import re
from datetime import datetime, timezone
import requests

from analysis import analyze

AI_STATUS = "ai_generated_estimate"
RETRIEVED_STATUS = "retrieved_from_source"
WORLD_BANK_URL = "https://api.worldbank.org/v2/country/{code}/indicator/{indicator}"
COUNTRIES = {
    "india": "IN", "united states": "US", "usa": "US", "united kingdom": "GB",
    "uk": "GB", "canada": "CA", "australia": "AU", "germany": "DE", "france": "FR",
    "japan": "JP", "china": "CN", "singapore": "SG", "brazil": "BR", "indonesia": "ID",
    "united arab emirates": "AE", "uae": "AE",
}
INDICATORS = {
    "SP.POP.TOTL": "Total population",
    "NY.GDP.PCAP.CD": "GDP per capita (current US$)",
    "IT.NET.USER.ZS": "Individuals using the Internet (% of population)",
}


def detect_countries(target_market):
    text = (target_market or "").lower()
    found = []
    for name, code in COUNTRIES.items():
        if re.search(rf"\b{re.escape(name)}\b", text) and code not in found:
            found.append(code)
    return found[:2]


def fetch_country_indicators(target_market, timeout=None):
    if os.getenv("WORLD_BANK_ENABLED", "true").strip().lower() != "true":
        return [], ["External data retrieval is disabled."]
    codes = detect_countries(target_market)
    if not codes:
        return [], ["No supported country was named in the target market; no country indicators were retrieved."]
    timeout = float(timeout or os.getenv("EXTERNAL_API_TIMEOUT", "5"))
    indicators, warnings = [], []
    for code in codes:
        for indicator, label in INDICATORS.items():
            url = WORLD_BANK_URL.format(code=code, indicator=indicator)
            request_url = url + "?format=json&mrnev=1"
            try:
                response = requests.get(request_url, timeout=timeout)
                response.raise_for_status()
                payload = response.json()
                records = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
                row = next((item for item in records if item and item.get("value") is not None), None)
                if row is None:
                    warnings.append(f"No recent value was available for {label} ({code}).")
                    continue
                indicators.append({
                    "indicator": label, "indicator_code": indicator,
                    "country": row.get("country", {}).get("value", code),
                    "year": row.get("date"), "value": row.get("value"),
                    "source_name": "World Bank Open Data", "source_url": request_url,
                    "retrieved_at": datetime.now(timezone.utc).isoformat(),
                    "data_status": RETRIEVED_STATUS,
                    # Retrieved from the named source; not independently audited.
                    "source_retrieved": True,
                })
            except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
                warnings.append(f"Could not retrieve {label} for {code}.")
    return indicators, warnings


def build_market_analysis(project):
    result = analyze(project)
    competitors = []
    for item in result.get("competitors") or []:
        if not isinstance(item, dict) or not str(item.get("name") or "").strip():
            continue
        competitor = {key: str(item.get(key) or "Unknown") for key in ("name", "type", "market_share", "revenue", "growth", "risk")}
        competitor.update(data_status=AI_STATUS, verified=False)
        competitors.append(competitor)
    if not competitors:
        raise RuntimeError("Market analysis returned no usable competitors.")
    trends = []
    for item in result.get("trends") or []:
        if not isinstance(item, dict):
            continue
        year, size = item.get("year"), item.get("market_size_usd_m")
        try:
            year, size = int(year), float(size)
        except (TypeError, ValueError):
            continue
        if 1900 <= year <= 2200 and size >= 0:
            trends.append({"year": year, "market_size_usd_m": size})
    insights = result.get("industry_insights")
    if not isinstance(insights, list):
        insights = []
    insights = [str(x).strip() for x in insights if str(x).strip()]
    for key in ("tam", "sam", "som"):
        if not isinstance(result.get(key), (str, int, float)) or not str(result[key]).strip():
            raise RuntimeError(f"Market analysis returned an invalid {key.upper()} estimate.")
    indicators, warnings = fetch_country_indicators(project.get("target_market"))
    generated_at = datetime.now(timezone.utc).isoformat()
    metadata = {
        "estimates": {
            "fields": ["tam", "sam", "som", "trends", "competitors", "industry_insights"],
            "source_name": "Google Gemini (model-generated)", "source_url": None,
            "generated_at": generated_at, "data_status": AI_STATUS, "verified": False,
        },
        "external_indicators": indicators, "warnings": warnings,
        "disclaimer": "Market sizes, trends, competitor figures and insights are AI-generated estimates and have not been independently verified. Country indicators are contextual data, not direct measurements of this project's market.",
    }
    return {
        "tam": str(result["tam"]), "sam": str(result["sam"]), "som": str(result["som"]),
        "trends": trends, "competitors": competitors,
        "industry_insights": insights, "source_metadata": metadata,
    }


def save_market_analysis(cur, project_id, result):
    import json
    cur.execute("""
        INSERT INTO market_analysis_reports
        (project_id, tam, sam, som, market_trends, competitor_details, industry_insights, source_metadata)
        VALUES (%s,%s,%s,%s,%s::jsonb,%s::jsonb,%s::jsonb,%s::jsonb)
        RETURNING report_id, generated_at
    """, (
        project_id, result["tam"], result["sam"], result["som"],
        json.dumps(result["trends"]), json.dumps(result["competitors"]),
        json.dumps(result["industry_insights"]), json.dumps(result["source_metadata"]),
    ))
    return cur.fetchone()


def get_latest_market_analysis(cur, project_id):
    cur.execute("""
        SELECT report_id, tam, sam, som, market_trends, competitor_details,
               industry_insights, source_metadata, generated_at
        FROM market_analysis_reports WHERE project_id=%s
        ORDER BY generated_at DESC, report_id DESC LIMIT 1
    """, (project_id,))
    row = cur.fetchone()
    if not row:
        return None
    return dict(zip(("report_id", "tam", "sam", "som", "trends", "competitors", "industry_insights", "source_metadata", "generated_at"), row))
