"""Tests for the C++17 native cognitive core and Python ctypes bindings."""

import math
from sentience.native_bridge import NativeBatchRunner, NativeNPCBrain, is_native_available
from sentience.types import ActionType, BudgetConfig, CellPerception, SignClaim, TileType, WorldObservation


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
