from typing import Any, Dict, List, TypedDict

from langgraph.graph import END, START, StateGraph

from engines.recommendation_engine import generate_recommendations
from engines.roadmap_engine import generate_execution_roadmap
from services.mitigation_service import generate_mitigation_plans


MAX_ATTEMPTS = 2


class AgentState(TypedDict, total=False):
    inputs: Dict[str, Any]          # project data and saved assessments
    use_gemini: bool
    key_risks: List[Dict]           # risks that must be addressed
    recommendations: List[Dict]
    recommendation_source: str
    mitigation_plans: List[Dict]
    gaps: List[str]                 # problems found by validation
    attempts: int
    trace: List[Dict]               # what each step did (for the dashboard)
    report: Dict[str, Any]


def log_step(state, name, detail):
    return state["trace"] + [{"step": name, "status": "completed", "detail": detail}]


def ingest(state):
    data = state["inputs"]
    risks = data["risk_assessment"]

    has_assessment = (
        risks.get("category_scores")
        or risks.get("identified_risks")
        or data["swot_analysis"]
        or data["feasibility_assessment"]
    )

    if not has_assessment:
        raise ValueError(
            "Complete at least one risk, SWOT or feasibility "
            "assessment before running the agent."
        )

    found = [
        name for name, present in [
            ("risk assessment", risks.get("category_scores")),
            ("SWOT", data["swot_analysis"]),
            ("feasibility", data["feasibility_assessment"]),
        ] if present
    ]

    detail = (
        f"Loaded {', '.join(found)} and "
        f"{len(data['competitors'])} competitors for "
        f"{data['project_context']['project_name']}."
    )

    return {"attempts": 0, "trace": log_step(state, "Data Ingestion", detail)}


def risk_analysis(state):
    data = state["inputs"]
    key_risks = []

    # Category scores of 35 or more get a recommendation (same rule as the engine).
    for category, score in data["risk_assessment"].get("category_scores", {}).items():
        if score >= 35:
            key_risks.append({
                "kind": "category",
                "name": category.replace("_", " ").title(),
                "score": score,
                "priority": "High" if score >= 65 else "Medium"
            })

    # Critical and high individual risks must get a mitigation plan.
    for risk in data["individual_risks"]:
        if str(risk.get("priority", "")).lower() in ("critical", "high"):
            key_risks.append({
                "kind": "individual",
                "risk_id": risk["risk_id"],
                "name": risk["title"],
                "score": risk["risk_score"],
                "priority": risk["priority"]
            })

    key_risks.sort(key=lambda item: item["score"] or 0, reverse=True)

    detail = f"Found {len(key_risks)} risks that need a response."

    return {"key_risks": key_risks, "trace": log_step(state, "Risk Analysis", detail)}


def strategic_reasoning(state):
    data = state["inputs"]

    # Gemini is used on the first attempt only. A retry is rule-based,
    # because rule-based output always covers every risk.
    use_gemini = state["use_gemini"] and state["attempts"] == 0

    result = generate_recommendations(
        project_context=data["project_context"],
        risk_assessment=data["risk_assessment"],
        swot_analysis=data["swot_analysis"],
        feasibility_assessment=data["feasibility_assessment"],
        use_gemini=use_gemini
    )

    plans = []

    if data["individual_risks"]:
        plans = generate_mitigation_plans(
            data["project_context"],
            data["individual_risks"],
            use_gemini=use_gemini
        )["mitigation_plans"]

    attempt = state["attempts"] + 1

    detail = (
        f"Attempt {attempt}: {len(result['recommendations'])} recommendations "
        f"({result['generated_by']}) and {len(plans)} mitigation plans."
    )

    return {
        "recommendations": result["recommendations"],
        "recommendation_source": result["generated_by"],
        "mitigation_plans": plans,
        "attempts": attempt,
        "trace": log_step(state, "Strategic Reasoning", detail)
    }



def validate(state):
    gaps = []

    covered_categories = {
        item.get("source_category") for item in state["recommendations"]
    }
    mitigated_risk_ids = {
        plan.get("risk_id") for plan in state["mitigation_plans"]
    }

    for risk in state["key_risks"]:
        if risk["kind"] == "category" and risk["name"] not in covered_categories:
            gaps.append(f"No recommendation for {risk['name']}")

        if risk["kind"] == "individual" and risk["risk_id"] not in mitigated_risk_ids:
            gaps.append(f"No mitigation plan for risk: {risk['name']}")

    for item in state["recommendations"]:
        if not item.get("action_steps"):
            gaps.append(f"Recommendation without action steps: {item.get('title')}")

    detail = (
        "All risks are covered by recommendations and mitigation plans."
        if not gaps else f"Found {len(gaps)} gap(s): " + "; ".join(gaps)
    )

    return {"gaps": gaps, "trace": log_step(state, "Validation", detail)}


def after_validation(state):
    if state["gaps"] and state["attempts"] < MAX_ATTEMPTS:
        return "strategic_reasoning"

    return "report"



def report(state):
    data = state["inputs"]
    risks = data["risk_assessment"]

    # The roadmap engine expects the risk priority under "risk_priority".
    plans_for_roadmap = [
        {**plan, "risk_priority": plan.get("risk_level")}
        for plan in state["mitigation_plans"]
    ]

    roadmap = generate_execution_roadmap(
        data["project_context"],
        state["recommendations"],
        plans_for_roadmap
    )

    final_report = {
        "project_id": data["project_context"]["project_id"],
        "project_name": data["project_context"]["project_name"],
        "summary": {
            "overall_risk_score": risks.get("overall_risk_score"),
            "risk_level": risks.get("risk_level"),
            "success_potential_indicator": risks.get("success_potential_indicator"),
            "feasibility_score": data["feasibility_assessment"].get(
                "overall_feasibility_score"
            ),
            "feasibility_level": data["feasibility_assessment"].get(
                "feasibility_level"
            )
        },
        "key_risks": state["key_risks"],
        "recommendations": state["recommendations"],
        "recommendation_source": state["recommendation_source"],
        "mitigation_plans": state["mitigation_plans"],
        "roadmap": roadmap,
        "validation": {
            "passed": not state["gaps"],
            "attempts": state["attempts"],
            "gaps": state["gaps"]
        }
    }

    detail = f"Report ready with a {roadmap['total_tasks']}-task roadmap."
    final_report["steps"] = log_step(state, "Report Generation", detail)

    return {"report": final_report}



def build_agent():
    graph = StateGraph(AgentState)

    graph.add_node("ingest", ingest)
    graph.add_node("risk_analysis", risk_analysis)
    graph.add_node("strategic_reasoning", strategic_reasoning)
    graph.add_node("validate", validate)
    graph.add_node("report", report)

    graph.add_edge(START, "ingest")
    graph.add_edge("ingest", "risk_analysis")
    graph.add_edge("risk_analysis", "strategic_reasoning")
    graph.add_edge("strategic_reasoning", "validate")
    graph.add_conditional_edges(
        "validate",
        after_validation,
        {"strategic_reasoning": "strategic_reasoning", "report": "report"}
    )
    graph.add_edge("report", END)

    return graph.compile()


agent = build_agent()


def run_agent(inputs, use_gemini=True):
    """Run the workflow and return the final report."""
    result = agent.invoke({
        "inputs": inputs,
        "use_gemini": use_gemini,
        "trace": []
    })

    return result["report"]
