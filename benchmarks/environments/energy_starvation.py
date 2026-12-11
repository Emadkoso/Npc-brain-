"""4. energy_starvation — very limited energy requiring caches and hazard avoidance."""

from __future__ import annotations

from benchmarks.environments.base import GridWorld
from sentience.types import TileType


def make_env(seed: int = 0, size: int = 15) -> GridWorld:
    # Start with only 22 energy; Manhattan distance to goal is 24, so cache is essential!
    env = GridWorld(width=size, height=size, seed=seed, max_energy=80.0, scenario_name="energy_starvation")
    env.energy = 24.0
    env.npc_pos = (1, 1)
    env.set_tile((size - 2, size - 2), TileType.GOAL.value)

    # Place energy caches along the route
    env.set_tile((4, 3), TileType.CACHE.value)
    env.set_tile((8, 8), TileType.CACHE.value)

    # Hazards that would kill an agent that doesn't avoid them
    for x in range(3, size - 3):
        for y in range(3, size - 3):
            if (x, y) not in ((4, 3), (8, 8)) and env.rng.random() < 0.16 and x != y:
                env.set_tile((x, y), TileType.HAZARD.value, damage=8.0)
    return env
