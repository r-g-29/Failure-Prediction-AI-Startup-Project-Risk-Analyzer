"""Render a saved assessment report dictionary as a PDF."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, PageBreak

STYLES = getSampleStyleSheet()


def _clean(value):
    if value is None or value == "":
        return "Not available"
    text = str(value).replace("₹", "INR ")
    return escape(text.encode("cp1252", "replace").decode("cp1252"))


def _title(key):
    return str(key).replace("_", " ").capitalize()


class _Doc:
    def __init__(self): self.story = []
    def heading(self, text, level="Heading2"): self.story.append(Paragraph(_clean(text), STYLES[level]))
    def text(self, text):
        if text is not None: self.story.append(Paragraph(_clean(text), STYLES["BodyText"]))
    def field(self, label, value): self.story.append(Paragraph(f"<b>{_clean(label)}:</b> {_clean(value)}", STYLES["BodyText"]))
    def bullets(self, items):
        items = items or []
        if not items: self.text("None recorded.")
        for item in items:
            if isinstance(item, dict): item = "; ".join(f"{_title(k)}: {v}" for k, v in item.items())
            self.story.append(Paragraph(_clean(item), STYLES["BodyText"], bulletText="•"))
    def table(self, rows):
        if not rows: return
        cells = [[Paragraph(_clean(c), STYLES["BodyText"]) for c in row] for row in rows]
        table = Table(cells, repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([("GRID", (0,0),(-1,-1),0.4,colors.grey),("BACKGROUND",(0,0),(-1,0),colors.lightgrey),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5)]))
        self.story.extend([table, Spacer(1, 7)])


def _market(doc, data):
    for key in ("tam", "sam", "som"): doc.field(f"{key.upper()} (AI estimate)", data.get(key))
    meta = data.get("source_metadata") or {}
    doc.text(meta.get("disclaimer"))
    trends = data.get("trends") or []
    if trends: doc.table([["Year", "Market size, USD million (AI estimate)"]] + [[t.get("year"), t.get("market_size_usd_m")] for t in trends])
    competitors = data.get("competitors") or []
    if competitors:
        doc.table([["Competitor", "Type", "Share", "Revenue", "Growth", "Risk"]] + [[c.get(k) for k in ("name","type","market_share","revenue","growth","risk")] for c in competitors])
        doc.text("Competitor figures are unverified AI-generated estimates.")
    doc.heading("Industry insights (AI-generated)", "Heading3"); doc.bullets(data.get("industry_insights"))
    for item in meta.get("external_indicators") or []:
        doc.field(f"{item.get('country')} — {item.get('indicator')} ({item.get('year')})", item.get("value"))
        doc.text(f"Source: {item.get('source_name')}; retrieved {str(item.get('retrieved_at',''))[:10]}; {item.get('source_url')}")


def _risk(doc, data):
    scores = data.get("category_scores") or {}
    doc.table([["Risk category", "Score (0–100)"]] + [[_title(k), v] for k,v in scores.items()])
    for key in ("overall_risk_score", "risk_level", "success_potential_indicator"): doc.field(_title(key), data.get(key))
    doc.text(data.get("success_potential_method"))


def _identified(doc, data):
    doc.table([["Risk", "Category", "Score", "Priority"]] + [[r.get(k) for k in ("description","category","score","priority")] for r in (data or [])])


def _swot(doc, data):
    for key in ("strengths","weaknesses","opportunities","threats"):
        doc.heading(_title(key), "Heading3"); doc.bullets(data.get(key))


def _feasibility(doc, data):
    for key in ("overall_feasibility_score","feasibility_level","assessment_completeness","method"): doc.field(_title(key), data.get(key))
    dims = data.get("dimensions") or {}
    if dims: doc.table([["Dimension","Score","Status"]] + [[_title(k),v.get("score"),v.get("status")] for k,v in dims.items()])


def _ml(doc, data):
    for key in ("predicted_risk_level","model_confidence","model_type","label_source","predicted_at"): doc.field(_title(key), data.get(key))
    probs = data.get("class_probabilities") or {}
    if probs: doc.table([["Class","Model probability (%)"]] + [[k,v] for k,v in probs.items()])
    doc.text(data.get("caveat") or data.get("interpretation"))


def _warnings(doc, data):
    report = (data or {}).get("warning_report") or data or {}
    doc.field("Generated at", (data or {}).get("generated_at"))
    for item in report.get("warnings", []):
        doc.story.append(Paragraph(_clean(f"[{item.get('severity')}] {item.get('title') or item.get('category')}: {item.get('message') or item.get('description') or ''}"), STYLES["BodyText"], bulletText="•"))
    doc.text("Early warnings combine rule-based assessment logic, identified project risks and the Random Forest prediction where available. Model caveats apply.")


def _recommendations(doc, data):
    for item in data or []:
        doc.heading(f"[{item.get('priority')}] {item.get('title')}", "Heading3"); doc.text(item.get("description")); doc.bullets(item.get("action_steps")); doc.field("Generated by", item.get("generated_by"))


def _mitigations(doc, data):
    for item in data or []:
        doc.heading(item.get("risk_description") or item.get("risk_title") or "Mitigation", "Heading3"); doc.text(item.get("mitigation_strategy")); doc.bullets(item.get("action_steps")); doc.field("Impact / timeline", f"{item.get('expected_impact')} / {item.get('suggested_timeline')} ({item.get('generated_by')})")


def _roadmap(doc, data):
    for phase in (data or {}).get("phases", []):
        doc.heading(phase.get("phase_name") or phase.get("name") or phase.get("title") or f"Phase {phase.get('phase')}", "Heading3")
        doc.bullets([f"{t.get('title') or t.get('task')} (priority: {t.get('priority')})" for t in phase.get("tasks", [])])

SECTIONS = (
    ("market_intelligence","Market and competitor intelligence",_market),
    ("risk_assessment","Risk assessment",_risk), ("identified_risks","Identified risks",_identified),
    ("swot_analysis","SWOT analysis",_swot), ("feasibility_assessment","Feasibility assessment",_feasibility),
    ("ml_prediction","Random Forest prediction",_ml), ("early_warning","Early Warning report",_warnings),
    ("recommendations","Recommendations",_recommendations), ("mitigation_strategies","Mitigation strategies",_mitigations),
    ("execution_roadmap","Execution roadmap",_roadmap),
)


def render_pdf(report):
    doc = _Doc(); project = report["project"]; meta = report["metadata"]
    doc.heading(f"Assessment report: {project['project_name']}", "Title")
    for key in ("project_id","project_type","budget","target_market","description"): doc.field(_title(key), project.get(key))
    doc.field("Report generated (UTC)", meta.get("generated_at")); doc.field("Assessment date", meta.get("assessment_date"))
    if meta.get("stale_data_warnings"):
        doc.heading("Possibly outdated results", "Heading3"); doc.bullets(meta["stale_data_warnings"])
    for key,title,renderer in SECTIONS:
        doc.heading(title)
        data = report.get(key)
        if isinstance(data, dict) and data.get("available") is False: doc.text("Not available: this analysis has not been generated.")
        else: renderer(doc, data or {})
    buffer = BytesIO(); SimpleDocTemplate(buffer, pagesize=A4, title="Project assessment report").build(doc.story)
    return buffer.getvalue()
