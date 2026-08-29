from __future__ import annotations

from ai_runtime_flags.models import EvaluationContext, EvaluationDetails, JsonObject, RuntimeDecision


class RuntimePolicyEngine:
    """Turns flag values into an executable AI runtime decision."""

    def __init__(self, policy_document: JsonObject):
        policy = policy_document.get("policy", policy_document)
        if not isinstance(policy, dict):
            raise ValueError("Policy document must contain an object.")
        self._policy = policy

    @property
    def required_flags(self) -> list[str]:
        required = self._policy.get("requiredFlags", [])
        if not isinstance(required, list) or not all(isinstance(item, str) for item in required):
            raise ValueError("Policy requiredFlags must be a string array.")
        return required

    def decide(
        self,
        context: EvaluationContext,
        evaluations: dict[str, EvaluationDetails],
    ) -> RuntimeDecision:
        reasons: list[str] = []
        missing = [key for key in self.required_flags if key not in evaluations]
        errors = [details for details in evaluations.values() if details.error]
        if missing or errors:
            reasons.extend([f"missing_flag:{key}" for key in missing])
            reasons.extend([f"flag_error:{details.flag_key}:{details.error}" for details in errors])
            return self._blocked(context, evaluations, reasons)

        runtime_enabled = evaluations["ai.runtime.enabled"].value
        if runtime_enabled is not True:
            return self._blocked(
                context,
                evaluations,
                ["runtime_disabled_by_flag"],
            )

        model_config = evaluations["ai.model.route"].value
        prompt_version = str(evaluations["ai.prompt.version"].value)
        tools_mode = str(evaluations["ai.tools.mode"].value)
        retrieval_corpus = str(evaluations["ai.retrieval.corpus"].value)
        reasoning_mode = str(evaluations["ai.reasoning.mode"].value)

        if not isinstance(model_config, dict):
            reasons.append("model_route_must_be_object")
            return self._blocked(context, evaluations, reasons)

        risk_tier = str(context.get("risk_tier", "standard"))
        max_tokens = int(model_config.get("max_output_tokens", 0))
        allowed_tokens = self._max_tokens_for_risk(risk_tier)
        if max_tokens > allowed_tokens:
            reasons.append(f"max_output_tokens_exceeds_policy:{max_tokens}>{allowed_tokens}")

        allowed_tool_modes = self._allowed_tool_modes_for_risk(risk_tier)
        if tools_mode not in allowed_tool_modes:
            reasons.append(f"tools_mode_not_allowed_for_risk:{tools_mode}:{risk_tier}")

        allowed_prompt_prefixes = self._policy.get("allowedPromptPrefixes", [])
        if allowed_prompt_prefixes and not any(
            prompt_version.startswith(str(prefix)) for prefix in allowed_prompt_prefixes
        ):
            reasons.append(f"prompt_version_not_allowed:{prompt_version}")

        if context.get("incident_mode") is True:
            incident_policy = self._policy.get("incidentMode", {})
            if incident_policy.get("runtimeMustBeDisabled") is True:
                reasons.append("incident_mode_requires_runtime_disabled")
            expected_tools = incident_policy.get("requiredToolsMode")
            if expected_tools and tools_mode != expected_tools:
                reasons.append(f"incident_tools_mode_mismatch:{tools_mode}")
            expected_corpus = incident_policy.get("requiredRetrievalCorpus")
            if expected_corpus and retrieval_corpus != expected_corpus:
                reasons.append(f"incident_retrieval_corpus_mismatch:{retrieval_corpus}")

        if reasons:
            return self._blocked(context, evaluations, reasons)

        reasons.append("all_runtime_controls_satisfied")
        return RuntimeDecision(
            request_id=context.request_id,
            execution_allowed=True,
            route=str(model_config.get("route", "unknown")),
            model_config=model_config,
            prompt_version=prompt_version,
            tools_mode=tools_mode,
            retrieval_corpus=retrieval_corpus,
            reasoning_mode=reasoning_mode,
            reasons=reasons,
            evaluated_flags=evaluations,
        )

    def _blocked(
        self,
        context: EvaluationContext,
        evaluations: dict[str, EvaluationDetails],
        reasons: list[str],
    ) -> RuntimeDecision:
        return RuntimeDecision(
            request_id=context.request_id,
            execution_allowed=False,
            route=None,
            model_config=None,
            prompt_version=None,
            tools_mode=None,
            retrieval_corpus=None,
            reasoning_mode=None,
            reasons=reasons,
            evaluated_flags=evaluations,
        )

    def _max_tokens_for_risk(self, risk_tier: str) -> int:
        limits = self._policy.get("maxOutputTokensByRiskTier", {})
        if not isinstance(limits, dict):
            raise ValueError("maxOutputTokensByRiskTier must be an object.")
        return int(limits.get(risk_tier, limits.get("standard", 800)))

    def _allowed_tool_modes_for_risk(self, risk_tier: str) -> list[str]:
        modes = self._policy.get("allowedToolModesByRiskTier", {})
        if not isinstance(modes, dict):
            raise ValueError("allowedToolModesByRiskTier must be an object.")
        values = modes.get(risk_tier, modes.get("standard", []))
        if not isinstance(values, list):
            raise ValueError(f"allowed tool modes for {risk_tier} must be an array.")
        return [str(value) for value in values]
