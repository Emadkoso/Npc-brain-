"""Tests for the C++17 native cognitive core and Python ctypes bindings."""

import math
from sentience.native_bridge import NativeBatchRunner, NativeNPCBrain, is_native_available
from sentience.types import ActionType, BudgetConfig, CellPerception, SignClaim, TileType, WorldObservation
from benchmarks.v12_aaa_stress_suite import _build_resource_pressure, run_episode


def test_native_library_loaded():
    assert is_native_available() is True


def test_native_deterministic_goal_navigation():
    b1 = NativeNPCBrain(seed=42, max_energy=100.0)
    b2 = NativeNPCBrain(seed=42, max_energy=100.0)

    cells = [
        CellPerception(x=0, y=0, tile_type=TileType.EMPTY.value),
        CellPerception(x=1, y=0, tile_type=TileType.WALL.value),
        CellPerception(x=0, y=1, tile_type=TileType.EMPTY.value),
        CellPerception(x=1, y=1, tile_type=TileType.GOAL.value),
    ]
    obs = WorldObservation(
        step=1,
        position=(0, 0),
        energy=100.0,
        max_energy=100.0,
        visible_cells=cells,
        active_goal=(1, 1),
    )

    c1 = b1.step(obs)
    c2 = b2.step(obs)
    assert c1.action == c2.action == ActionType.MOVE_S
    assert c1.target == c2.target == (0, 1)


def test_native_nan_sanitization():
    b = NativeNPCBrain(seed=7, max_energy=100.0)
    obs = WorldObservation(
        step=1,
        position=(0, 0),
        energy=float("nan"),
        max_energy=100.0,
        visible_cells=[CellPerception(x=0, y=0, tile_type=TileType.EMPTY.value)],
        last_damage=float("inf"),
        active_goal=(3, 0),
    )
    cmd = b.step(obs)
    assert math.isfinite(cmd.stress)
    assert math.isfinite(cmd.confidence)
    assert cmd.action in (ActionType.MOVE_E, ActionType.MOVE_N, ActionType.MOVE_S, ActionType.MOVE_W, ActionType.WAIT)


def test_native_deception_trust_filtering():
    b = NativeNPCBrain(seed=1, max_energy=100.0)
    obs = WorldObservation(
        step=1,
        position=(0, 0),
        energy=100.0,
        max_energy=100.0,
        visible_cells=[
            CellPerception(
                x=0,
                y=0,
                tile_type=TileType.SIGN.value,
                sign_claim=SignClaim(kind=TileType.GOAL.value, x=5, y=5),
                sign_source="liar_npc",
            )
        ],
    )
    b.step(obs)
    # Initial trust is 0.35 < 0.45 so unverified sign claim must not be blindly trusted
    assert b.get_source_trust("liar_npc") < 0.45


def test_native_batch_and_frame_slicing():
    runner = NativeBatchRunner(count=250, seed_base=100, lite_mode=True, cells_per_npc=9)
    for i in range(250):
        runner.observations[i].step = 1
        runner.observations[i].pos_x = 0
        runner.observations[i].pos_y = 0
        runner.observations[i].has_goal = 1
        runner.observations[i].goal_x = 5
        runner.observations[i].goal_y = 5

    runner.step_all(use_cached_fast=True)
    for i in range(250):
        assert runner.commands[i].has_target in (0, 1)

    # Frame-slicing with tiny budget should advance cursor cleanly
    stepped = runner.step_sliced(max_budget_us=50.0, use_cached_fast=True)
    assert 1 <= stepped <= 250


def test_native_low_energy_replans_cached_route_for_known_cache():
    brain = NativeNPCBrain(seed=5, max_energy=100.0)
    cells = [
        CellPerception(
            x=x,
            y=0,
            tile_type=TileType.GOAL.value if x == 5 else TileType.EMPTY.value,
        )
        for x in range(6)
    ]
    cells.append(CellPerception(x=1, y=1, tile_type=TileType.CACHE.value))

    first = WorldObservation(
        step=1,
        position=(0, 0),
        energy=100.0,
        max_energy=100.0,
        visible_cells=cells,
        active_goal=(5, 0),
    )
    assert brain.step(first).action == ActionType.MOVE_E

    low_energy = WorldObservation(
        step=2,
        position=(1, 0),
        energy=60.0,
        max_energy=100.0,
        visible_cells=cells,
        active_goal=(5, 0),
    )
    command = brain.step(low_energy, use_cached_fast=True)
    assert command.action == ActionType.MOVE_S
    assert command.target == (1, 1)


def test_native_cached_fast_replans_around_new_hazard():
    brain = NativeNPCBrain(seed=6, max_energy=100.0)
    safe_cells = [
        CellPerception(
            x=x,
            y=0,
            tile_type=TileType.GOAL.value if x == 4 else TileType.EMPTY.value,
        )
        for x in range(5)
    ]
    first = WorldObservation(
        step=1,
        position=(0, 0),
        energy=100.0,
        max_energy=100.0,
        visible_cells=safe_cells,
        active_goal=(4, 0),
    )
    assert brain.step(first).action == ActionType.MOVE_E

    changed_cells = [
        CellPerception(
            x=x,
            y=y,
            tile_type=(
                TileType.HAZARD.value
                if (x, y) == (2, 0)
                else TileType.GOAL.value
                if (x, y) == (4, 0)
                else TileType.EMPTY.value
            ),
            hazard_damage=45.0 if (x, y) == (2, 0) else None,
        )
        for y in range(2)
        for x in range(5)
    ]
    changed = WorldObservation(
        step=2,
        position=(1, 0),
        energy=100.0,
        max_energy=100.0,
        visible_cells=changed_cells,
        active_goal=(4, 0),
    )
    command = brain.step(changed, use_cached_fast=True)
    assert command.action == ActionType.MOVE_S
    assert command.target == (1, 1)


def test_resource_pressure_maps_preserve_the_safe_crossing_and_complete():
    for seed in range(30):
        world = _build_resource_pressure(seed)
        assert not any(coord in world.walls for coord in ((11, 4), (12, 4), (13, 4)))
        assert run_episode("ResourcePressure", "sentience_native", seed)["completed"] == 1
