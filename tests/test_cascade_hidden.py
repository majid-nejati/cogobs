import pytest

from cogobs.l2.calibrate import CalibratorRegistry
from cogobs.l2.cascade import Cascade
from cogobs.l2.gates import Gate, GateBoard
from cogobs.l2.knn import Neighbor


class FixedKNN:
    def top(self, _lang, _text, k):
        return [Neighbor("V5.1", 0.9), Neighbor("V1.1", 0.9)][:k]


class NoopLLM:
    def classify(self, _lang, _text, _candidates):
        return {}


@pytest.fixture
def build():
    def make(gates):
        return Cascade(
            FixedKNN(),
            NoopLLM(),
            CalibratorRegistry(),
            GateBoard(gates),
            0.30,
        )

    return make


def test_dropped_is_derived_from_hidden(build):
    cascade = build(
        [
            Gate("V5", "fa", 0.40, 0.30, 0.50, support=40),
            Gate("V1", "fa", 0.90, 0.85, 0.95, support=40),
        ]
    )

    record = cascade.as_record("x", "fa", "ما قربانی بودیم، ظلم است.")

    assert record["gated_out"] == sorted(
        {vector.split(".")[0] for vector in record["hidden"]}
    )


def test_closed_not_in_accepted_but_in_codings(build):
    cascade = build([Gate("V5", "fa", 0.40, 0.30, 0.50, support=40)])

    record = cascade.as_record("y", "fa", "ما قربانی بودیم")

    assert any(vector.startswith("V5.") for vector in record["hidden"])
    assert not any(vector.startswith("V5.") for vector in record["accepted"])
    assert any(coding["vector"].startswith("V5.") for coding in record["codings"])


def test_no_hidden_means_empty_dropped(build):
    cascade = build([Gate("V5", "fa", 0.90, 0.85, 0.95, support=40)])

    record = cascade.as_record("z", "fa", "ما قربانی بودیم")

    assert record["hidden"] == []
    assert record["gated_out"] == []
