"""Build and persist reports exclusively from saved assessment outputs."""
import json
from datetime import datetime, timezone

from database.milestone4_schema import get_assessment_inputs, get_latest_early_warning_assessment
from engines.risk_calculator import RISK_WEIGHTS, determine_risk_level
from services.market_intelligence_service import get_latest_market_analysis
from services.pdf_report_service import render_pdf

REPORT_VERSION = "1.1"
CATEGORY_KEYS = {
    "Financial Risk": "financial_risk", "Market Risk": "market_risk",
    "Technical Risk": "technical_risk", "Operational Risk": "operational_risk",
    "Competition and Regulatory Risk": "competition_regulatory_risk",
}
SUCCESS_METHOD = (
    "Success-potential indicator = 100 - overall risk score. Overall risk is the weighted sum of category scores: "
    + ", ".join(f"{name.replace('_',' ')} {weight:.0%}" for name,weight in RISK_WEIGHTS.items())
    + ". This is a rule-based indicator, not a probability of success."
)
SYNTHETIC_CAVEAT = (
    "The Random Forest was trained on synthetic, rule-generated labels. Its confidence is not a validated probability of real-world project failure."
)


def _rows(cur, query, params):
    cur.execute(query, params)
    names = [c[0] for c in cur.description]
    return [dict(zip(names,row)) for row in cur.fetchall()]


def _first(cur, query, params):
    rows = _rows(cur, query, params)
    return rows[0] if rows else None


def _json(value):
    if isinstance(value, str):
        try: return json.loads(value)
        except ValueError: return value
    return value


def _as_datetime(value):
    if isinstance(value, str):
        try: return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError: return None
    return value


def _older(source, reference):
    source, reference = _as_datetime(source), _as_datetime(reference)
    if not source or not reference: return False
    if source.tzinfo is None and reference.tzinfo is not None: source = source.replace(tzinfo=timezone.utc)
    if source.tzinfo is not None and reference.tzinfo is None: reference = reference.replace(tzinfo=timezone.utc)
    return source < reference


