import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from engines.recommendation_engine import generate_recommendations


class RecommendationFallbackTests(unittest.TestCase):

    def setUp(self):
        self.project_context = {
            "project_name": "PrompQL"
        }

        self.risk_assessment = {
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

        self.swot_analysis = {
            "strengths": ["Experienced development team"],
            "weaknesses": ["Limited financial resources"],
            "opportunities": ["Growing demand for AI tools"],
            "threats": ["Strong market competition"]
        }

        self.feasibility_assessment = {
            "dimensions": {
                "technical": {
                    "status": "Needs Improvement",
                    "description": "Technical infrastructure requires improvement."
                }
            }
        }

    def generate(self, use_gemini):
        return generate_recommendations(
            project_context=self.project_context,
            risk_assessment=self.risk_assessment,
            swot_analysis=self.swot_analysis,
            feasibility_assessment=self.feasibility_assessment,
            use_gemini=use_gemini
        )

    @patch(
        "engines.recommendation_engine.generate_json",
        side_effect=RuntimeError("Gemini unavailable")
    )
    def test_gemini_failure_preserves_rule_based_recommendations(
        self, mock_generate
    ):
        expected = self.generate(use_gemini=False)
        actual = self.generate(use_gemini=True)

        self.assertEqual(
            actual["generated_by"],
            "Rule-based Fallback"
        )
        self.assertEqual(
            actual["recommendations"],
            expected["recommendations"]
        )
        self.assertGreater(actual["total_recommendations"], 0)

    @patch(
        "engines.recommendation_engine.generate_json",
        return_value={"unexpected_key": []}
    )
    def test_invalid_gemini_structure_uses_fallback(
        self, mock_generate
    ):
        expected = self.generate(use_gemini=False)
        actual = self.generate(use_gemini=True)

        self.assertEqual(
            actual["generated_by"],
            "Rule-based Fallback"
        )
        self.assertEqual(
            actual["recommendations"],
            expected["recommendations"]
        )

    @patch(
        "engines.recommendation_engine.generate_json",
        return_value={"recommendations": []}
    )
    def test_empty_gemini_recommendations_use_fallback(
        self, mock_generate
    ):
        expected = self.generate(use_gemini=False)
        actual = self.generate(use_gemini=True)

        self.assertEqual(
            actual["generated_by"],
            "Rule-based Fallback"
        )
        self.assertEqual(
            actual["recommendations"],
            expected["recommendations"]
        )

    def test_gemini_disabled_uses_rule_based_generation(self):
        result = self.generate(use_gemini=False)

        self.assertEqual(result["generated_by"], "Rule-based")
        self.assertGreater(result["total_recommendations"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
