from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from ai_runtime_flags.models import EvaluationContext, EvaluationDetails, JsonObject, RuntimeDecision


def feature_flag_events(
    context: EvaluationContext,
    evaluations: dict[str, EvaluationDetails],
) -> list[JsonObject]:
    return [
        {
            "name": "feature_flag.evaluation",
            "timestamp": _timestamp(),
            "attributes": {
                "feature_flag.key": details.flag_key,
                "feature_flag.result.variant": details.variant,
                "feature_flag.result.value": details.value,
                "feature_flag.context.id": context.privacy_safe_context_id,
                "feature_flag.evaluation.reason": details.reason,
                "feature_flag.provider.name": details.metadata.get("provider", "unknown"),
                "ai.request.id": context.request_id,
                "ai.workflow": context.get("workflow", "unknown"),
                "ai.environment": context.get("environment", "unknown"),
                "ai.risk_tier": context.get("risk_tier", "unknown"),
            },
        }
        for details in evaluations.values()
    ]


def runtime_decision_event(context: EvaluationContext, decision: RuntimeDecision) -> JsonObject:
    return {
        "name": "ai.runtime.decision",
        "timestamp": _timestamp(),
        "attributes": {
            "ai.request.id": context.request_id,
            "ai.context.id": context.privacy_safe_context_id,
            "ai.workflow": context.get("workflow", "unknown"),
            "ai.environment": context.get("environment", "unknown"),
            "ai.risk_tier": context.get("risk_tier", "unknown"),
            "ai.runtime.decision": decision.decision,
            "ai.runtime.route": decision.route,
            "ai.prompt.version": decision.prompt_version,
            "ai.tools.mode": decision.tools_mode,
            "ai.retrieval.corpus": decision.retrieval_corpus,
            "ai.reasoning.mode": decision.reasoning_mode,
            "ai.runtime.reasons": decision.reasons,
        },
    }


def decision_to_json(decision: RuntimeDecision) -> JsonObject:
    payload = asdict(decision)
    payload["evaluated_flags"] = {
        key: asdict(value) for key, value in decision.evaluated_flags.items()
    }
    return payload


def _timestamp() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")
