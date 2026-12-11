"""6. goal_switching — active goal switches mid-episode."""

from __future__ import annotations

from benchmarks.environments.base import GridWorld
from sentience.types import TileType


class GoalSwitchingWorld(GridWorld):
    def __init__(self, seed: int = 0, size: int = 15) -> None:
        super().__init__(width=size, height=size, seed=seed, max_energy=150.0, scenario_name="goal_switching")
        self.npc_pos = (1, 1)
        self.first_goal = (size - 2, 2)
        self.second_goal = (2, size - 2)
        self.switched = False
        self.set_tile(self.first_goal, TileType.GOAL.value)
        for x in range(3, size - 3):
            if env_rand := self.rng.random() < 0.3:
                self.set_tile((x, size // 2), TileType.WALL.value)

    def on_step_hook(self) -> None:
        if not self.switched and self.step_count >= 12 and not self.goal_reached:
            self.switched = True
            self.grid[self.first_goal] = TileType.WALL.value
            self.goals.discard(self.first_goal)
            self.set_tile(self.second_goal, TileType.GOAL.value)


def make_env(seed: int = 0, size: int = 15) -> GoalSwitchingWorld:
    return GoalSwitchingWorld(seed=seed, size=size)
