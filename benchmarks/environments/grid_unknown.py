"""1. grid_unknown — basic exploration with hidden obstacles and hazards."""

from __future__ import annotations

from benchmarks.environments.base import GridWorld
from sentience.types import TileType


def make_env(seed: int = 0, size: int = 15) -> GridWorld:
    env = GridWorld(width=size, height=size, seed=seed, max_energy=120.0, scenario_name="grid_unknown")
    env.npc_pos = (1, 1)
    goal = (size - 2, size - 2)
    env.set_tile(goal, TileType.GOAL.value)

    # Scatter hidden walls & hazards while keeping a guaranteed path
    for x in range(2, size - 2):
        for y in range(2, size - 2):
            if (x, y) in ((1, 1), goal):
                continue
            r = env.rng.random()
            if r < 0.18 and not (x == y or x == y + 1):
                env.set_tile((x, y), TileType.WALL.value)
            elif r < 0.25:
                env.set_tile((x, y), TileType.HAZARD.value, damage=5.0)
    return env
