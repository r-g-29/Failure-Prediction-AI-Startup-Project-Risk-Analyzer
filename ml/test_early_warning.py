
import sys
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from engines.early_warning_engine import generate_early_warnings


sample_inputs = {
    "budget_adequacy": 3,
    "market_validation": 4,
    "technical_readiness": 4,
    "team_experience": 3,
    "resource_availability": 3,
    "competition_intensity": 3,
    "regulatory_complexity": 2
}


def mock_prediction(level):
    return {
        "predicted_risk_level": level,
        "model_confidence": 90.0,
        "class_probabilities": {
            "Low": 5.0,
            "Medium": 5.0,
            "High": 90.0
        },
        "model_type": "Random Forest",
        "label_source": "synthetic_rule_based",
        "interpretation": (
            "Demonstration prediction trained on synthetic "
            "rule-generated labels."
        )
    }


def test_ml_warning_levels():

    print("\nTESTING ML WARNING LEVELS")
    print("=========================")

    for level in ["Low", "Medium", "High"]:

        with patch(
            "engines.early_warning_engine.predict_failure_risk",
            return_value=mock_prediction(level)
        ):

            result = generate_early_warnings(
                assessment_inputs=sample_inputs
            )

        ml_warnings = [
            warning
            for warning in result["warnings"]
            if warning["warning_type"] == "ml_prediction"
        ]

        assert len(ml_warnings) == 1, (
            f"Expected one ML warning for {level}"
        )

        assert ml_warnings[0]["severity"] == level, (
            f"Incorrect severity for {level}"
        )

        assert result["ml_prediction"]["predicted_risk_level"] == level

        print(f"{level} prediction: PASS")


def test_no_identified_risks():

    result = generate_early_warnings(
        assessment_inputs=sample_inputs,
        identified_risks=[]
    )

    assert result["ml_prediction"] is not None

    assert any(
        warning["warning_type"] == "ml_prediction"
        for warning in result["warnings"]
    )

    print("No identified risks: PASS")


def test_warning_summary():

    result = generate_early_warnings(
        assessment_inputs=sample_inputs,
        identified_risks=[]
    )

    warnings = result["warnings"]

    expected_high = sum(
        1 for w in warnings if w["severity"] == "High"
    )

    expected_medium = sum(
        1 for w in warnings if w["severity"] == "Medium"
    )

    expected_low = sum(
        1 for w in warnings if w["severity"] == "Low"
    )

    assert result["total_warnings"] == len(warnings)

    assert result["warning_summary"]["high"] == expected_high
    assert result["warning_summary"]["medium"] == expected_medium
    assert result["warning_summary"]["low"] == expected_low

    print("Warning summary calculations: PASS")


if __name__ == "__main__":

    test_ml_warning_levels()
    test_no_identified_risks()
    test_warning_summary()

    print("\nAll early warning tests passed!")

