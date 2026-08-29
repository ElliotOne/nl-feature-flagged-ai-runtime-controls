# Kill Switch Matrix

Runtime AI controls should be reversible without a redeploy. This matrix shows
which switch to use for common failure modes.

| Failure mode | Primary switch | Expected effect | Owner |
| --- | --- | --- | --- |
| Unsafe model behavior in production | `ai.runtime.enabled=off` | Blocks the generative path | `platform-ai` |
| Tool output starts leaking sensitive data | `ai.tools.mode=disabled` | Removes all tool authority from the workflow | `platform-ai` |
| Retrieval index contains stale or unsafe records | `ai.retrieval.corpus=frozen-incident` | Routes to a frozen approved corpus | `knowledge-platform` |
| Prompt regression creates bad answers | `ai.prompt.version` rollback | Returns to the last approved prompt package | `support-ai` |
| Candidate model fails during canary | `ai.model.route=baseline` | Sends traffic back to the baseline route | `platform-ai` |
| High-risk workflow enters incident mode | request context `incident_mode=true` | Disables runtime, tools, and current corpus use | `incident commander` |

## Operating Notes

- Kill switches should be evaluated at request time.
- The switch should live outside the prompt.
- Every switch evaluation should leave telemetry.
- The emergency path should be tested before it is needed.
- Do not depend on the model to explain whether the switch should apply.
