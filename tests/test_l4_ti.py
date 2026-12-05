from cogobs.l4.ti import Stage, index, stage


def test_index_reports_raw_organic_and_geometric_values():
    result = index(0.8, 0.5, 0.6, 0.7)

    assert result == {
        "grad_r": 0.8,
        "exit_cost": 0.3,
        "a_signal": 0.7,
        "ti_raw": 0.168,
        "ti_organic": 0.12,
        "ti_geo": 0.168 ** (1 / 3),
        "organic_dominant": False,
    }


def test_index_clamps_exit_cost_and_marks_organic_dominance():
    result = index(0.8, 2.0, 0.8, 0.2)

    assert result["exit_cost"] == 1.0
    assert result["organic_dominant"] is True


def test_stage_boundaries_and_custom_thresholds():
    assert stage(0.29) == "seeding"
    assert stage(0.30) == "consolidation"
    assert stage(0.60) == "stabilization"
    assert stage(0.4, Stage(seeding=0.2, consolidation=0.5)) == "consolidation"


def test_zero_a_kills_raw():
    assert index(0.9, 0.9, 0.9, 0.0)["ti_raw"] == 0.0


def test_organic_survives_zero_a():
    result = index(0.9, 0.9, 0.9, 0.0)

    assert result["ti_organic"] > 0
    assert result["organic_dominant"]


def test_geo_is_cube_root():
    result = index(0.8, 0.8, 0.8, 0.8)

    assert abs(result["ti_geo"] - result["ti_raw"] ** (1 / 3)) < 1e-9


def test_stage_boundaries():
    assert stage(0.1) == "seeding"
    assert stage(0.45) == "consolidation"
    assert stage(0.9) == "stabilization"


def test_stage_exact_edges():
    assert stage(0.30) == "consolidation"
    assert stage(0.60) == "stabilization"
