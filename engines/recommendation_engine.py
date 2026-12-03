
import json

from services.gemini_service import generate_json
from engines.recommendation_validator import validate_gemini_recommendations


# --------------------------------------------------
# RECOMMENDATION HELPERS
# --------------------------------------------------

def get_items(value):
    """Normalize SWOT values into a list of strings."""

    if value is None:
        return []

    if isinstance(value, list):
        return [
            str(item).strip()
            for item in value
            if item
        ]

    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, list):
                return get_items(parsed)
        except (ValueError, TypeError):
            pass

        return [value.strip()] if value.strip() else []

    return []


def add_recommendation(
    recommendations,
    recommendation_type,
    title,
    description,
    priority,
    source_category,
    action_steps
):
    """Add a recommendation without duplicating its title."""

    if any(
        item["title"].lower() == title.lower()
        for item in recommendations
    ):
        return

    recommendations.append({
        "recommendation_type": recommendation_type,
        "title": title,
        "description": description,
        "priority": priority,
        "source_category": source_category,
        "action_steps": action_steps
    })


# --------------------------------------------------
# RISK-BASED RECOMMENDATIONS
# --------------------------------------------------

def generate_risk_recommendations(risk_assessment):
    recommendations = []

    if not isinstance(risk_assessment, dict):
        return recommendations

    category_actions = {
        "financial_risk": (
            "Strengthen financial planning",
            "Review the project budget, identify major cost drivers and establish a financial contingency reserve.",
            [
                "Review project expenditure",
                "Identify funding gaps",
                "Prepare a contingency budget"
            ]
        ),
        "market_risk": (
            "Validate market demand",
            "Gather customer feedback and validate demand before making major investments.",
            [
                "Conduct customer surveys",
                "Analyze target customer needs",
                "Validate demand through pilot testing"
            ]
        ),
        "technical_risk": (
            "Improve technical readiness",
            "Evaluate technical requirements and address technology or infrastructure limitations.",
            [
                "Identify technical gaps",
                "Conduct a proof of concept",
                "Prepare a technical implementation plan"
            ]
        ),
        "operational_risk": (
            "Strengthen operational capabilities",
            "Improve team readiness, resource allocation and operational planning.",
            [
                "Review team responsibilities",
                "Identify resource shortages",
                "Establish operational procedures"
            ]
        ),
        "competition_regulatory_risk": (
            "Address competitive and regulatory challenges",
            "Analyze competing solutions and identify applicable legal or regulatory requirements.",
            [
                "Conduct competitor analysis",
                "Review applicable regulations",
                "Develop a compliance plan"
            ]
        )
    }

    category_scores = risk_assessment.get(
        "category_scores",
        risk_assessment
    )

    if not isinstance(category_scores, dict):
        category_scores = {}

    for category, details in category_actions.items():

        score = category_scores.get(category)

        if score is None:
            continue

        try:
            score = float(score)
        except (ValueError, TypeError):
            continue

        if score >= 65:
            priority = "High"
        elif score >= 35:
            priority = "Medium"
        else:
            continue

        title, description, steps = details

        add_recommendation(
            recommendations,
            "Risk Mitigation",
            title,
            description,
            priority,
            category.replace("_", " ").title(),
            steps
        )

    # Recommendations for individually identified risks.
    for risk in risk_assessment.get("identified_risks", []):

        if not isinstance(risk, dict):
            continue

        level = str(risk.get("risk_level", "")).lower()

        if level not in ("critical", "high"):
            continue

        title = risk.get("title", "Identified project risk")
        mitigation = risk.get("mitigation", "")

        add_recommendation(
            recommendations,
            "Risk Mitigation",
            f"Mitigate: {title}",
            str(mitigation) if mitigation else (
                "Develop a mitigation plan for this high-priority identified risk."
            ),
            "High",
            str(risk.get("category", "Other")),
            [
                "Assign an owner to this risk",
                "Define preventive and corrective actions",
                "Monitor the risk regularly"
            ]
        )

    return recommendations


# --------------------------------------------------
# SWOT-BASED RECOMMENDATIONS
# --------------------------------------------------

