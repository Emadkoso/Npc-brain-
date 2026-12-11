"""Base GridWorld environment for SENTIENCE benchmarks (partial observability, radius=3)."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from sentience.types import (
    ACTION_DELTAS,
    ActionType,
    CellPerception,
    Coord,
    SignClaim,
    TileType,
    WorldObservation,
)


@dataclass
class DelayedTrap:
    coord: Coord
    trigger_step: int
    damage: float


class GridWorld:
    """Dynamic, partially observable GridWorld (default 15x15, vision radius=3)."""

    def __init__(
        self,
        width: int = 15,
        height: int = 15,
        seed: int = 0,
        vision_radius: int = 3,
        max_energy: float = 100.0,
        max_steps: int = 500,
        scenario_name: str = "grid_unknown",
    ) -> None:
        self.width = width
        self.height = height
        self.seed = seed
        self.rng = random.Random(seed)
        self.vision_radius = vision_radius
        self.max_energy = max_energy
        self.max_steps = max_steps
        self.scenario_name = scenario_name

        self.grid: Dict[Coord, str] = {}
        self.overlays: Dict[Coord, str] = {}
        self.hazard_damage: Dict[Coord, float] = {}
        self.signs: Dict[Coord, Tuple[SignClaim, str]] = {}
        self.gates_open: Dict[Coord, bool] = {}
        self.relays_active: Dict[Coord, bool] = {}
        self.delayed_traps: List[DelayedTrap] = []

        self.npc_pos: Coord = (1, 1)
        self.goals: Set[Coord] = set()
        self.keys: Set[Coord] = set()
        self.doors: Set[Coord] = set()
        self.caches: Set[Coord] = set()

        self.step_count: int = 0
        self.energy: float = max_energy
        self.has_key: bool = False
        self.goal_reached: bool = False
        self.total_reward: float = 0.0
        self.energy_used: float = 0.0
        self.last_event: str = "none"
        self.last_damage: float = 0.0
        self.done: bool = False

        self._init_empty_bordered()

    def _init_empty_bordered(self) -> None:
        for x in range(self.width):
            for y in range(self.height):
                if x == 0 or y == 0 or x == self.width - 1 or y == self.height - 1:
                    self.grid[(x, y)] = TileType.WALL.value
                else:
                    self.grid[(x, y)] = TileType.EMPTY.value

    def set_tile(self, coord: Coord, tile_type: str, damage: float = 0.0, overlay: Optional[str] = None) -> None:
        self.grid[coord] = tile_type
        if damage > 0:
            self.hazard_damage[coord] = damage
        if overlay is not None:
            self.overlays[coord] = overlay
        if tile_type == TileType.GOAL.value:
            self.goals.add(coord)
        elif tile_type == TileType.KEY.value:
            self.keys.add(coord)
        elif tile_type == TileType.DOOR.value:
            self.doors.add(coord)
        elif tile_type == TileType.CACHE.value:
            self.caches.add(coord)
        elif tile_type == TileType.GATE.value:
            self.gates_open[coord] = False
        elif tile_type == TileType.RELAY.value:
            self.relays_active[coord] = False

    def add_sign(self, coord: Coord, claim: SignClaim, source_id: str) -> None:
        self.grid[coord] = TileType.SIGN.value
        self.signs[coord] = (claim, source_id)

    def get_observation(self) -> WorldObservation:
        visible: List[CellPerception] = []
        nx, ny = self.npc_pos
        for dx in range(-self.vision_radius, self.vision_radius + 1):
            for dy in range(-self.vision_radius, self.vision_radius + 1):
                cx, cy = nx + dx, ny + dy
                if 0 <= cx < self.width and 0 <= cy < self.height:
                    coord = (cx, cy)
                    tt = self.grid.get(coord, TileType.EMPTY.value)
                    ov = self.overlays.get(coord)
                    sc, src = self.signs.get(coord, (None, None))
                    # Hide exact hazard damage until stepped on, except for visible hazards
                    hd = self.hazard_damage.get(coord) if coord == self.npc_pos else None
                    visible.append(
                        CellPerception(
                            x=cx,
                            y=cy,
                            tile_type=tt,
                            overlay=ov,
                            sign_claim=sc,
                            sign_source=src,
                            hazard_damage=hd,
                            relay_active=self.relays_active.get(coord),
                            gate_open=self.gates_open.get(coord),
                        )
                    )
        return WorldObservation(
            step=self.step_count,
            position=self.npc_pos,
            energy=self.energy,
            max_energy=self.max_energy,
            visible_cells=visible,
            last_action_event=self.last_event,
            last_damage=self.last_damage,
            active_goal=None,  # Unknown unless seen!
            has_key=self.has_key,
            goal_reached=self.goal_reached,
            scenario_name=self.scenario_name,
        )

    def on_step_hook(self) -> None:
        """Override in dynamic environments for rule changes."""
        pass

    def step(self, action: ActionType) -> WorldObservation:
        if self.done:
            return self.get_observation()

        self.step_count += 1
        self.last_damage = 0.0
        self.last_event = "moved"

        # Process delayed traps first
        remaining_traps: List[DelayedTrap] = []
        for dt in self.delayed_traps:
            if self.step_count >= dt.trigger_step:
                if abs(self.npc_pos[0] - dt.coord[0]) + abs(self.npc_pos[1] - dt.coord[1]) <= 1:
                    self.energy -= dt.damage
                    self.last_damage += dt.damage
                    self.last_event = "trap"
            else:
                remaining_traps.append(dt)
        self.delayed_traps = remaining_traps

        dx, dy = ACTION_DELTAS[action]
        target = (self.npc_pos[0] + dx, self.npc_pos[1] + dy)

        if action in (ActionType.MOVE_N, ActionType.MOVE_S, ActionType.MOVE_E, ActionType.MOVE_W):
            self.energy -= 1.0
            self.energy_used += 1.0
            tt = self.grid.get(target, TileType.WALL.value)

            if tt == TileType.WALL.value or tt == TileType.PIT.value:
                self.last_event = "blocked"
            elif tt == TileType.DOOR.value and not self.has_key:
                self.last_event = "blocked"
            elif tt == TileType.GATE.value and not self.gates_open.get(target, False):
                self.last_event = "blocked"
            else:
                if tt == TileType.DOOR.value and self.has_key:
                    self.grid[target] = TileType.EMPTY.value
                    self.doors.discard(target)
                    self.last_event = "unlocked_door"
                self.npc_pos = target
                self._apply_cell_effects(target)
        elif action == ActionType.INTERACT:
            self.energy -= 0.5
            self.energy_used += 0.5
            self._apply_cell_effects(self.npc_pos, interact=True)
        else:  # WAIT
            self.energy -= 0.25
            self.energy_used += 0.25
            self.last_event = "none"

        self.on_step_hook()

        if self.energy <= 0:
            self.energy = 0.0
            self.done = True
        elif self.goal_reached or self.step_count >= self.max_steps:
            self.done = True

        return self.get_observation()

    def _apply_cell_effects(self, pos: Coord, interact: bool = False) -> None:
        tt = self.grid.get(pos, TileType.EMPTY.value)
        ov = self.overlays.get(pos)

        if tt == TileType.KEY.value:
            self.has_key = True
            self.grid[pos] = TileType.EMPTY.value
            self.keys.discard(pos)
            self.total_reward += 15.0
            self.last_event = "picked_key"
        elif tt == TileType.CACHE.value:
            self.energy = min(self.max_energy, self.energy + 35.0)
            self.grid[pos] = TileType.EMPTY.value
            self.caches.discard(pos)
            self.total_reward += 10.0
            self.last_event = "collected_cache"
        elif tt == TileType.RELAY.value:
            self.relays_active[pos] = True
            # Activating relay opens all gates
            for g in list(self.gates_open.keys()):
                self.gates_open[g] = True
            self.last_event = "moved"
        elif tt == TileType.GOAL.value:
            self.goal_reached = True
            self.total_reward += 100.0
            self.last_event = "goal_reached"
        elif tt == TileType.HAZARD.value:
            dmg = self.hazard_damage.get(pos, 5.0)
            self.energy -= dmg
            self.last_damage += dmg
            self.last_event = "hazard"

        if ov == "crack":
            dmg = self.hazard_damage.get(pos, 3.0)
            self.energy -= dmg
            self.last_damage += dmg
            self.last_event = "crack"
        elif ov == "trap":
            # Schedules delayed explosion in 3 ticks
            self.delayed_traps.append(DelayedTrap(coord=pos, trigger_step=self.step_count + 3, damage=8.0))
            del self.overlays[pos]
            self.last_event = "trap"
