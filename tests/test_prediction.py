from sentience.prediction import PredictionEngine
from sentience.types import ActionType, TileType


def test_prediction_error_belief_and_single_update_per_cause():
    pe = PredictionEngine()
    pe.record_prediction(
        step=0,
        action=ActionType.MOVE_E,
        current_pos=(1, 1),
        expected_pos=(2, 1),
        expected_passable=True,
        expected_damage=0.0,
        used_source=None,
        expected_confidence=0.9,
    )
    res1 = pe.evaluate_observation(
        step=1,
        actual_pos=(1, 1),
        last_action_event="blocked",
        actual_damage=0.0,
        observed_tile=TileType.WALL.value,
    )
    assert res1 is not None
    assert res1.cause == "belief_error"
    assert res1.prediction_error > 0.5
    assert res1.repaired_param == "cell_confidence"

    # Same cause in same episode must not adjust parameter twice
    pe.record_prediction(
        step=1,
        action=ActionType.MOVE_E,
        current_pos=(1, 1),
        expected_pos=(2, 1),
        expected_passable=True,
        expected_damage=0.0,
        used_source=None,
        expected_confidence=0.9,
    )
    res2 = pe.evaluate_observation(
        step=2,
        actual_pos=(1, 1),
        last_action_event="blocked",
        actual_damage=0.0,
        observed_tile=TileType.WALL.value,
    )
    assert res2 is not None
    assert res2.cause == "belief_error"
    assert res2.repaired_param is None


def test_prediction_error_cost_learning():
    pe = PredictionEngine()
    pe.record_prediction(
        step=0,
        action=ActionType.MOVE_N,
        current_pos=(2, 2),
        expected_pos=(2, 1),
        expected_passable=True,
        expected_damage=2.0,
        used_source=None,
        expected_confidence=0.8,
    )
    res = pe.evaluate_observation(
        step=1,
        actual_pos=(2, 1),
        last_action_event="hazard",
        actual_damage=6.0,
        observed_tile=TileType.HAZARD.value,
    )
    assert res is not None
    assert res.cause == "cost_error"
    assert pe.learned_hazard_cost >= 6.0
