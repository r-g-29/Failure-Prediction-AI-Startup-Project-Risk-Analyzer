
from engines.ml_prediction_engine import predict_failure_risk
ASSESSMENT_FIELDS = [
    "budget_adequacy",
    "market_validation",
    "technical_readiness",
    "team_experience",
    "resource_availability",
    "competition_intensity",
    "regulatory_complexity"
]


def validate_inputs(inputs):
    """Validate the seven project assessment ratings."""

    if not isinstance(inputs, dict):
        raise ValueError("Assessment inputs must be a dictionary.")

    validated = {}

    for field in ASSESSMENT_FIELDS:
        value = inputs.get(field)

        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(
                f"{field} must be an integer between 1 and 5."
            )

        if not 1 <= value <= 5:
            raise ValueError(
                f"{field} must be between 1 and 5."
            )

        validated[field] = value

    return validated


def calculate_category_risk_scores(inputs):
    """Calculate category risk scores using the existing risk formula."""

    return {
        "financial_risk": (
            (6 - inputs["budget_adequacy"]) / 5
        ) * 100,

        "market_risk": (
            (6 - inputs["market_validation"]) / 5
        ) * 100,

        "technical_risk": (
            (6 - inputs["technical_readiness"]) / 5
        ) * 100,

        "operational_risk": (
            (6 - inputs["team_experience"])
            + (6 - inputs["resource_availability"])
        ) / 10 * 100,

        "competition_regulatory_risk": (
            inputs["competition_intensity"]
            + inputs["regulatory_complexity"] - 2
        ) / 8 * 100
    }


def get_severity(risk_score):
    """Classify warning severity."""

    if risk_score >= 65:
        return "High"

    if risk_score >= 35:
        return "Medium"

    return "Low"


def get_category_details(category):
    """Return warning descriptions and recommended actions."""

    details = {
        "financial_risk": {
            "title": "Financial Risk Warning",
            "description": (
                "The project's budget adequacy rating indicates "
                "potential financial constraints."
            ),
            "actions": [
                "Review the project budget and estimated expenses.",
                "Identify additional funding sources.",
                "Prioritize essential project activities.",
                "Maintain a contingency fund."
            ]
        },

        "market_risk": {
            "title": "Market Validation Warning",
            "description": (
                "The market validation rating indicates that "
                "customer demand or market acceptance may be uncertain."
            ),
            "actions": [
                "Conduct customer surveys and interviews.",
                "Validate the problem with potential users.",
                "Run a small pilot or prototype test.",
                "Review the target market and customer segments."
            ]
        },

        "technical_risk": {
            "title": "Technical Readiness Warning",
            "description": (
                "The technical readiness rating indicates "
                "potential implementation or technology challenges."
            ),
            "actions": [
                "Review the technical architecture.",
                "Test critical technologies through prototypes.",
                "Identify technical dependencies.",
                "Prepare alternative technical solutions."
            ]
        },

        "operational_risk": {
            "title": "Operational Risk Warning",
            "description": (
                "The team experience or resource availability "
                "ratings indicate potential execution difficulties."
            ),
            "actions": [
                "Identify missing skills and expertise.",
                "Arrange training or mentoring.",
                "Review resource allocation.",
                "Assign clear responsibilities to team members."
            ]
        },

        "competition_regulatory_risk": {
            "title": "Competition and Regulatory Warning",
            "description": (
                "Competition intensity or regulatory complexity "
                "indicates potential external challenges."
            ),
            "actions": [
                "Analyze competitors and their market positioning.",
                "Identify product differentiation opportunities.",
                "Review applicable regulatory requirements.",
                "Seek appropriate regulatory guidance where needed."
            ]
        }
    }

    return details[category]


def generate_category_warnings(category_scores):
    """Generate warnings for assessment categories."""

    warnings = []

    for category, score in category_scores.items():

        severity = get_severity(score)

        # Do not generate warnings for low-risk categories.
        if severity == "Low":
            continue

        details = get_category_details(category)

        warnings.append({
            "warning_type": "assessment_category",
            "category": category,
            "title": details["title"],
            "severity": severity,
            "risk_score": round(score, 2),
            "description": details["description"],
            "recommended_actions": details["actions"],
            "source": "assessment_inputs"
        })

    return warnings


