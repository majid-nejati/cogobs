from collections.abc import Mapping
from typing import Literal

from cogobs.config import thresholds_for

Decision = Literal["negative", "abstain", "positive"]


def confidence_decision(
    confidence: float,
    config: Mapping[str, object],
    mode: str | None = None,
    lang: str | None = None,
) -> Decision:
    if (
        isinstance(confidence, bool)
        or not isinstance(confidence, (int, float))
        or not 0 <= confidence <= 1
    ):
        raise ValueError("confidence must be between 0 and 1")

    selected_mode = mode or "normal"
    try:
        floor, ceiling = thresholds_for(config, lang or "", selected_mode)
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"Invalid confidence thresholds for triage mode: {selected_mode}") from error

    if confidence <= floor:
        return "negative"
    if confidence >= ceiling:
        return "positive"
    return "abstain"
