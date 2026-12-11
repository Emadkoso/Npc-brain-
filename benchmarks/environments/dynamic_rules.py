"""3. dynamic_rules — relay activation, gate opening/closing, and moving walls."""

from __future__ import annotations

from benchmarks.environments.base import GridWorld
from sentience.types import Coord, TileType


class DynamicRulesWorld(GridWorld):
    def __init__(self, seed: int = 0, size: int = 15) -> None:
        super().__init__(width=size, height=size, seed=seed, max_energy=150.0, scenario_name="dynamic_rules")
        self.npc_pos = (1, 1)
        self.gate_coord: Coord = (size // 2, size // 2)
        self.relay_coord: Coord = (2, size // 2)
        self.moving_wall: Coord = (size // 2 + 2, 3)

        # Build wall barrier across middle with a single gate
        for y in range(1, size - 1):
            if y != size // 2:
                self.set_tile((size // 2, y), TileType.WALL.value)
        self.set_tile(self.gate_coord, TileType.GATE.value)
        self.set_tile(self.relay_coord, TileType.RELAY.value)
        self.set_tile((size - 2, size - 2), TileType.GOAL.value)

    def on_step_hook(self) -> None:
        # Gate toggles every 18 steps if relay not activated; relay keeps it open
        if not self.relays_active.get(self.relay_coord, False):
            self.gates_open[self.gate_coord] = (self.step_count % 18) >= 9
        # Moving wall shifts periodically
        if self.step_count % 12 == 0:
            x, y = self.moving_wall
            if self.grid.get((x, y)) == TileType.WALL.value:
                self.grid[(x, y)] = TileType.EMPTY.value
            ny = 3 if y == 4 else 4
            if (x, ny) != self.npc_pos:
                self.grid[(x, ny)] = TileType.WALL.value
                self.moving_wall = (x, ny)


def make_env(seed: int = 0, size: int = 15) -> DynamicRulesWorld:
    return DynamicRulesWorld(seed=seed, size=size)
