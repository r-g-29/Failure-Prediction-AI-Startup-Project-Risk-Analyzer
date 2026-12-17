
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from engines.what_if_engine import run_what_if_analysis


original_inputs = {
    "budget_adequacy": 3,
    "market_validation": 4,
    "technical_readiness": 4,
    "team_experience": 3,
    "resource_availability": 3,
    "competition_intensity": 3,
    "regulatory_complexity": 2
}


def test_risk_reduced():

    changes = {
        "budget_adequacy": 5,
        "market_validation": 5,
        "technical_readiness": 5
    }

    result = run_what_if_analysis(original_inputs, changes)

    assert result["simulation_status"] == "Completed"
    assert result["assessment"] == "Risk Reduced"

    assert (
        result["comparison"]["simulated_risk_score"]
        < result["comparison"]["original_risk_score"]
    )

    print("Risk reduction simulation: PASS")


def test_risk_increased():

    changes = {
        "budget_adequacy": 1,
        "market_validation": 1,
        "technical_readiness": 1
    }

    result = run_what_if_analysis(original_inputs, changes)

    assert result["assessment"] == "Risk Increased"

    print("Risk increase simulation: PASS")


def test_no_change():

    result = run_what_if_analysis(
        original_inputs,
        {"budget_adequacy": 3}
    )

    assert result["assessment"] == "No Change in Overall Risk"

    print("No change simulation: PASS")


def test_original_inputs_unchanged():

    original_copy = original_inputs.copy()

    run_what_if_analysis(
        original_inputs,
        {"budget_adequacy": 5}
    )

    assert original_inputs == original_copy

    print("Original input preservation: PASS")


def test_category_comparison():

    result = run_what_if_analysis(
        original_inputs,
        {"budget_adequacy": 5}
    )

    comparison = result["comparison"]["category_comparison"]

    assert len(comparison) == 5

    for category, scores in comparison.items():
        assert "original_score" in scores
        assert "simulated_score" in scores
        assert "change" in scores

    print("Category comparison: PASS")


def test_validation_errors():

    test_cases = [
        ("Empty changes", {}),
        ("Invalid rating", {"budget_adequacy": 6}),
        ("Invalid field", {"invalid_field": 3}),
        ("Non-integer rating", {"budget_adequacy": 3.5}),
        ("Boolean rating", {"budget_adequacy": True})
    ]

    for name, changes in test_cases:

        try:
            run_what_if_analysis(original_inputs, changes)

            raise AssertionError(
                f"{name}: Expected ValueError"
            )

        except ValueError:
            print(f"{name}: PASS")


if __name__ == "__main__":

    print("\nWHAT-IF ANALYSIS TESTS")
    print("======================")

    test_risk_reduced()
    test_risk_increased()
    test_no_change()
    test_original_inputs_unchanged()
    test_category_comparison()
    test_validation_errors()

    print("\nAll What-if Analysis tests passed!")
