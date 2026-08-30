# nl-feature-flagged-ai-runtime-controls

A local Python project showing how AI systems can use feature flags as runtime
control surfaces for model routing, prompt versions, tool authority, retrieval
corpus selection, reasoning mode, and emergency kill switches.

The project has no model dependency. That is deliberate. The goal is to make the
control layer inspectable before a model call happens.

## Overview

This repository demonstrates a production-shaped AI runtime control pattern:

1. Load a JSON feature flag document with model, prompt, tool, retrieval,
   reasoning, and kill-switch flags.
2. Load a runtime policy that defines required flags and safety limits.
3. Load a small request workload with targeting context.
4. Evaluate flags for each request.
5. Convert evaluated flag values into a deterministic runtime decision.
6. Block unsafe, missing, disabled, or policy-violating runtime configurations.
7. Emit OpenTelemetry-shaped feature flag and runtime decision events.
8. Persist a JSON report that explains which requests were allowed or blocked.

## What This Project Demonstrates

- Feature flags as runtime controls for AI systems
- Request-scoped evaluation context with tenant, environment, region, risk tier,
  workflow, and incident mode
- A global runtime kill switch outside the prompt
- Model route and prompt-version selection without redeployment
- Tool authority controlled by flags but enforced by deterministic policy
- Retrieval corpus selection by region and incident mode
- OpenTelemetry-style `feature_flag.evaluation` events
- Privacy-safe telemetry that hashes targeting keys before persistence
- Tests for flag evaluation, policy enforcement, and audit event shape

## Prerequisites

- Python 3.11 or later

There are no runtime package dependencies.

## Quick Start

From the repository root:

```bash
python run.py
```

The app prints:

- total request count
- allowed and blocked counts
- one runtime decision per request
- report and event output paths

Example output:

```text
AI runtime flag evaluation
Requests: 5
Allowed:  3
Blocked:  2

REQ-001 | ALLOW | route=baseline | reasons=all_runtime_controls_satisfied
REQ-002 | ALLOW | route=strict | reasons=all_runtime_controls_satisfied
REQ-003 | BLOCK | route=none | reasons=runtime_disabled_by_flag
REQ-004 | ALLOW | route=canary | reasons=all_runtime_controls_satisfied
REQ-005 | BLOCK | route=none | reasons=runtime_disabled_by_flag

Report: data\reports\runtime-decisions.json
Events: data\reports\otel-events.jsonl
```

## Configuration

Runtime flags live in `config/ai-runtime-flags.json`.

The file is intentionally close to OpenFeature and flagd concepts:

- `flags` contains named runtime controls
- each flag has `state`, `defaultVariant`, and `variants`
- rules evaluate request context and select variants
- each flag has an owner and description

The checked-in evaluator is not a full OpenFeature or flagd provider. It is a
small local control layer that keeps the runtime contract easy to inspect.

Runtime policy lives in `config/runtime-policy.json`.

The policy defines:

- required flags
- allowed prompt prefixes
- max output tokens by risk tier
- allowed tool modes by risk tier
- incident-mode requirements

## How It Works

1. `run.py` adds `src` to `sys.path` and calls the CLI.
2. `cli.py` loads flags, policy, and request fixtures.
3. `FlagEvaluator` validates the flag document and evaluates each required flag
   against the request context.
4. `RuntimePolicyEngine` converts flag results into an allow/block decision.
5. `audit.py` emits local JSONL events shaped like feature flag and AI runtime
   telemetry.
6. Reports are written under `data/reports/`.

## Project Structure

```text
.
+-- pyproject.toml
+-- run.py
+-- config/
|   +-- ai-runtime-flags.json
|   +-- runtime-policy.json
+-- data/
|   +-- requests.json
+-- docs/
|   +-- FLAG_CONTRACT.md
|   +-- KILL_SWITCH_MATRIX.md
|   +-- OTEL_EVENT_MAPPING.md
|   +-- ROLLOUT_RUNBOOK.md
+-- schemas/
|   +-- ai-runtime-flags.schema.json
+-- src/
|   +-- ai_runtime_flags/
|       +-- __init__.py
|       +-- audit.py
|       +-- cli.py
|       +-- config.py
|       +-- evaluator.py
|       +-- models.py
|       +-- policy.py
+-- tests/
    +-- test_audit.py
    +-- test_evaluator.py
    +-- test_policy.py
```

## Control Guarantees

- The model cannot choose its own runtime route.
- The prompt cannot disable the kill switch.
- Tool authority is never accepted directly from the model.
- High-risk requests cannot receive write-enabled tools.
- Incident-mode requests block the generative runtime before execution.
- Every required flag evaluation is recorded.
- Every final runtime decision includes deterministic reasons.

## Tests

Run:

```bash
python -m unittest discover -s tests
```

The tests cover:

- strict model routing for high-risk requests
- runtime disablement during incident mode
- invalid flag-rule validation
- policy enforcement for blocked tenants
- policy rejection of unsafe tool modes
- OpenTelemetry-style audit event fields

## License

See the [LICENSE](LICENSE) file for details.

## Contributing

Contributions are welcome for improvements within current project scope.

Suggested areas:

- add percentage rollout rules for model and prompt canaries
- add OpenFeature or flagd provider integration beside the local JSON evaluator
- extend telemetry with rollout cohort, flag reason, and policy version fields
- add stricter schema validation for flag documents and runtime policy files
- expand tests for incident-mode overrides, regional routing, and kill-switch behavior
