# AI Runtime Flag Contract

This repository treats feature flags as runtime contracts for an AI workflow.
The model does not decide its own route, prompt package, retrieval corpus, tool
authority, reasoning mode, or kill-switch state.

## Required Flags

| Flag | Type | Owner | Runtime meaning |
| --- | --- | --- | --- |
| `ai.runtime.enabled` | boolean | `platform-ai` | Global execution switch for the generative path |
| `ai.model.route` | object | `platform-ai` | Model route, provider label, temperature, and output-token cap |
| `ai.prompt.version` | string | `support-ai` | Approved prompt package identifier |
| `ai.tools.mode` | string | `platform-ai` | Tool authority exposed to the workflow |
| `ai.retrieval.corpus` | string | `knowledge-platform` | Corpus or index version used for retrieval |
| `ai.reasoning.mode` | string | `support-ai` | Visible reasoning contract for the answer |

## Evaluation Context

Every request provides a targeting key and a small set of attributes:

```json
{
  "request_id": "REQ-001",
  "targeting_key": "tenant:acme-retail:user:198",
  "tenant": "acme-retail",
  "tenant_tier": "enterprise",
  "environment": "prod",
  "region": "us",
  "workflow": "support_reply",
  "risk_tier": "standard",
  "incident_mode": false
}
```

The targeting key is hashed before it is written to telemetry. The raw targeting
key is an input to local evaluation only.

## Flag Safety Rules

- A missing required flag blocks runtime execution.
- A flag evaluation error blocks runtime execution.
- `ai.runtime.enabled=false` blocks runtime execution before model use.
- Model route values must fit the policy token cap for the request risk tier.
- Tool modes must be allowed for the request risk tier.
- Prompt versions must use an approved prefix.
- Incident mode must use the configured emergency behavior.

## Promotion Rules

Change a runtime flag only when the change has:

- an owner
- a reason
- a rollback path
- a target audience
- a review window
- telemetry that can identify which requests received the new variant