def generate_individual_risk_warnings(identified_risks):
    """Generate warnings from explicitly identified project risks."""

    warnings = []

    for risk in identified_risks:

        # Do not classify legacy rows with unknown score_type.
        if risk.get("score_type") != "individual":
            continue

        priority = str(
            risk.get("priority_level") or ""
        ).strip().lower()

        severity_mapping = {
            "critical": "High",
            "high": "High",
            "medium": "Medium"
        }

        severity = severity_mapping.get(priority)

        if severity is None:
            continue

        risk_score = risk.get("risk_score")

        warnings.append({
            "warning_type": "identified_risk",
            "risk_id": risk.get("risk_id"),
            "category": risk.get("risk_category"),
            "title": (
                risk.get("risk_description")
                or "Identified Project Risk"
            ),
            "severity": severity,
            "risk_score": (
                float(risk_score)
                if risk_score is not None else None
            ),
            "description": (
                risk.get("risk_description")
                or "An individual project risk requires attention."
            ),
            "recommended_actions": [
                risk.get("mitigation")
            ] if risk.get("mitigation") else [
                "Review the identified risk.",
                "Develop a mitigation strategy.",
                "Assign responsibility for monitoring this risk."
            ],
            "source": "identified_project_risk",
            "original_priority": priority.title()
        })

    return warnings



def generate_early_warnings(
    assessment_inputs,
    identified_risks=None
):
    """
    Generate a hybrid early warning report using
    rule-based assessment and Random Forest prediction.
    """

    validated_inputs = validate_inputs(assessment_inputs)

    if identified_risks is None:
        identified_risks = []

    if not isinstance(identified_risks, list):
        raise ValueError("Identified risks must be a list.")

    # 1. Calculate rule-based category risk scores
    category_scores = calculate_category_risk_scores(
        validated_inputs
    )

    # 2. Generate assessment category warnings
    warnings = generate_category_warnings(category_scores)

    # 3. Generate warnings for identified project risks
    warnings.extend(
        generate_individual_risk_warnings(identified_risks)
    )

    # 4. Generate Random Forest prediction
    ml_result = predict_failure_risk(validated_inputs)

    # 5. Add ML prediction to early warnings
    ml_severity = {
        "Low": "Low",
        "Medium": "Medium",
        "High": "High"
    }

    predicted_level = ml_result["predicted_risk_level"]

    warnings.append({
        "warning_type": "ml_prediction",
        "category": "overall_project_risk",
        "title": "Random Forest Risk Prediction",
        "severity": ml_severity[predicted_level],
        "risk_score": None,
        "description": (
            f"Random Forest predicts {predicted_level} "
            f"project risk with "
            f"{ml_result['model_confidence']}% model confidence."
        ),
        "recommended_actions": [
            "Review the predicted project risk level.",
            "Investigate the factors contributing to the prediction.",
            "Monitor project assessment indicators regularly."
        ],
        "source": "random_forest"
    })

    # 6. Sort warnings by severity
    severity_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2
    }

    warnings.sort(
        key=lambda warning: (
            severity_order[warning["severity"]],
            -(warning["risk_score"] or 0)
        )
    )

    # 7. Calculate warning counts
    high_count = sum(
        warning["severity"] == "High"
        for warning in warnings
    )

    medium_count = sum(
        warning["severity"] == "Medium"
        for warning in warnings
    )

    low_count = sum(
        warning["severity"] == "Low"
        for warning in warnings
    )

    # 8. Determine overall warning status
    if high_count:
        overall_status = "Immediate Attention Required"
    elif medium_count:
        overall_status = "Action Recommended"
    else:
        overall_status = "No Significant Warnings"

    return {
        "overall_status": overall_status,
        "total_warnings": len(warnings),

        "warning_summary": {
            "high": high_count,
            "medium": medium_count,
            "low": low_count
        },

        "category_risk_scores": {
            category: round(score, 2)
            for category, score in category_scores.items()
        },

        "ml_prediction": ml_result,

        "warnings": warnings
    }
