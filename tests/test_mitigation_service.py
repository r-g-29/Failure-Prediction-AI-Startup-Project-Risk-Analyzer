import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from services.mitigation_service import (
    generate_rule_based_mitigation,
    generate_gemini_mitigation,
    generate_mitigation_plans,
    get_category_actions
)


class MitigationServiceTests(unittest.TestCase):

    def make_risk(self, category="Financial", level="High"):
        return {
            "risk_id": 101,
            "title": "Insufficient project funding",
            "category": category,
            "risk_level": level,
            "risk_score": 20
        }

    def test_critical_risk_gets_immediate_timeline(self):
        plan = generate_rule_based_mitigation(
            self.make_risk(level="Critical")
        )

        self.assertEqual(plan["risk_level"], "Critical")
        self.assertEqual(plan["suggested_timeline"], "Immediate")
        self.assertEqual(plan["expected_impact"], "High")

    def test_high_risk_gets_immediate_timeline(self):
        plan = generate_rule_based_mitigation(
            self.make_risk(level="High")
        )

        self.assertEqual(plan["suggested_timeline"], "Immediate")
        self.assertEqual(plan["expected_impact"], "High")

    def test_medium_risk_gets_short_term_timeline(self):
        plan = generate_rule_based_mitigation(
            self.make_risk(level="Medium")
        )

        self.assertEqual(plan["suggested_timeline"], "Short-term")
        self.assertEqual(plan["expected_impact"], "Medium")

    def test_low_risk_gets_short_term_timeline(self):
        plan = generate_rule_based_mitigation(
            self.make_risk(level="Low")
        )

        self.assertEqual(plan["suggested_timeline"], "Short-term")
        self.assertEqual(plan["expected_impact"], "Medium")

    def test_financial_category_gets_financial_actions(self):
        plan = generate_rule_based_mitigation(
            self.make_risk(category="Financial")
        )

        self.assertIn(
            "financial planning",
            plan["mitigation_strategy"].lower()
        )

    def test_financial_risk_category_is_recognized(self):
        plan = generate_rule_based_mitigation(
            self.make_risk(category="Financial Risk")
        )

        self.assertIn(
            "financial planning",
            plan["mitigation_strategy"].lower()
        )

    def test_unknown_category_uses_generic_actions(self):
        plan = generate_rule_based_mitigation(
            self.make_risk(category="Unknown Category")
        )

        self.assertIn(
            "structured plan",
            plan["mitigation_strategy"].lower()
        )

    def test_rule_based_generation_for_all_priorities(self):
        risks = [
            self.make_risk(level="Critical"),
            self.make_risk(level="High"),
            self.make_risk(level="Medium"),
            self.make_risk(level="Low")
        ]

        result = generate_mitigation_plans(
            {"project_name": "Test Project"},
            risks,
            use_gemini=False
        )

        self.assertEqual(result["total_risks"], 4)
        self.assertEqual(result["total_mitigation_plans"], 4)
        self.assertEqual(result["gemini_generated"], 0)
        self.assertEqual(result["fallback_generated"], 4)

        levels = [
            plan["risk_level"]
            for plan in result["mitigation_plans"]
        ]

        self.assertEqual(
            levels,
            ["Critical", "High", "Medium", "Low"]
        )

    @patch("services.mitigation_service.generate_json")
    def test_gemini_mitigation_success(self, mock_generate):
        mock_generate.return_value = {
            "mitigation_strategy": "Improve funding controls.",
            "action_steps": [
                "Review project costs",
                "Identify funding gaps"
            ],
            "expected_impact": "High",
            "suggested_timeline": "Immediate"
        }

        result = generate_gemini_mitigation(
            {"project_name": "Test Project"},
            self.make_risk()
        )

        self.assertEqual(
            result["mitigation_strategy"],
            "Improve funding controls."
        )
        self.assertEqual(len(result["action_steps"]), 2)

    @patch("services.mitigation_service.generate_json")
    def test_invalid_gemini_response_is_rejected(self, mock_generate):
        mock_generate.return_value = {
            "mitigation_strategy": "",
            "action_steps": [],
            "expected_impact": "Unknown",
            "suggested_timeline": "Whenever"
        }

        with self.assertRaises(ValueError):
            generate_gemini_mitigation(
                {"project_name": "Test Project"},
                self.make_risk()
            )

    @patch("services.mitigation_service.generate_json")
    def test_gemini_failure_uses_rule_based_fallback(self, mock_generate):
        mock_generate.side_effect = RuntimeError("Gemini unavailable")

        result = generate_mitigation_plans(
            {"project_name": "Test Project"},
            [self.make_risk()],
            use_gemini=True
        )

        self.assertEqual(result["gemini_generated"], 0)
        self.assertEqual(result["fallback_generated"], 1)
        self.assertEqual(
            result["mitigation_plans"][0]["generated_by"],
            "Rule-based"
        )

    @patch("services.mitigation_service.generate_json")
    def test_gemini_success_is_counted_correctly(self, mock_generate):
        mock_generate.return_value = {
            "mitigation_strategy": "Improve financial controls.",
            "action_steps": [
                "Review costs",
                "Identify funding gaps"
            ],
            "expected_impact": "High",
            "suggested_timeline": "Immediate"
        }

        result = generate_mitigation_plans(
            {"project_name": "Test Project"},
            [self.make_risk()],
            use_gemini=True
        )

        self.assertEqual(result["gemini_generated"], 1)
        self.assertEqual(result["fallback_generated"], 0)
        self.assertEqual(
            result["mitigation_plans"][0]["generated_by"],
            "Gemini AI"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