def generate_swot_recommendations(swot_analysis):
    recommendations = []

    if not isinstance(swot_analysis, dict):
        return recommendations

    weaknesses = get_items(swot_analysis.get("weaknesses"))
    threats = get_items(swot_analysis.get("threats"))
    opportunities = get_items(swot_analysis.get("opportunities"))
    strengths = get_items(swot_analysis.get("strengths"))

    for item in weaknesses[:3]:
        add_recommendation(
            recommendations,
            "Improvement",
            f"Address weakness: {item}",
            f"Improve the following project weakness: {item}",
            "High",
            "SWOT - Weakness",
            [
                "Evaluate the underlying cause",
                "Prepare a corrective action plan",
                "Track improvement periodically"
            ]
        )

    for item in threats[:3]:
        add_recommendation(
            recommendations,
            "Threat Management",
            f"Mitigate threat: {item}",
            f"Prepare a response strategy for this threat: {item}",
            "High",
            "SWOT - Threat",
            [
                "Assess the potential impact",
                "Develop preventive measures",
                "Monitor changes in the external environment"
            ]
        )

    for item in opportunities[:3]:
        add_recommendation(
            recommendations,
            "Strategic Growth",
            f"Leverage opportunity: {item}",
            f"Explore this opportunity to strengthen project growth: {item}",
            "Medium",
            "SWOT - Opportunity",
            [
                "Evaluate the opportunity's business value",
                "Identify required resources",
                "Prepare an implementation roadmap"
            ]
        )

    for item in strengths[:2]:
        add_recommendation(
            recommendations,
            "Strategic Growth",
            f"Build on strength: {item}",
            f"Use this existing strength to improve project outcomes: {item}",
            "Medium",
            "SWOT - Strength",
            [
                "Identify ways to build on this strength",
                "Align it with project objectives",
                "Measure its contribution to project performance"
            ]
        )

    return recommendations


# --------------------------------------------------
# FEASIBILITY-BASED RECOMMENDATIONS
# --------------------------------------------------

def generate_feasibility_recommendations(feasibility_assessment):
    recommendations = []

    if not isinstance(feasibility_assessment, dict):
        return recommendations

    dimensions = feasibility_assessment.get("dimensions", {})

    if not isinstance(dimensions, dict):
        return recommendations

    dimension_actions = {
        "technical": "Improve technical feasibility",
        "economic": "Strengthen economic feasibility",
        "legal": "Address legal and regulatory feasibility",
        "operational": "Improve operational feasibility",
        "schedule": "Strengthen project schedule feasibility"
    }

    for dimension, details in dimensions.items():

        if not isinstance(details, dict):
            continue

        status = details.get("status")

        if status == "Not Assessed":
            add_recommendation(
                recommendations,
                "Assessment Required",
                f"Complete {dimension.title()} feasibility assessment",
                f"The {dimension} dimension has not been assessed. Complete this assessment to obtain a more comprehensive feasibility evaluation.",
                "Medium",
                f"TELOS - {dimension.title()}",
                [
                    f"Collect information relevant to {dimension} feasibility",
                    "Evaluate the available evidence",
                    "Submit and review the assessment"
                ]
            )

        elif status == "Needs Improvement":
            add_recommendation(
                recommendations,
                "Feasibility Improvement",
                dimension_actions.get(
                    dimension,
                    f"Improve {dimension} feasibility"
                ),
                details.get(
                    "description",
                    f"The {dimension} dimension requires improvement."
                ),
                "High",
                f"TELOS - {dimension.title()}",
                [
                    "Identify the factors limiting feasibility",
                    "Define corrective actions",
                    "Reassess the dimension after improvements"
                ]
            )

    return recommendations


# --------------------------------------------------
# GEMINI REFINEMENT
# --------------------------------------------------

