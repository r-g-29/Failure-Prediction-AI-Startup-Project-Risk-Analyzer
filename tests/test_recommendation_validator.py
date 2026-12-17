import sys
import copy
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from engines.recommendation_engine import (
    generate_recommendations,
    refine_recommendations_with_gemini
)
from engines.recommendation_validator import (
    validate_gemini_recommendations
)


def make_original():
    return {
        "recommendation_type": "Risk Mitigation",
        "title": "Mitigate insufficient project funding",
        "description": "Address funding gaps through improved financial planning.",
        "priority": "High",
        "source_category": "Financial Risk",
        "action_steps": [
            "Review project funding",
            "Identify financial gaps",
            "Prepare a contingency budget"
        ]
    }


def make_gemini_recommendation():
    return {
        "recommendation_type": "Risk Mitigation",
        "title": "Improve project funding and financial planning",
        "description": "Address insufficient funding by reviewing financial gaps.",
        "priority": "Low",
        "source_category": "Financial Risk",
        "action_steps": [
            "Review project funding requirements",
            "Identify financial gaps",
            "Prepare a contingency budget"
        ]
    }


class RecommendationValidatorTests(unittest.TestCase):

    def setUp(self):
        self.original = make_original()

    def test_valid_recommendation_is_accepted(self):
        result = validate_gemini_recommendations(
            [make_gemini_recommendation()],
            [self.original]
        )

        self.assertEqual(result["accepted_count"], 1)
        self.assertEqual(result["rejected_count"], 0)

    def test_unrelated_recommendation_is_rejected(self):
        candidate = make_gemini_recommendation()
        candidate["title"] = "Improve user interface design"
        candidate["description"] = "Redesign navigation and screen layouts."
        candidate["action_steps"] = [
            "Create interface mockups",
            "Review visual design"
        ]

        result = validate_gemini_recommendations(
            [candidate],
            [self.original]
        )

        self.assertEqual(result["accepted_count"], 0)
        self.assertEqual(result["rejected_count"], 1)

    def test_wrong_source_category_is_rejected(self):
        candidate = make_gemini_recommendation()
        candidate["source_category"] = "Technical Risk"

        result = validate_gemini_recommendations(
            [candidate],
            [self.original]
        )

        self.assertEqual(result["accepted_count"], 0)
        self.assertEqual(result["rejected_count"], 1)

    def test_wrong_recommendation_type_is_rejected(self):
        candidate = make_gemini_recommendation()
        candidate["recommendation_type"] = "Strategic Growth"

        result = validate_gemini_recommendations(
            [candidate],
            [self.original]
        )

        self.assertEqual(result["accepted_count"], 0)
        self.assertEqual(result["rejected_count"], 1)

    def test_duplicate_titles_are_rejected(self):
        first = make_gemini_recommendation()
        second = copy.deepcopy(first)

        second_original = copy.deepcopy(self.original)
        second_original["description"] += " Additional funding review."

        result = validate_gemini_recommendations(
            [first, second],
            [self.original, second_original]
        )

        self.assertEqual(result["accepted_count"], 1)
        self.assertEqual(result["rejected_count"], 1)

    def test_invalid_priority_is_rejected(self):
        candidate = make_gemini_recommendation()
        candidate["priority"] = "Critical"

        result = validate_gemini_recommendations(
            [candidate],
            [self.original]
        )

        self.assertEqual(result["accepted_count"], 0)
        self.assertEqual(result["rejected_count"], 1)

    def test_empty_action_steps_are_rejected(self):
        candidate = make_gemini_recommendation()
        candidate["action_steps"] = []

        result = validate_gemini_recommendations(
            [candidate],
            [self.original]
        )

        self.assertEqual(result["accepted_count"], 0)
        self.assertEqual(result["rejected_count"], 1)

    def test_too_many_action_steps_are_rejected(self):
        candidate = make_gemini_recommendation()
        candidate["action_steps"] = [
            f"Action step {i}" for i in range(9)
        ]

        result = validate_gemini_recommendations(
            [candidate],
            [self.original]
        )

        self.assertEqual(result["accepted_count"], 0)
        self.assertEqual(result["rejected_count"], 1)

    def test_non_list_gemini_response_is_rejected_with_error(self):
        with self.assertRaises(ValueError):
            validate_gemini_recommendations(
                {"recommendations": []},
                [self.original]
            )

    def test_unmatched_original_is_retained(self):
        with patch(
            "engines.recommendation_engine.generate_json",
            return_value={
                "recommendations": [
                    {
                        **make_gemini_recommendation(),
                        "title": "Unrelated interface redesign",
                        "description": "Change the application interface.",
                        "action_steps": [
                            "Create interface mockups"
                        ]
                    }
                ]
            }
        ):
            result = refine_recommendations_with_gemini(
                {"project_name": "Test Project"},
                [self.original]
            )

        self.assertEqual(result["accepted_count"], 0)
        self.assertEqual(result["rejected_count"], 1)
        self.assertEqual(result["recommendations"], [self.original])

    def test_original_priority_is_preserved_after_refinement(self):
        with patch(
            "engines.recommendation_engine.generate_json",
            return_value={
                "recommendations": [
                    make_gemini_recommendation()
                ]
            }
        ):
            result = refine_recommendations_with_gemini(
                {"project_name": "Test Project"},
                [self.original]
            )

        self.assertEqual(result["accepted_count"], 1)
        self.assertEqual(
            result["recommendations"][0]["priority"],
            "High"
        )


class RuleBasedRecommendationTests(unittest.TestCase):

    def test_rule_based_recommendations(self):
        risk_assessment = {
            "category_scores": {
                "financial_risk": 75,
                "market_risk": 55,
                "technical_risk": 25
            },
            "identified_risks": [
                {
                    "title": "Insufficient project funding",
                    "category": "Financial Risk",
                    "risk_level": "Critical",
                    "mitigation": "Improve budget allocation."
                }
            ]
        }

        swot_analysis = {
            "strengths": ["Experienced development team"],
            "weaknesses": ["Limited financial resources"],
            "opportunities": ["Growing demand for AI tools"],
            "threats": ["Strong market competition"]
        }

        feasibility_assessment = {
            "dimensions": {
                "technical": {
                    "status": "Needs Improvement",
                    "description": "Technical infrastructure requires improvement."
                },
                "economic": {
                    "status": "Not Assessed"
                },
                "legal": {
                    "status": "Feasible"
                }
            }
        }

        result = generate_recommendations(
            project_context={"project_name": "PrompQL"},
            risk_assessment=risk_assessment,
            swot_analysis=swot_analysis,
            feasibility_assessment=feasibility_assessment,
            use_gemini=False
        )

        original = result["recommendations"]

        validation = validate_gemini_recommendations(
            original,
            original
        )

        self.assertTrue(original)
        self.assertEqual(validation["accepted_count"], len(original))
        self.assertEqual(validation["rejected_count"], 0)

        print("Rule-based recommendations:", len(original))
        print("Validator compatibility test passed.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
