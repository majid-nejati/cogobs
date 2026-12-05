import pytest

from cogobs.l4.stages import StagePolicy, advance, initial


def test_policy_loads_l4_configuration_and_ignores_unknown_keys():
    policy = StagePolicy.from_cfg(
        {
            "l4": {
                "seeding": 0.25,
                "consolidation": 0.55,
                "stage_margin": 0.04,
                "up_runs": 2,
                "down_runs": 4,
                "ignored": True,
            }
        }
    )

    assert policy == StagePolicy(0.25, 0.55, 0.04, 2, 4)


@pytest.mark.parametrize(
    "policy",
    [
        StagePolicy(seeding=0.6, consolidation=0.4),
        StagePolicy(margin=0),
        StagePolicy(margin=float("nan")),
        StagePolicy(up_runs=0),
        StagePolicy(down_runs=1.5),
    ],
)
def test_invalid_policy_is_rejected(policy):
    with pytest.raises(ValueError):
        policy.validate()


def test_initial_stage_uses_thresholds():
    policy = StagePolicy()

    assert initial(0.29, policy) == "seeding"
    assert initial(0.30, policy) == "consolidation"
    assert initial(0.60, policy) == "stabilization"


def test_advancement_requires_repeated_readings_at_margin():
    policy = StagePolicy(up_runs=2)

    first = advance("seeding", 0.66, 0, 0, policy)
    second = advance(first[0], 0.66, first[1], first[2], policy)
    third = advance(second[0], 0.66, second[1], second[2], policy)
    fourth = advance(third[0], 0.66, third[1], third[2], policy)

    assert first[:3] == ("seeding", 1, 0)
    assert second[0] == "consolidation"
    assert third[:3] == ("consolidation", 1, 0)
    assert fourth[0] == "stabilization"


def test_regression_requires_repeated_readings_below_margin():
    policy = StagePolicy(down_runs=2)

    first = advance("stabilization", 0.54, 0, 0, policy)
    second = advance(first[0], 0.54, first[1], first[2], policy)
    third = advance(second[0], 0.24, second[1], second[2], policy)
    fourth = advance(third[0], 0.24, third[1], third[2], policy)

    assert first[:3] == ("stabilization", 0, 1)
    assert second[0] == "consolidation"
    assert third[:3] == ("consolidation", 0, 1)
    assert fourth[0] == "seeding"


def test_dead_zone_resets_counters():
    state = advance("consolidation", 0.45, 2, 1, StagePolicy())

    assert state == ("consolidation", 0, 0, "در ناحیهٔ مرده")


def test_top_stage_cannot_advance():
    state = advance("stabilization", 0.99, 2, 0, StagePolicy())

    assert state[0] == "stabilization"


def test_bottom_stage_cannot_regress():
    state = advance("seeding", 0.01, 0, 2, StagePolicy())

    assert state[0] == "seeding"


def test_reading_below_upward_margin_resets_counter():
    state = advance("seeding", 0.62, 2, 0, StagePolicy())

    assert state[:3] == ("seeding", 0, 0)


def test_unknown_stage_is_rejected():
    with pytest.raises(ValueError):
        advance("unknown", 0.5, 0, 0, StagePolicy())