def refine_recommendations_with_gemini(
    project_context,
    recommendations
):
    """
    Refine recommendations with Gemini and validate each result
    against one specific rule-based recommendation.

    Original recommendations are retained when Gemini omits
    them or produces an unsupported refinement.
    """

    if not recommendations:
        return {
            "recommendations": [],
            "accepted_count": 0,
            "rejected_count": 0
        }

    prompt = f"""
You are an experienced project risk and strategy consultant.

Improve the existing recommendations using the supplied
project information and assessment evidence.

PROJECT INFORMATION:
{json.dumps(project_context, indent=2, default=str)}

EXISTING RULE-BASED RECOMMENDATIONS:
{json.dumps(recommendations, indent=2, default=str)}

Return ONLY a valid JSON object in this structure:

{{
    "recommendations": [
        {{
            "recommendation_type": "Exact original recommendation type",
            "title": "Specific recommendation title",
            "description": "Clear and actionable explanation",
            "priority": "High",
            "source_category": "Exact original source category",
            "action_steps": [
                "First action",
                "Second action",
                "Third action"
            ]
        }}
    ]
}}

Requirements:
- Refine only recommendations supported by the supplied originals.
- Preserve each original recommendation_type exactly.
- Preserve each original source_category exactly.
- Do not invent project facts, risks or assessment results.
- Do not introduce new recommendation topics.
- Keep recommendations specific, practical and actionable.
- Use only High, Medium or Low for priority.
- Keep action_steps as a list containing 1 to 8 practical actions.
- Avoid duplicate recommendations.
- You may omit recommendations you cannot meaningfully improve.
- Do not present unassessed dimensions as failed dimensions.
- Return JSON only, without Markdown.
"""

    result = generate_json(
        prompt,
        required_keys=["recommendations"],
        temperature=0.3
    )

    validation = validate_gemini_recommendations(
        result["recommendations"],
        recommendations
    )

    accepted_by_index = {}

    for item in validation["recommendations"]:

        original_index = item["matched_original_index"]

        # Preserve the priority established by the original assessment.
        item["priority"] = recommendations[original_index]["priority"]

        # Remove internal matching metadata before persistence.
        item.pop("matched_original_index", None)

        accepted_by_index[original_index] = item

    # Replace matched originals and retain all unmatched originals.
    merged_recommendations = []

    for index, original in enumerate(recommendations):
        merged_recommendations.append(
            accepted_by_index.get(index, original)
        )

    return {
        "recommendations": merged_recommendations,
        "accepted_count": validation["accepted_count"],
        "rejected_count": validation["rejected_count"]
    }


# --------------------------------------------------
# COMPLETE RECOMMENDATION ENGINE
# --------------------------------------------------

def generate_recommendations(
    project_context,
    risk_assessment,
    swot_analysis,
    feasibility_assessment,
    use_gemini=True
):
    """
    Generate project recommendations using risk, SWOT
    and TELOS feasibility assessment results.

    Rule-based recommendations are always generated first.
    Gemini refinement is optional and has a fallback.
    """

    recommendations = []

    recommendations.extend(
        generate_risk_recommendations(risk_assessment)
    )

    recommendations.extend(
        generate_swot_recommendations(swot_analysis)
    )

    recommendations.extend(
        generate_feasibility_recommendations(
            feasibility_assessment
        )
    )

    if not recommendations:
        return {
            "recommendations": [],
            "total_recommendations": 0,
            "high_priority_count": 0,
            "medium_priority_count": 0,
            "low_priority_count": 0,
            "generated_by": "Rule-based"
        }

    generated_by = "Rule-based"

    if use_gemini:

        try:
            refinement = refine_recommendations_with_gemini(
                project_context,
                recommendations
            )

            recommendations = refinement["recommendations"]

            if refinement["accepted_count"] > 0:
                generated_by = "Gemini AI + Rule-based"
            else:
                generated_by = "Rule-based Fallback"

        except Exception:
            # Preserve original recommendations if Gemini fails.
            generated_by = "Rule-based Fallback"

    recommendations.sort(
        key=lambda item: {
            "High": 0,
            "Medium": 1,
            "Low": 2
        }.get(item["priority"], 3)
    )

    return {
        "recommendations": recommendations,
        "total_recommendations": len(recommendations),
        "high_priority_count": sum(
            item["priority"] == "High"
            for item in recommendations
        ),
        "medium_priority_count": sum(
            item["priority"] == "Medium"
            for item in recommendations
        ),
        "low_priority_count": sum(
            item["priority"] == "Low"
            for item in recommendations
        ),
        "generated_by": generated_by
    }
