from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ai_runtime_flags.audit import feature_flag_events, runtime_decision_event
from ai_runtime_flags.config import load_json
from ai_runtime_flags.evaluator import FlagEvaluator
from ai_runtime_flags.models import EvaluationContext
from ai_runtime_flags.policy import RuntimePolicyEngine


ROOT = Path(__file__).resolve().parents[1]


class AuditTests(unittest.TestCase):
    def test_feature_flag_event_uses_opentelemetry_semantic_keys(self) -> None:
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

        events = feature_flag_events(context, evaluations)

        self.assertEqual(events[0]["name"], "feature_flag.evaluation")
        self.assertIn("feature_flag.key", events[0]["attributes"])
        self.assertIn("feature_flag.result.variant", events[0]["attributes"])
        self.assertIn("feature_flag.context.id", events[0]["attributes"])
        self.assertNotEqual(context.targeting_key, events[0]["attributes"]["feature_flag.context.id"])

    def test_runtime_decision_event_records_final_control_state(self) -> None:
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

        event = runtime_decision_event(context, decision)

        self.assertEqual(event["name"], "ai.runtime.decision")
        self.assertEqual(event["attributes"]["ai.runtime.decision"], "allow")
        self.assertEqual(event["attributes"]["ai.tools.mode"], "write_gated")


if __name__ == "__main__":
    unittest.main()
