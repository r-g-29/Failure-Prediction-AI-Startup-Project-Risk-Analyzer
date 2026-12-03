from typing import Any, Dict, List

from services.gemini_service import generate_json


CATEGORY_ACTIONS = {
    "financial": {
        "strategy": "Strengthen financial planning and cost control.",
        "steps": [
            "Prepare a detailed project budget.",
            "Monitor expenses against the approved budget.",
            "Identify alternative funding sources."
        ]
    },
    "market": {
        "strategy": "Improve market validation and customer understanding.",
        "steps": [
            "Conduct customer surveys and interviews.",
            "Analyze competitors and market demand.",
            "Validate the solution with potential customers."
        ]
    },
    "technical": {
        "strategy": "Reduce technical uncertainty and improve system readiness.",
        "steps": [
            "Identify technical dependencies and potential limitations.",
            "Conduct prototypes and feasibility tests.",
            "Establish a testing and maintenance plan."
        ]
    },
    "operational": {
        "strategy": "Strengthen team capabilities and resource planning.",
        "steps": [
            "Identify resource and skill gaps.",
            "Assign responsibilities to team members.",
            "Monitor resource availability and project progress."
        ]
    },
    "legal": {
        "strategy": "Review applicable legal and regulatory requirements.",
        "steps": [
            "Identify regulations relevant to the project.",
            "Review applicable contracts, licences and compliance requirements.",
            "Seek qualified legal guidance where necessary."
        ]
    },
    "other": {
        "strategy": "Establish a structured plan to monitor and manage the risk.",
        "steps": [
            "Identify the underlying causes of the risk.",
            "Define preventive and corrective actions.",
            "Review the risk regularly and update the response plan."
        ]
    }
}


VALID_PRIORITIES = {"Critical", "High", "Medium", "Low"}


def get_category_actions(category: str) -> Dict[str, Any]:
    """Return rule-based mitigation actions for a normalized risk category."""

    key = str(category or "other").strip().lower()
    key = key.replace("_", " ").replace("-", " ")
    key = " ".join(key.split())

    # Accept category labels that include the word "Risk".
    if key.endswith(" risk"):
        key = key[:-5].strip()

    # Map equivalent category names to supported action groups.
    aliases = {
        "regulatory": "legal",
        "competition": "market"
    }
    key = aliases.get(key, key)

    return CATEGORY_ACTIONS.get(key, CATEGORY_ACTIONS["other"])

def generate_rule_based_mitigation(risk: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a fallback mitigation plan for an individual risk."""

    category = risk.get("category", "Other")
    actions = get_category_actions(category)

    priority = str(
        risk.get("priority") or risk.get("risk_level") or "Medium"
    ).title()

    if priority not in VALID_PRIORITIES:
        priority = "Medium"

    return {
        "risk_id": risk.get("risk_id"),
        "risk_title": risk.get("title") or risk.get("description"),
        "risk_category": category,
        "risk_level": priority,
        "risk_score": risk.get("risk_score"),
        "mitigation_strategy": actions["strategy"],
        "action_steps": actions["steps"],
        "expected_impact": (
            "High" if priority in {"Critical", "High"} else "Medium"
        ),
        "suggested_timeline": (
            "Immediate" if priority in {"Critical", "High"}
            else "Short-term"
        ),
        "generated_by": "Rule-based"
    }


def generate_gemini_mitigation(
    project_context: Dict[str, Any],
    risk: Dict[str, Any]
) -> Dict[str, Any]:
    """Generate a risk-specific mitigation plan using Gemini."""

    required_keys = [
        "mitigation_strategy",
        "action_steps",
        "expected_impact",
        "suggested_timeline"
    ]

    prompt = f"""
You are an experienced project risk management consultant.

Generate a practical mitigation plan for the following identified project risk.

PROJECT CONTEXT:
{project_context}

RISK DETAILS:
{risk}

Return only a valid JSON object with these exact keys:

{{
    "mitigation_strategy": "A clear and specific mitigation strategy",
    "action_steps": [
        "First actionable step",
        "Second actionable step",
        "Third actionable step"
    ],
    "expected_impact": "High, Medium, or Low",
    "suggested_timeline": "Immediate, Short-term, Medium-term, or Long-term"
}}

Instructions:
- Focus on the specific risk provided.
- Give practical and measurable actions where supported by the input.
- Do not repeat the risk description as the mitigation strategy.
- Do not invent project facts, budgets, dates, percentages or resources.
- Do not assume actions have already been completed.
- Keep the action steps clear and achievable.
- Return JSON only, without Markdown or additional explanations.
"""

    result = generate_json(
        prompt,
        required_keys=required_keys,
        timeout=60,
        temperature=0.2
    )

    if not isinstance(result, dict):
        raise ValueError("Gemini returned an invalid mitigation response.")

    strategy = result.get("mitigation_strategy")
    steps = result.get("action_steps")
    impact = result.get("expected_impact")
    timeline = result.get("suggested_timeline")

    if (
        not isinstance(strategy, str)
        or not strategy.strip()
        or not isinstance(steps, list)
        or not steps
        or not all(isinstance(step, str) and step.strip() for step in steps)
        or impact not in {"High", "Medium", "Low"}
        or timeline not in {
            "Immediate", "Short-term", "Medium-term", "Long-term"
        }
    ):
        raise ValueError("Gemini returned incomplete mitigation details.")

    return {
        "mitigation_strategy": strategy.strip(),
        "action_steps": steps,
        "expected_impact": impact,
        "suggested_timeline": timeline
    }


def generate_mitigation_plans(
    project_context: Dict[str, Any],
    risks: List[Dict[str, Any]],
    use_gemini: bool = True
) -> Dict[str, Any]:
    """Generate mitigation plans with automatic rule-based fallback."""

    plans = []
    gemini_count = 0
    fallback_count = 0

    for risk in risks:

        fallback = generate_rule_based_mitigation(risk)

        if use_gemini:
            try:
                enhanced = generate_gemini_mitigation(
                    project_context,
                    risk
                )

                fallback.update(enhanced)
                fallback["generated_by"] = "Gemini AI"
                gemini_count += 1

            except Exception:
                fallback_count += 1

        else:
            fallback_count += 1

        plans.append(fallback)

    priority_order = {
        "Critical": 0,
        "High": 1,
        "Medium": 2,
        "Low": 3
    }

    plans.sort(
        key=lambda item: priority_order.get(
            item["risk_level"], 4
        )
    )

    if gemini_count and fallback_count:
        generated_by = "Gemini AI + Rule-based Fallback"
    elif gemini_count:
        generated_by = "Gemini AI"
    else:
        generated_by = "Rule-based"

    return {
        "total_risks": len(risks),
        "total_mitigation_plans": len(plans),
        "gemini_generated": gemini_count,
        "fallback_generated": fallback_count,
        "generated_by": generated_by,
        "mitigation_plans": plans
    }