def build_report(cur, pid):
    project = _first(cur, """
        SELECT p.project_id,p.project_name,p.project_type,p.budget,p.target_market,p.description,p.updated_at
        FROM projects p WHERE p.project_id=%s
    """, (pid,))
    if not project: raise ValueError("Project not found.")
    edited_at = project.pop("updated_at", None)
    if project.get("budget") is not None: project["budget"] = float(project["budget"])
    stale = []
    def check_project_edit(label, generated_at):
        if _older(generated_at, edited_at): stale.append(f"{label} was generated before the latest project edit.")

    market = get_latest_market_analysis(cur, pid)
    if market:
        for key in ("trends", "competitors", "industry_insights", "source_metadata"):
            market[key] = _json(market.get(key))
        check_project_edit("Market analysis", market.get("generated_at"))
    inputs = get_assessment_inputs(cur, pid)
    inputs_at = None
    if inputs:
        row = _first(cur, "SELECT updated_at FROM project_assessment_inputs WHERE project_id=%s", (pid,))
        inputs_at = row["updated_at"] if row else None
        check_project_edit("Risk assessment", inputs_at)

    risk_rows = _rows(cur, """
        SELECT risk_id,risk_category,risk_score,risk_description,priority_level,score_type
        FROM risk_assessments WHERE project_id=%s ORDER BY risk_id
    """, (pid,))
    scores, individual = {}, []
    for row in risk_rows:
        score = float(row["risk_score"]) if row["risk_score"] is not None else None
        if row["score_type"] == "category": scores[CATEGORY_KEYS.get(row["risk_category"], row["risk_category"])] = score
        elif row["score_type"] == "individual":
            individual.append({"risk_id":row["risk_id"],"category":row["risk_category"],"description":row["risk_description"],"score":score,"priority":row["priority_level"]})
    prediction = _first(cur, """
        SELECT success_probability,overall_risk_score,prediction_date FROM success_predictions
        WHERE project_id=%s ORDER BY prediction_date DESC,prediction_id DESC LIMIT 1
    """, (pid,))
    risk = None
    if scores or individual or prediction:
        overall = float(prediction["overall_risk_score"]) if prediction and prediction["overall_risk_score"] is not None else None
        success = float(prediction["success_probability"]) if prediction and prediction["success_probability"] is not None else None
        risk = {"category_scores":scores,"overall_risk_score":overall,"risk_level":determine_risk_level(overall) if overall is not None else None,"success_potential_indicator":success,"success_potential_method":SUCCESS_METHOD}

    swot = _first(cur, """
        SELECT strengths,weaknesses,opportunities,threats,generated_at FROM swot_analysis
        WHERE project_id=%s ORDER BY generated_at DESC,swot_id DESC LIMIT 1
    """, (pid,))
    if swot:
        check_project_edit("SWOT analysis", swot.get("generated_at"))
        if _older(swot.get("generated_at"), inputs_at): stale.append("SWOT analysis is older than the latest assessment ratings.")
        for key in ("strengths","weaknesses","opportunities","threats"): swot[key] = _json(swot[key])
    feasibility_row = _first(cur, """
        SELECT assessment_details,assessed_at FROM feasibility_assessments
        WHERE project_id=%s ORDER BY assessed_at DESC,feasibility_id DESC LIMIT 1
    """, (pid,))
    feasibility = _json(feasibility_row["assessment_details"]) if feasibility_row else None
    if feasibility_row:
        check_project_edit("Feasibility assessment", feasibility_row["assessed_at"])
        if _older(feasibility_row["assessed_at"], inputs_at): stale.append("Feasibility assessment is older than the latest ratings.")

    ml = _first(cur, """
        SELECT prediction_id,predicted_risk_level,model_confidence,class_probabilities,assessment_inputs,model_type,label_source,predicted_at
        FROM failure_predictions WHERE project_id=%s ORDER BY predicted_at DESC,prediction_id DESC LIMIT 1
    """, (pid,))
    if ml:
        ml["class_probabilities"] = _json(ml["class_probabilities"])
        ml["assessment_inputs"] = _json(ml["assessment_inputs"])
        if ml.get("model_confidence") is not None: ml["model_confidence"] = float(ml["model_confidence"])
        ml["caveat"] = SYNTHETIC_CAVEAT
        if inputs and ml["assessment_inputs"] != inputs: stale.append("Random Forest prediction used older assessment ratings.")

    warning = get_latest_early_warning_assessment(cur, pid)
    if warning:
        warning["warning_report"] = _json(warning["warning_report"])
        check_project_edit("Early Warning report", warning.get("generated_at"))
        warning_inputs = (warning.get("warning_report") or {}).get("assessment_inputs")
        if inputs and warning_inputs and warning_inputs != inputs: stale.append("Early Warning report used older assessment ratings.")
        elif _older(warning.get("generated_at"), inputs_at): stale.append("Early Warning report is older than the latest ratings.")

    recommendations = _rows(cur, """
        SELECT recommendation_type,title,description,priority,source_category,action_steps,generated_by,generated_at
        FROM project_recommendations WHERE project_id=%s ORDER BY generated_at DESC,recommendation_id
    """, (pid,))
    for item in recommendations: item["action_steps"] = _json(item["action_steps"])
    mitigations = _rows(cur, """
        SELECT m.risk_id,r.risk_description,r.priority_level,m.mitigation_strategy,m.action_steps,m.expected_impact,m.suggested_timeline,m.generated_by
        FROM mitigation_plans m JOIN risk_assessments r ON r.risk_id=m.risk_id
        WHERE m.project_id=%s ORDER BY m.mitigation_id
    """, (pid,))
    for item in mitigations: item["action_steps"] = _json(item["action_steps"])
    roadmap_row = _first(cur, """
        SELECT roadmap_data,generated_at FROM project_roadmaps WHERE project_id=%s
        ORDER BY generated_at DESC,roadmap_id DESC LIMIT 1
    """, (pid,))
    if recommendations: check_project_edit("Recommendations", max((r.get("generated_at") for r in recommendations if r.get("generated_at")), default=None))
    if roadmap_row: check_project_edit("Roadmap", roadmap_row.get("generated_at"))

    sections = {
        "market_intelligence": market, "risk_assessment": risk,
        "identified_risks": individual or None, "swot_analysis": swot,
        "feasibility_assessment": feasibility, "ml_prediction": ml,
        "early_warning": warning, "recommendations": recommendations or None,
        "mitigation_strategies": mitigations or None,
        "execution_roadmap": _json(roadmap_row["roadmap_data"]) if roadmap_row else None,
    }
    report = {
        "metadata": {"report_version":REPORT_VERSION,"generated_at":datetime.now(timezone.utc).isoformat(),"assessment_date":inputs_at,"unavailable_sections":[k for k,v in sections.items() if v is None],"stale_data_warnings":list(dict.fromkeys(stale))},
        "project": project,
        **{key:(value if value is not None else {"available":False}) for key,value in sections.items()},
    }
    return json.loads(json.dumps(report, default=str))


def create_report(conn, pid):
    report = build_report(conn.cursor(), pid)
    pdf = render_pdf(report)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO assessment_reports(project_id,report_path,report_data,pdf_data)
        VALUES (%s,'database',%s::jsonb,%s) RETURNING report_id,generated_at
    """, (pid,json.dumps(report),pdf))
    report_id, generated_at = cur.fetchone()
    conn.commit()
    return {"report_id":report_id,"project_id":pid,"generated_at":generated_at,"report":report}


def list_reports(cur, pid):
    return _rows(cur, """
        SELECT report_id,generated_at,report_data->'metadata'->'unavailable_sections' AS unavailable_sections
        FROM assessment_reports WHERE project_id=%s AND report_data IS NOT NULL
        ORDER BY generated_at DESC,report_id DESC
    """, (pid,))


def get_report(cur, pid, report_id):
    return _first(cur, "SELECT report_id,project_id,generated_at,report_data AS report FROM assessment_reports WHERE project_id=%s AND report_id=%s AND report_data IS NOT NULL", (pid,report_id))


def get_report_pdf(cur, pid, report_id):
    cur.execute("SELECT pdf_data FROM assessment_reports WHERE project_id=%s AND report_id=%s", (pid,report_id))
    row = cur.fetchone()
    return bytes(row[0]) if row and row[0] is not None else None
