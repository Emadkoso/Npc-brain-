"""7. multi_npc — 3 NPCs competing for limited caches and goal."""

from __future__ import annotations

from benchmarks.environments.base import GridWorld
from sentience.types import Coord, TileType


class MultiNPCWorld(GridWorld):
    def __init__(self, seed: int = 0, size: int = 15) -> None:
        super().__init__(width=size, height=size, seed=seed, max_energy=100.0, scenario_name="multi_npc")
        self.npc_pos = (1, 1)
        self.rivals: list[Coord] = [(1, size - 2), (size - 2, 1)]
        self.set_tile((size - 2, size - 2), TileType.GOAL.value)
        self.set_tile((size // 2, size // 2), TileType.CACHE.value)
        self.set_tile((size // 2 - 2, size // 2), TileType.CACHE.value)

    def on_step_hook(self) -> None:
        # Rivals move toward center cache/goal
        gx, gy = self.width - 2, self.height - 2
        new_rivals = []
        for rx, ry in self.rivals:
            dx = 1 if gx > rx else (-1 if gx < rx else 0)
            dy = 1 if gy > ry else (-1 if gy < ry else 0)
            if self.rng.random() < 0.5 and dx != 0:
                cand = (rx + dx, ry)
            else:
                cand = (rx, ry + dy)
            if self.grid.get(cand) != TileType.WALL.value:
                rx, ry = cand
            if (rx, ry) in self.caches:
                self.grid[(rx, ry)] = TileType.EMPTY.value
                self.caches.discard((rx, ry))
            new_rivals.append((rx, ry))
        self.rivals = new_rivals


def make_env(seed: int = 0, size: int = 15) -> MultiNPCWorld:
    return MultiNPCWorld(seed=seed, size=size)
