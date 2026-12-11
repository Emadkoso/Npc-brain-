from sentience.meta import MetaMonitor
from sentience.self_model import SelfModel


def test_self_model_records_episode_and_brier_score():
    sm = SelfModel()
    sm.record_prediction_outcome(predicted_prob=0.9, actual_success=True)
    sm.record_prediction_outcome(predicted_prob=0.8, actual_success=False)
    sm.record_episode(
        scenario="grid_unknown",
        success=True,
        steps=25,
        stuck_events=1,
        escape_successes=1,
        deceptions_detected=2,
        deceptions_encountered=2,
        false_trust=0,
    )
    summary = sm.summary()
    assert summary["success_rate_per_scenario"]["grid_unknown"] == 1.0
    assert summary["escape_success_rate"] == 1.0
    assert 0.0 <= summary["confidence_calibration"] <= 1.0
    assert summary["deception_recall"] == 1.0


def test_meta_monitor_intervenes_on_repeated_astar_failure_and_low_energy():
    mm = MetaMonitor()
    intervention1 = mm.evaluate(
        is_stuck=False,
        has_contradiction=True,
        astar_failed=True,
        energy=10.0,
        max_energy=100.0,
        energy_drop_rate=3.0,
        estimated_steps_to_goal=10,
        confidence=0.2,
    )
    assert intervention1.should_raise_hazard_cost is True
    assert intervention1.should_demote_goal is False

    # Second consecutive A* failure -> demote unreachable goal & activate escape
    intervention2 = mm.evaluate(
        is_stuck=False,
        has_contradiction=False,
        astar_failed=True,
        energy=7.0,
        max_energy=100.0,
        energy_drop_rate=3.0,
        estimated_steps_to_goal=10,
        confidence=0.2,
    )
    assert intervention2.should_demote_goal is True
    assert intervention2.should_activate_escape is True
    assert intervention2.should_reorder_subgoals is True
