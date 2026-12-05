from cogobs.l4.tuple import Telemetry, adversarial, barrier, lock_in, reinforcement


def test_reinforcement_uses_saturated_telemetry_references():
    telemetry = Telemetry(
        docs_in_window=6,
        distinct_sources=5,
        mean_instances_per_doc=3,
        median_gap_min=180,
        friction_events=5,
    )

    assert reinforcement(set(), telemetry) == (1.0, 1.0, 0.5)


def test_reinforcement_clamps_negative_telemetry():
    telemetry = Telemetry(-1, -1, -1.0, -1.0, -1)

    assert reinforcement(set(), telemetry) == (0.0, 0.0, 0.0)


def test_tuple_metrics_use_proxy_vector_presence_weights():
    vectors = {"V13.1", "V6.3", "V12.2", "V10.5"}

    assert lock_in(vectors) == 0.417
    assert barrier(vectors) == 0.5
    assert adversarial(vectors) == 0.35


def test_empty_vector_set_has_zero_proxy_metrics():
    assert lock_in(set()) == 0.0
    assert barrier(set()) == 0.0
    assert adversarial(set()) == 0.0


T = Telemetry(6, 5, 3.0, 60.0, 2)


def test_reinforcement_bounds():
    i_r, d_c, gradient = reinforcement({"V5.1"}, T)

    assert 0 <= i_r <= 1
    assert 0 <= d_c <= 1
    assert gradient == round(i_r / (1 + d_c), 3)


def test_zero_telemetry():
    telemetry = Telemetry(0, 0, 0.0, 0.0, 0)

    assert reinforcement({"V5.1"}, telemetry)[0] == 0.0


def test_lock_needs_automation_and_identity():
    assert lock_in({"V13.1", "V6.1"}) > lock_in({"V5.1"})


def test_barrier_needs_shame():
    assert barrier({"V8.4"}) > barrier({"V5.1"})


def test_adversarial_needs_coordination():
    assert adversarial({"V13.1"}) > adversarial({"V5.1"})


def test_all_clamped():
    for metric in (lock_in, barrier, adversarial):
        assert 0 <= metric(set()) <= 1
