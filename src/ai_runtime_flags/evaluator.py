from __future__ import annotations

from typing import Any

from ai_runtime_flags.models import EvaluationContext, EvaluationDetails, JsonObject


class FlagConfigurationError(ValueError):
    pass


class FlagEvaluator:
    """A small local flag evaluator for reviewable AI runtime decisions."""

    def __init__(self, flag_document: JsonObject, provider_name: str = "local-json"):
        self.provider_name = provider_name
        flags = flag_document.get("flags")
        if not isinstance(flags, dict) or not flags:
            raise FlagConfigurationError("Flag document must contain a non-empty 'flags' object.")
        self._flags: dict[str, JsonObject] = flags
        self._validate()

    def evaluate_many(
        self,
        context: EvaluationContext,
        flag_keys: list[str],
    ) -> dict[str, EvaluationDetails]:
        return {flag_key: self.evaluate(flag_key, context) for flag_key in flag_keys}

    def evaluate(self, flag_key: str, context: EvaluationContext) -> EvaluationDetails:
        flag = self._flags.get(flag_key)
        if flag is None:
            return EvaluationDetails(
                flag_key=flag_key,
                value=None,
                variant="missing",
                reason="ERROR",
                error="flag_not_found",
                metadata={"provider": self.provider_name},
            )

        default_variant = str(flag["defaultVariant"])
        chosen_variant = default_variant
        reason = "DEFAULT"
        rule_name: str | None = None

        if flag.get("state") == "DISABLED":
            reason = "DISABLED"
        else:
            for rule in flag.get("rules", []):
                if self._matches(rule.get("when", {}), context):
                    chosen_variant = str(rule["variant"])
                    reason = "TARGETING_MATCH"
                    rule_name = str(rule.get("name", "unnamed-rule"))
                    break

        value = flag["variants"][chosen_variant]
        return EvaluationDetails(
            flag_key=flag_key,
            value=value,
            variant=chosen_variant,
            reason=reason,
            rule_name=rule_name,
            metadata={
                "provider": self.provider_name,
                "owner": flag.get("owner", "unknown"),
                "description": flag.get("description", ""),
            },
        )

    def _validate(self) -> None:
        for key, flag in self._flags.items():
            if flag.get("state") not in {"ENABLED", "DISABLED"}:
                raise FlagConfigurationError(f"{key} must have state ENABLED or DISABLED.")
            variants = flag.get("variants")
            if not isinstance(variants, dict) or not variants:
                raise FlagConfigurationError(f"{key} must define variants.")
            default_variant = flag.get("defaultVariant")
            if default_variant not in variants:
                raise FlagConfigurationError(f"{key} defaultVariant must exist in variants.")

            expected_type = str(flag.get("valueType", "any"))
            for variant_name, value in variants.items():
                if not self._value_matches_type(value, expected_type):
                    raise FlagConfigurationError(
                        f"{key}.{variant_name} does not match valueType {expected_type}."
                    )

            rules = flag.get("rules", [])
            if not isinstance(rules, list):
                raise FlagConfigurationError(f"{key} rules must be an array.")
            for rule in rules:
                if not isinstance(rule, dict):
                    raise FlagConfigurationError(f"{key} contains a non-object rule.")
                if rule.get("variant") not in variants:
                    raise FlagConfigurationError(f"{key} rule variant must exist in variants.")
                if not isinstance(rule.get("when", {}), dict):
                    raise FlagConfigurationError(f"{key} rule 'when' must be an object.")

    @staticmethod
    def _value_matches_type(value: Any, expected_type: str) -> bool:
        match expected_type:
            case "boolean":
                return isinstance(value, bool)
            case "string":
                return isinstance(value, str)
            case "number":
                return isinstance(value, int | float) and not isinstance(value, bool)
            case "object":
                return isinstance(value, dict)
            case "any":
                return True
            case _:
                raise FlagConfigurationError(f"Unsupported valueType {expected_type}.")

    @staticmethod
    def _matches(conditions: JsonObject, context: EvaluationContext) -> bool:
        for key, expected in conditions.items():
            actual = context.get(key)
            if isinstance(expected, list):
                if actual not in expected:
                    return False
            elif isinstance(expected, dict):
                if not FlagEvaluator._matches_operator(actual, expected):
                    return False
            elif actual != expected:
                return False
        return True

    @staticmethod
    def _matches_operator(actual: Any, condition: JsonObject) -> bool:
        if "exists" in condition:
            return (actual is not None) is bool(condition["exists"])
        if "not" in condition:
            return actual != condition["not"]
        if "not_in" in condition:
            values = condition["not_in"]
            return isinstance(values, list) and actual not in values
        raise FlagConfigurationError(f"Unsupported targeting operator: {condition}")
