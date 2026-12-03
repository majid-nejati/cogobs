import pytest

from cogobs.calib.cost import decision_cost
from cogobs.calib.policy import confidence_decision
from cogobs.config import load


def test_confidence_decision_uses_selected_triage_thresholds():
    config = load("config/dev.yaml")

    assert confidence_decision(0.30, config) == "negative"
    assert confidence_decision(0.50, config) == "abstain"
    assert confidence_decision(0.70, config) == "positive"
    assert confidence_decision(0.39, config, mode="surge") == "abstain"


def test_confidence_decision_rejects_out_of_range_scores():
    config = load("config/dev.yaml")

    with pytest.raises(ValueError, match="between 0 and 1"):
        confidence_decision(1.1, config)


def test_decision_cost_charges_fp_fn_and_abstention():
    costs = {"c_fp": 1.0, "c_fn": 6.0, "c_queue": 0.4}

    assert decision_cost(True, False, costs) == 1.0
    assert decision_cost(False, True, costs) == 6.0
    assert decision_cost(None, True, costs) == 0.4
    assert decision_cost(True, True, costs) == 0.0
