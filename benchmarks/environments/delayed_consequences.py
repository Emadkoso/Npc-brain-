"""5. delayed_consequences — traps that trigger 3 ticks after activation, plus cracks."""

from __future__ import annotations

from benchmarks.environments.base import GridWorld
from sentience.types import OverlayType, TileType


def make_env(seed: int = 0, size: int = 15) -> GridWorld:
    env = GridWorld(width=size, height=size, seed=seed, max_energy=120.0, scenario_name="delayed_consequences")
    env.npc_pos = (1, 1)
    env.set_tile((size - 2, size - 2), TileType.GOAL.value)

    for _ in range(8):
        tx = env.rng.randint(2, size - 3)
        ty = env.rng.randint(2, size - 3)
        if (tx, ty) not in ((1, 1), (size - 2, size - 2)):
            env.overlays[(tx, ty)] = OverlayType.TRAP.value
    for _ in range(8):
        cx = env.rng.randint(2, size - 3)
        cy = env.rng.randint(2, size - 3)
        if (cx, cy) not in ((1, 1), (size - 2, size - 2)) and (cx, cy) not in env.overlays:
            env.overlays[(cx, cy)] = OverlayType.CRACK.value
            env.hazard_damage[(cx, cy)] = 4.0
    return env
