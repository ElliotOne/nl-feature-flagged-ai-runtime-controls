from __future__ import annotations

import argparse
from pathlib import Path

from ai_runtime_flags.audit import decision_to_json, feature_flag_events, runtime_decision_event
from ai_runtime_flags.config import load_json, load_request_list, write_json, write_jsonl
from ai_runtime_flags.evaluator import FlagEvaluator
from ai_runtime_flags.models import EvaluationContext
from ai_runtime_flags.policy import RuntimePolicyEngine


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate AI runtime flags for sample requests.")
    parser.add_argument("--flags", type=Path, default=Path("config/ai-runtime-flags.json"))
    parser.add_argument("--policy", type=Path, default=Path("config/runtime-policy.json"))
    parser.add_argument("--requests", type=Path, default=Path("data/requests.json"))
    parser.add_argument("--report-dir", type=Path, default=Path("data/reports"))
    args = parser.parse_args(argv)

    evaluator = FlagEvaluator(load_json(args.flags))
    policy = RuntimePolicyEngine(load_json(args.policy))
    requests = load_request_list(args.requests)

    decisions = []
    events = []
    for request in requests:
        context = EvaluationContext.from_request(request)
        evaluations = evaluator.evaluate_many(context, policy.required_flags)
        decision = policy.decide(context, evaluations)
        decisions.append(decision_to_json(decision))
        events.extend(feature_flag_events(context, evaluations))
        events.append(runtime_decision_event(context, decision))

    report = {
        "report_id": "ai-runtime-flag-evaluation",
        "flag_file": str(args.flags),
        "policy_file": str(args.policy),
        "request_count": len(requests),
        "allowed_count": sum(1 for decision in decisions if decision["execution_allowed"]),
        "blocked_count": sum(1 for decision in decisions if not decision["execution_allowed"]),
        "decisions": decisions,
    }

    report_path = args.report_dir / "runtime-decisions.json"
    events_path = args.report_dir / "otel-events.jsonl"
    write_json(report_path, report)
    write_jsonl(events_path, events)

    print("AI runtime flag evaluation")
    print(f"Requests: {report['request_count']}")
    print(f"Allowed:  {report['allowed_count']}")
    print(f"Blocked:  {report['blocked_count']}")
    print("")
    for decision in decisions:
        status = "ALLOW" if decision["execution_allowed"] else "BLOCK"
        route = decision["route"] or "none"
        reasons = ",".join(decision["reasons"])
        print(f"{decision['request_id']} | {status:<5} | route={route} | reasons={reasons}")
    print("")
    print(f"Report: {report_path}")
    print(f"Events: {events_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
