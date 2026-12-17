from services.pdf_report_service import render_pdf


def test_render_pdf_returns_valid_pdf_bytes():
    report = {
        "project": {
            "project_id": 1,
            "project_name": "Sample Project",
            "project_type": "startup",
            "budget": 100000,
            "target_market": "India",
            "description": "A sample project description.",
        },
        "metadata": {
            "generated_at": "2026-12-17T00:00:00+00:00",
            "assessment_date": None,
            "stale_data_warnings": [],
        },
    }
    for key in (
        "market_intelligence", "risk_assessment", "identified_risks",
        "swot_analysis", "feasibility_assessment", "ml_prediction",
        "early_warning", "recommendations", "mitigation_strategies",
        "execution_roadmap",
    ):
        report[key] = {"available": False}

    pdf = render_pdf(report)
    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 500
