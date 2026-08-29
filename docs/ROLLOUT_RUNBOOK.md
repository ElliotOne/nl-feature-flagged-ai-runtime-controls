# AI Runtime Rollout Runbook

Use this runbook when changing a model route, prompt version, retrieval corpus,
tool mode, or reasoning mode.

## 1. Prepare

- Identify the flag key and owner.
- Write the intended variant change.
- Define the target context, such as tenant, tier, environment, region, or risk tier.
- Define the rollback variant.
- Confirm that the policy file accepts the new variant.

## 2. Validate Locally

Run the local evaluator:

```bash
python run.py
```

Run tests:

```bash
python -m unittest discover -s tests
```

Review:

- `data/reports/runtime-decisions.json`
- `data/reports/otel-events.jsonl`

## 3. Start Narrow

- Use staging or internal targeting first.
- Avoid changing model route, prompt version, and tool mode in the same rollout
  unless the release has already passed a combined evaluation.
- Keep a named baseline variant.

## 4. Watch Telemetry

Every request should emit:

- one `feature_flag.evaluation` event per required runtime flag
- one `ai.runtime.decision` event for the final allow/block decision

The minimum fields to inspect are:

- flag key
- variant
- context id
- environment
- workflow
- risk tier
- final runtime decision

## 5. Roll Back

Roll back when:

- blocked decisions rise unexpectedly
- a high-risk request receives a tool mode outside policy
- a model route exceeds configured token limits
- incident mode fails to disable the generative runtime
- the telemetry cannot identify which requests received the new variant
