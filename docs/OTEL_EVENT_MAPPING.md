# OpenTelemetry Event Mapping

The repository writes local JSONL events that follow OpenTelemetry-style naming
for feature flag evaluations and AI runtime decisions.

## Feature Flag Evaluation

Event name:

```text
feature_flag.evaluation
```

Attributes:

| Attribute | Meaning |
| --- | --- |
| `feature_flag.key` | Required flag key |
| `feature_flag.result.variant` | Selected variant |
| `feature_flag.result.value` | Selected value |
| `feature_flag.context.id` | Privacy-safe hashed targeting key |
| `feature_flag.evaluation.reason` | `DEFAULT`, `TARGETING_MATCH`, `DISABLED`, or `ERROR` |
| `feature_flag.provider.name` | Local provider label |
| `ai.request.id` | Request id from the sample workload |
| `ai.workflow` | AI workflow name |
| `ai.environment` | Runtime environment |
| `ai.risk_tier` | Request risk tier |

## AI Runtime Decision

Event name:

```text
ai.runtime.decision
```

Attributes:

| Attribute | Meaning |
| --- | --- |
| `ai.runtime.decision` | `allow` or `block` |
| `ai.runtime.route` | Selected model route |
| `ai.prompt.version` | Selected prompt package |
| `ai.tools.mode` | Selected tool authority |
| `ai.retrieval.corpus` | Selected retrieval corpus |
| `ai.reasoning.mode` | Selected reasoning mode |
| `ai.runtime.reasons` | Deterministic policy reasons |

## Privacy Rule

The raw targeting key is never written to events. The local evaluator hashes it
before telemetry is emitted.
