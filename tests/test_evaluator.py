from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ai_runtime_flags.config import load_json
from ai_runtime_flags.evaluator import FlagConfigurationError, FlagEvaluator
from ai_runtime_flags.models import EvaluationContext


ROOT = Path(__file__).resolve().parents[1]


class FlagEvaluatorTests(unittest.TestCase):
    def test_high_risk_request_uses_strict_route(self) -> None:
        evaluator = FlagEvaluator(load_json(ROOT / "config/ai-runtime-flags.json"))
        context = EvaluationContext.from_request(
            {
                "request_id": "REQ-T",
                "tenant": "northwind-health",
                "tenant_tier": "enterprise",
                "environment": "prod",
                "region": "eu",
                "risk_tier": "high",
                "incident_mode": False,
            }
        )

        result = evaluator.evaluate("ai.model.route", context)

        self.assertEqual(result.variant, "high-risk-strict")
        self.assertEqual(result.reason, "TARGETING_MATCH")
        self.assertEqual(result.value["route"], "strict")

    def test_incident_mode_disables_runtime(self) -> None:
        evaluator = FlagEvaluator(load_json(ROOT / "config/ai-runtime-flags.json"))
        context = EvaluationContext.from_request(
            {
                "request_id": "REQ-T",
                "tenant": "acme-retail",
                "tenant_tier": "enterprise",
                "environment": "prod",
                "risk_tier": "standard",
                "incident_mode": True,
            }
        )

        result = evaluator.evaluate("ai.runtime.enabled", context)

        self.assertEqual(result.variant, "off")
        self.assertIs(result.value, False)

    def test_invalid_rule_variant_is_rejected(self) -> None:
        with self.assertRaises(FlagConfigurationError):
            FlagEvaluator(
                {
                    "flags": {
                        "ai.runtime.enabled": {
                            "state": "ENABLED",
                            "valueType": "boolean",
                            "defaultVariant": "on",
                            "variants": {"on": True},
                            "rules": [{"when": {"tenant": "x"}, "variant": "missing"}],
                        }
                    }
                }
            )


if __name__ == "__main__":
    unittest.main()
