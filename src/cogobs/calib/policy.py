from collections.abc import Mapping
from typing import Literal

Decision = Literal["negative", "abstain", "positive"]


def confidence_decision(
    confidence: float,
    config: Mapping[str, object],
    mode: str | None = None,
) -> Decision:
    if (
        isinstance(confidence, bool)
        or not isinstance(confidence, (int, float))
        or not 0 <= confidence <= 1
    ):
        raise ValueError("confidence must be between 0 and 1")

    abstain = config.get("abstain")
    if not isinstance(abstain, Mapping):
        raise ValueError("config.abstain must be a mapping")
    selected_mode = mode or abstain.get("triage_mode")
    triage_modes = abstain.get("triage_modes", {})
    if not isinstance(selected_mode, str) or not isinstance(triage_modes, Mapping):
        raise ValueError("A valid abstain triage mode is required")
    thresholds = triage_modes.get(selected_mode)
    if not isinstance(thresholds, Mapping):
        raise ValueError(f"Unknown abstain triage mode: {selected_mode}")

    floor = thresholds.get("floor")
    ceiling = thresholds.get("ceiling")
    if (
        not isinstance(floor, (int, float))
        or not isinstance(ceiling, (int, float))
        or not 0 <= floor < ceiling <= 1
    ):
        raise ValueError(f"Invalid confidence thresholds for triage mode: {selected_mode}")

    if confidence <= floor:
        return "negative"
    if confidence >= ceiling:
        return "positive"
    return "abstain"
