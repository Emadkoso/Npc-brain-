from sentience.anti_stuck import AntiStuckMonitor


def test_detects_stall_and_triggers_escape():
    mon = AntiStuckMonitor(stall_threshold=3, oscillation_window=6)
    for step in range(3):
        mon.record_step(step=step, position=(2, 2), blocked=False, path_failed=False)
    assert mon.is_stuck() is True
    esc = mon.trigger_escape(current_pos=(2, 2), failed_target=(2, 3), step=3, ttl=5)
    assert esc.is_escaping is True
    assert mon.is_blacklisted((2, 3), step=4) is True
    assert mon.is_blacklisted((2, 3), step=10) is False


def test_detects_oscillation_abab():
    mon = AntiStuckMonitor(stall_threshold=5, oscillation_window=6)
    positions = [(1, 1), (1, 2), (1, 1), (1, 2), (1, 1), (1, 2)]
    for step, pos in enumerate(positions):
        mon.record_step(step=step, position=pos, blocked=False, path_failed=False)
    assert mon.is_stuck() is True
