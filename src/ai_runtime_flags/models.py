from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from typing import Any

JsonObject = dict[str, Any]


@dataclass(frozen=True)
class EvaluationContext:
    """Request-scoped data used to evaluate runtime flags."""

    targeting_key: str
    attributes: JsonObject

    @classmethod
    def from_request(cls, request: JsonObject) -> "EvaluationContext":
        targeting_key = str(request.get("targeting_key") or request.get("request_id") or "")
        if not targeting_key:
            raise ValueError("Request must provide targeting_key or request_id.")

        attributes = dict(request)
        attributes.setdefault("targeting_key", targeting_key)
        return cls(targeting_key=targeting_key, attributes=attributes)

    @property
    def request_id(self) -> str:
        return str(self.attributes.get("request_id", self.targeting_key))

    @property
    def privacy_safe_context_id(self) -> str:
        return sha256(self.targeting_key.encode("utf-8")).hexdigest()[:16]

    def get(self, key: str, default: Any = None) -> Any:
        return self.attributes.get(key, default)


@dataclass(frozen=True)
class EvaluationDetails:
    flag_key: str
    value: Any
    variant: str
    reason: str
    rule_name: str | None = None
    error: str | None = None
    metadata: JsonObject = field(default_factory=dict)


@dataclass(frozen=True)
class RuntimeDecision:
    request_id: str
    execution_allowed: bool
    route: str | None
    model_config: JsonObject | None
    prompt_version: str | None
    tools_mode: str | None
    retrieval_corpus: str | None
    reasoning_mode: str | None
    reasons: list[str]
    evaluated_flags: dict[str, EvaluationDetails]

    @property
    def decision(self) -> str:
        return "allow" if self.execution_allowed else "block"
