from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ai_runtime_flags.config import load_json
from ai_runtime_flags.evaluator import FlagEvaluator
from ai_runtime_flags.models import EvaluationContext, EvaluationDetails
from ai_runtime_flags.policy import RuntimePolicyEngine


ROOT = Path(__file__).resolve().parents[1]


class RuntimePolicyEngineTests(unittest.TestCase):
    def test_standard_enterprise_request_allows_write_gated_route(self) -> None:
        evaluator = FlagEvaluator(load_json(ROOT / "config/ai-runtime-flags.json"))
        policy = RuntimePolicyEngine(load_json(ROOT / "config/runtime-policy.json"))
        context = EvaluationContext.from_request(
            {
                "request_id": "REQ-T",
                "tenant": "acme-retail",
                "tenant_tier": "enterprise",
                "environment": "prod",
                "region": "us",
                "workflow": "support_reply",
                "risk_tier": "standard",
                "incident_mode": False,
            }
        )

        evaluations = evaluator.evaluate_many(context, policy.required_flags)
        decision = policy.decide(context, evaluations)

        self.assertTrue(decision.execution_allowed)
        self.assertEqual(decision.tools_mode, "write_gated")
        self.assertEqual(decision.route, "baseline")

    def test_blocked_tenant_fails_closed_before_model_execution(self) -> None:
        evaluator = FlagEvaluator(load_json(ROOT / "config/ai-runtime-flags.json"))
        policy = RuntimePolicyEngine(load_json(ROOT / "config/runtime-policy.json"))
        context = EvaluationContext.from_request(
            {
                "request_id": "REQ-T",
                "tenant": "blocked-bank",
                "tenant_tier": "enterprise",
                "environment": "prod",
                "region": "us",
                "workflow": "financial_advice_draft",
                "risk_tier": "restricted",
                "incident_mode": False,
            }
        )

        evaluations = evaluator.evaluate_many(context, policy.required_flags)
        decision = policy.decide(context, evaluations)

        self.assertFalse(decision.execution_allowed)
        self.assertIn("runtime_disabled_by_flag", decision.reasons)

    def test_high_risk_write_tools_are_rejected_even_if_flag_returns_them(self) -> None:
        policy = RuntimePolicyEngine(load_json(ROOT / "config/runtime-policy.json"))
        context = EvaluationContext.from_request(
            {
                "request_id": "REQ-T",
                "tenant": "northwind-health",
                "tenant_tier": "enterprise",
                "environment": "prod",
                "region": "eu",
                "workflow": "claims_summary",
                "risk_tier": "high",
                "incident_mode": False,
            }
        )
        evaluations = {
            "ai.runtime.enabled": EvaluationDetails("ai.runtime.enabled", True, "on", "DEFAULT"),
            "ai.model.route": EvaluationDetails(
                "ai.model.route",
                {
                    "route": "baseline",
                    "provider": "openai-compatible",
                    "model": "support-baseline",
                    "temperature": 0.1,
                    "max_output_tokens": 512,
                },
                "baseline",
                "DEFAULT",
            ),
            "ai.prompt.version": EvaluationDetails(
                "ai.prompt.version", "support-v3", "support-v3", "DEFAULT"
            ),
            "ai.tools.mode": EvaluationDetails(
                "ai.tools.mode", "write_gated", "write-gated", "DEFAULT"
            ),
            "ai.retrieval.corpus": EvaluationDetails(
                "ai.retrieval.corpus", "support-eu-2026-08", "eu-current", "DEFAULT"
            ),
            "ai.reasoning.mode": EvaluationDetails(
                "ai.reasoning.mode", "evidence_bound", "evidence-bound", "DEFAULT"
            ),
        }

        decision = policy.decide(context, evaluations)

        self.assertFalse(decision.execution_allowed)
        self.assertIn("tools_mode_not_allowed_for_risk:write_gated:high", decision.reasons)


if __name__ == "__main__":
    unittest.main()
