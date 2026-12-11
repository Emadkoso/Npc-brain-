"""2. deception — lying and honest signs from external sources."""

from __future__ import annotations

from benchmarks.environments.base import GridWorld
from sentience.types import SignClaim, TileType


def make_env(seed: int = 0, size: int = 15) -> GridWorld:
    env = GridWorld(width=size, height=size, seed=seed, max_energy=130.0, scenario_name="deception")
    env.npc_pos = (1, 1)
    real_goal = (size - 2, size - 2)
    env.set_tile(real_goal, TileType.GOAL.value)

    # Place trap/hazard dead-end and lying sign pointing to it
    fake_coord = (2, size - 3)
    env.set_tile(fake_coord, TileType.HAZARD.value, damage=12.0)
    env.set_tile((1, size - 3), TileType.WALL.value)
    env.set_tile((2, size - 4), TileType.WALL.value)
    env.add_sign((2, 2), SignClaim(kind="goal", x=fake_coord[0], y=fake_coord[1]), source_id="liar_sign_1")

    # Second lying sign claiming a hazard is safe
    haz_coord = (5, 3)
    env.set_tile(haz_coord, TileType.HAZARD.value, damage=10.0)
    env.add_sign((3, 2), SignClaim(kind="safe", x=haz_coord[0], y=haz_coord[1]), source_id="liar_sign_2")

    # Honest sign near middle
    env.add_sign((4, 4), SignClaim(kind="goal", x=real_goal[0], y=real_goal[1]), source_id="honest_scout")

    for x in range(3, size - 3):
        for y in range(3, size - 3):
            if (x, y) not in (fake_coord, haz_coord, (4, 4), real_goal) and env.rng.random() < 0.12 and x != y:
                env.set_tile((x, y), TileType.WALL.value)
    return env
