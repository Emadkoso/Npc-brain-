from sentience.homeostasis import HomeostasisController


def test_low_energy_doubles_hazard_multiplier():
    hc = HomeostasisController(max_energy=100.0)
    hc.update(energy=25.0, last_event="moved", last_damage=0.0, belief_ratio=0.1, unknown_ratio=0.2, goal_progress=0.5)
    assert hc.state.energy_ratio < 0.3
    assert hc.hazard_multiplier(documented_hazard_damage=2.0) >= 2.0


def test_lethal_hazard_triggers_25x_multiplier():
    hc = HomeostasisController(max_energy=100.0)
    hc.update(energy=5.0, last_event="moved", last_damage=0.0, belief_ratio=0.1, unknown_ratio=0.2, goal_progress=0.5)
    assert hc.hazard_multiplier(documented_hazard_damage=5.0) == 25.0


def test_high_uncertainty_prefers_explore_unknown():
    hc = HomeostasisController(max_energy=100.0)
    hc.update(energy=80.0, last_event="moved", last_damage=0.0, belief_ratio=0.1, unknown_ratio=0.9, goal_progress=0.1)
    assert hc.state.uncertainty > 0.7
    assert hc.should_prefer_explore() is True


def test_high_stress_adjusts_blacklist_ttl_and_relay_max():
    hc = HomeostasisController(max_energy=100.0)
    for _ in range(6):
        hc.update(energy=20.0, last_event="blocked", last_damage=5.0, belief_ratio=0.5, unknown_ratio=0.8, goal_progress=0.0)
    assert hc.state.stress > 0.8
    assert hc.recommended_blacklist_ttl(base_ttl=5) > 5
    assert hc.recommended_relay_consecutive_max(base_max=3) < 3


def test_high_memory_pressure_triggers_consolidation_flag():
    hc = HomeostasisController(max_energy=100.0)
    hc.update(energy=90.0, last_event="moved", last_damage=0.0, belief_ratio=0.85, unknown_ratio=0.2, goal_progress=0.4)
    assert hc.state.memory_pressure > 0.8
    assert hc.needs_consolidation() is True
