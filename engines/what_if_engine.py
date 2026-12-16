from engines.ml_prediction_engine import predict_failure_risk
from assessment_models import RiskInput

from engines.risk_calculator import (
    calculate_category_scores,
    calculate_overall_risk,
    determine_risk_level
)


ASSESSMENT_FIELDS = [
    "budget_adequacy",
    "market_validation",
    "technical_readiness",
    "team_experience",
    "resource_availability",
    "competition_intensity",
    "regulatory_complexity"
]


def validate_ratings(ratings):
    """Validate all seven assessment ratings."""

    if not isinstance(ratings, dict):
        raise ValueError("Assessment ratings must be a dictionary.")

    validated = {}

    for field in ASSESSMENT_FIELDS:
        value = ratings.get(field)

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


def validate_changes(changes):
    """Validate the assessment fields being modified."""

    if not isinstance(changes, dict) or not changes:
        raise ValueError(
            "Provide at least one assessment rating to simulate."
        )

    invalid_fields = set(changes) - set(ASSESSMENT_FIELDS)

    if invalid_fields:
        raise ValueError(
            f"Invalid assessment fields: {sorted(invalid_fields)}"
        )

    validated_changes = {}

    for field, value in changes.items():

        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(
                f"{field} must be an integer between 1 and 5."
            )

        if not 1 <= value <= 5:
            raise ValueError(
                f"{field} must be between 1 and 5."
            )

        validated_changes[field] = value

    return validated_changes


def calculate_assessment_result(ratings):
    """Calculate category scores and overall project risk."""

    rating_model = RiskInput(**ratings)

    category_scores = calculate_category_scores(rating_model)

    overall_score = calculate_overall_risk(category_scores)

    return {
        "category_risk_scores": category_scores,
        "overall_risk_score": overall_score,
        "risk_level": determine_risk_level(overall_score)
    }


def run_what_if_analysis(original_inputs, proposed_changes):
    """
    Compare the original assessment with a simulated assessment.

    Does not modify or persist the original assessment.
    """

    original = validate_ratings(original_inputs)

    changes = validate_changes(proposed_changes)

    simulated = original.copy()
    simulated.update(changes)

    original_result = calculate_assessment_result(original)
    simulated_result = calculate_assessment_result(simulated)

    original_ml_prediction = predict_failure_risk(original)

    simulated_ml_prediction = predict_failure_risk(simulated)

    original_score = original_result["overall_risk_score"]
    simulated_score = simulated_result["overall_risk_score"]

    risk_score_change = round(
        simulated_score - original_score, 2
    )

    improvement = round(
        original_score - simulated_score, 2
    )

    category_comparison = {}

    for category, original_category_score in (
        original_result["category_risk_scores"].items()
    ):
        simulated_category_score = (
            simulated_result["category_risk_scores"][category]
        )

        category_comparison[category] = {
            "original_score": original_category_score,
            "simulated_score": simulated_category_score,
            "change": round(
                simulated_category_score - original_category_score,
                2
            )
        }

    changed_fields = {
        field: {
            "original_value": original[field],
            "simulated_value": simulated[field]
        }
        for field in changes
    }

    if risk_score_change < 0:
        assessment = "Risk Reduced"
    elif risk_score_change > 0:
        assessment = "Risk Increased"
    else:
        assessment = "No Change in Overall Risk"

    return {
        "simulation_status": "Completed",
        "assessment": assessment,

        "original_assessment": {
            "inputs": original,
            **original_result,
            "ml_prediction": original_ml_prediction
        },

        "simulated_assessment": {
            "inputs": simulated,
            **simulated_result,
            "ml_prediction": simulated_ml_prediction
        },

        "changed_fields": changed_fields,

        "comparison": {
            "original_risk_score": original_score,
            "simulated_risk_score": simulated_score,
            "risk_score_change": risk_score_change,
            "risk_improvement": improvement,
            "original_risk_level": original_result["risk_level"],
            "simulated_risk_level": simulated_result["risk_level"],
            "category_comparison": category_comparison
        },

        "data_persistence": {
            "original_assessment_modified": False,
            "simulation_saved_to_database": False
        }
    }
