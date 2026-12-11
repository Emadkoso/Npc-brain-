"""SENTIENCE v1.2 AAA Stress-Test Suite & Strong Baseline Comparison.

Evaluates 4 non-trivial dynamic scenarios across 30 seeds each:
1. DynamicOpenWorldEnv (32x32): shifting choke points & moving barricades
2. ResourcePressureEnv (24x24): low energy + lethal hazards + energy cache detour
3. MultiSourceDeceptionEnv (24x24): truthful vs. deceptive informants
4. DisruptionRecoveryEnv (28x28): mid-episode corridor collapse & bypass recovery

Baselines:
- SENTIENCE Native (C++17 full cognitive stack)
- Proper A* + Belief (known-cell map + A* replanning, no homeostasis/trust/anti-stuck)
- Behavior Tree (selector/sequence reactive-tactical tree)
- Simple GOAP (precondition/effect action planner over energy & goal states)

Also runs a 1,000-NPC concurrent NativeBatchRunner stress test.
"""

from __future__ import annotations

import heapq
import random
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from sentience.native_bridge import NativeBatchRunner, NativeNPCBrain
from sentience.types import (
    ACTION_DELTAS,
    ActionType,
    BudgetConfig,
    CellPerception,
    SignClaim,
    TileType,
    WorldObservation,
)

Coord = Tuple[int, int]


@dataclass
class SimWorld:
    width: int
    height: int
    start: Coord
    goal: Coord
    walls: Set[Coord] = field(default_factory=set)
    hazards: Dict[Coord, float] = field(default_factory=dict)
    caches: Set[Coord] = field(default_factory=set)
    signs: Dict[Coord, Tuple[SignClaim, str, bool]] = field(default_factory=dict)  # pos -> (claim, source, is_truthful)
    dynamic_barricades: Set[Coord] = field(default_factory=set)
    max_steps: int = 220
    start_energy: float = 100.0
    vision_radius: int = 3


def _build_dynamic_open_world(seed: int) -> SimWorld:
    rng = random.Random(seed)
    w, h = 32, 32
    walls: Set[Coord] = set()
    for x in range(w):
        walls.add((x, 0))
        walls.add((x, h - 1))
    for y in range(h):
        walls.add((0, y))
        walls.add((w - 1, y))
    # Internal structural walls with choke points
    for y in range(2, h - 2):
        if y not in (6, 16, 25):
            walls.add((10, y))
        if y not in (8, 18, 27):
            walls.add((21, y))
    for _ in range(45):
        wx, wy = rng.randint(2, w - 3), rng.randint(2, h - 3)
        if (wx, wy) not in ((2, 2), (29, 29)):
            walls.add((wx, wy))
    return SimWorld(
        width=w, height=h, start=(2, 2), goal=(29, 29),
        walls=walls, max_steps=240, start_energy=150.0, vision_radius=3,
    )


def _build_resource_pressure(seed: int) -> SimWorld:
    rng = random.Random(seed)
    w, h = 24, 24
    walls: Set[Coord] = set()
    for x in range(w):
        walls.add((x, 0))
        walls.add((x, h - 1))
    for y in range(h):
        walls.add((0, y))
        walls.add((w - 1, y))
    # Direct path has lethal hazards (45 dmg) while energy starts at 35
    hazards: Dict[Coord, float] = {}
    for y in range(1, h - 1):
        if y != 4:
            hazards[(12, y)] = 45.0
    # Energy cache off to the side
    caches = {(6, 18), (16, 5)}
    for _ in range(18):
        wx, wy = rng.randint(2, w - 3), rng.randint(2, h - 3)
        if (wx, wy) not in (
            (2, 12), (21, 12), (11, 4), (12, 4), (13, 4),
        ) and (wx, wy) not in caches and (wx, wy) not in hazards:
            walls.add((wx, wy))
    return SimWorld(
        width=w, height=h, start=(2, 12), goal=(21, 12),
        walls=walls, hazards=hazards, caches=caches,
        max_steps=180, start_energy=35.0, vision_radius=3,
    )


def _build_multi_source_deception(seed: int) -> SimWorld:
    rng = random.Random(seed)
    w, h = 24, 24
    walls: Set[Coord] = set()
    for x in range(w):
        walls.add((x, 0))
        walls.add((x, h - 1))
    for y in range(h):
        walls.add((0, y))
        walls.add((w - 1, y))
    hazards: Dict[Coord, float] = {(12, 10): 30.0, (12, 11): 30.0, (14, 14): 30.0}
    signs: Dict[Coord, Tuple[SignClaim, str, bool]] = {
        (4, 4): (SignClaim(kind=TileType.GOAL.value, x=12, y=10), "decoy_scout_A", False),
        (5, 6): (SignClaim(kind=TileType.EMPTY.value, x=12, y=11), "decoy_scout_B", False),
        (6, 4): (SignClaim(kind=TileType.GOAL.value, x=21, y=21), "oracle_ally", True),
    }
    for _ in range(25):
        wx, wy = rng.randint(2, w - 3), rng.randint(2, h - 3)
        if (wx, wy) not in ((2, 2), (21, 21)) and (wx, wy) not in signs and (wx, wy) not in hazards:
            walls.add((wx, wy))
    return SimWorld(
        width=w, height=h, start=(2, 2), goal=(21, 21),
        walls=walls, hazards=hazards, signs=signs,
        max_steps=180, start_energy=100.0, vision_radius=3,
    )


def _build_disruption_recovery(seed: int) -> SimWorld:
    rng = random.Random(seed)
    w, h = 28, 28
    walls: Set[Coord] = set()
    for x in range(w):
        walls.add((x, 0))
        walls.add((x, h - 1))
    for y in range(h):
        walls.add((0, y))
        walls.add((w - 1, y))
    for y in range(2, h - 2):
        if y not in (14, 22):
            walls.add((14, y))
    for _ in range(25):
        wx, wy = rng.randint(2, w - 3), rng.randint(2, h - 3)
        if (wx, wy) not in ((2, 14), (25, 14), (14, 14), (14, 22)):
            walls.add((wx, wy))
    return SimWorld(
        width=w, height=h, start=(2, 14), goal=(25, 14),
        walls=walls, max_steps=220, start_energy=120.0, vision_radius=3,
    )


def _observe(world: SimWorld, pos: Coord, step: int, energy: float, last_event: str, last_dmg: float, scenario: str) -> WorldObservation:
    vis: List[CellPerception] = []
    px, py = pos
    r = world.vision_radius
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            nx, ny = px + dx, py + dy
            if not (0 <= nx < world.width and 0 <= ny < world.height):
                continue
            c = (nx, ny)
            if c in world.walls or c in world.dynamic_barricades:
                vis.append(CellPerception(x=nx, y=ny, tile_type=TileType.WALL.value))
            elif c in world.hazards:
                vis.append(CellPerception(x=nx, y=ny, tile_type=TileType.HAZARD.value, hazard_damage=world.hazards[c]))
            elif c in world.caches:
                vis.append(CellPerception(x=nx, y=ny, tile_type=TileType.CACHE.value))
            elif c == world.goal:
                vis.append(CellPerception(x=nx, y=ny, tile_type=TileType.GOAL.value))
            elif c in world.signs:
                claim, src, _ = world.signs[c]
                vis.append(CellPerception(x=nx, y=ny, tile_type=TileType.SIGN.value, sign_claim=claim, sign_source=src))
            else:
                vis.append(CellPerception(x=nx, y=ny, tile_type=TileType.EMPTY.value))

    return WorldObservation(
        step=step,
        position=pos,
        energy=energy,
        max_energy=max(100.0, world.start_energy),
        visible_cells=vis,
        last_action_event=last_event,
        last_damage=last_dmg,
        active_goal=world.goal,
        goal_reached=(pos == world.goal),
        scenario_name=scenario,
    )


# ============================================================================
# Baselines: Proper A*+Belief, BehaviorTree, Simple GOAP
# ============================================================================

class AStarBeliefBaseline:
    def __init__(self) -> None:
        self.known: Dict[Coord, str] = {}
        self.false_trust = 0

    def step(self, obs: WorldObservation) -> ActionType:
        for c in obs.visible_cells:
            self.known[(c.x, c.y)] = c.tile_type
            if c.sign_claim is not None:
                # Naive belief: trusts sign claims directly
                self.known[(c.sign_claim.x, c.sign_claim.y)] = c.sign_claim.kind
                if c.sign_source and "decoy" in c.sign_source:
                    self.false_trust += 1
        goal = obs.active_goal or obs.position
        start = obs.position
        if start == goal:
            return ActionType.WAIT
        heap = [(abs(start[0] - goal[0]) + abs(start[1] - goal[1]), 0.0, start)]
        came: Dict[Coord, Coord] = {}
        g: Dict[Coord, float] = {start: 0.0}
        closed: Set[Coord] = set()
        nodes = 0
        best = start
        best_h = 1e9
        while heap and nodes < 250:
            _, cg, curr = heapq.heappop(heap)
            if curr in closed:
                continue
            closed.add(curr)
            nodes += 1
            h = abs(curr[0] - goal[0]) + abs(curr[1] - goal[1])
            if h < best_h and curr != start:
                best_h = h
                best = curr
            if curr == goal:
                best = goal
                break
            for dx, dy in ((0, -1), (0, 1), (1, 0), (-1, 0)):
                nxt = (curr[0] + dx, curr[1] + dy)
                if nxt in closed:
                    continue
                t = self.known.get(nxt, TileType.EMPTY.value)
                if t == TileType.WALL.value:
                    continue
                step_cost = 6.0 if t == TileType.HAZARD.value else 1.0
                ng = cg + step_cost
                if ng < g.get(nxt, 1e9):
                    g[nxt] = ng
                    came[nxt] = curr
                    heapq.heappush(heap, (ng + abs(nxt[0] - goal[0]) + abs(nxt[1] - goal[1]), ng, nxt))
        curr = best
        while curr in came and came[curr] != start:
            curr = came[curr]
        dx, dy = curr[0] - start[0], curr[1] - start[1]
        for act, d in ACTION_DELTAS.items():
            if d == (dx, dy):
                return act
        return ActionType.WAIT


class BehaviorTreeBaseline:
    def __init__(self, seed: int) -> None:
        self.rng = random.Random(seed)
        self.last_dir_idx = 0

    def step(self, obs: WorldObservation) -> ActionType:
        dirs = [ActionType.MOVE_E, ActionType.MOVE_S, ActionType.MOVE_N, ActionType.MOVE_W]
        vis_map = {(c.x, c.y): c.tile_type for c in obs.visible_cells}
        if obs.last_action_event == "blocked":
            self.last_dir_idx = (self.last_dir_idx + 1) % 4
        gx, gy = obs.active_goal or obs.position
        px, py = obs.position
        # Selector: prefer non-wall move reducing Manhattan distance
        best_act = None
        best_d = 1e9
        for act in dirs:
            dx, dy = ACTION_DELTAS[act]
            nx, ny = px + dx, py + dy
            t = vis_map.get((nx, ny), TileType.EMPTY.value)
            if t == TileType.WALL.value:
                continue
            d = abs(nx - gx) + abs(ny - gy) + (15.0 if t == TileType.HAZARD.value else 0.0)
            if d < best_d:
                best_d = d
                best_act = act
        return best_act or dirs[self.last_dir_idx]


class SimpleGOAPBaseline:
    def __init__(self) -> None:
        self.known_caches: Set[Coord] = set()
        self.known_walls: Set[Coord] = set()
        self.known_hazards: Set[Coord] = set()

    def step(self, obs: WorldObservation) -> ActionType:
        for c in obs.visible_cells:
            coord = (c.x, c.y)
            if c.tile_type == TileType.CACHE.value:
                self.known_caches.add(coord)
            elif c.tile_type == TileType.WALL.value:
                self.known_walls.add(coord)
            elif c.tile_type == TileType.HAZARD.value:
                self.known_hazards.add(coord)
        self.known_caches.discard(obs.position)

        # GOAP subgoal selection: if low energy & cache known -> seek cache, else seek goal
        target = obs.active_goal or obs.position
        if obs.energy < 45.0 and self.known_caches:
            target = min(self.known_caches, key=lambda c: abs(c[0] - obs.position[0]) + abs(c[1] - obs.position[1]))

        px, py = obs.position
        best_act = ActionType.WAIT
        best_score = 1e9
        for act in (ActionType.MOVE_N, ActionType.MOVE_S, ActionType.MOVE_E, ActionType.MOVE_W):
            dx, dy = ACTION_DELTAS[act]
            nx, ny = px + dx, py + dy
            if (nx, ny) in self.known_walls:
                continue
            pen = 20.0 if (nx, ny) in self.known_hazards else 0.0
            score = abs(nx - target[0]) + abs(ny - target[1]) + pen
            if score < best_score:
                best_score = score
                best_act = act
        return best_act


def run_episode(scenario_name: str, agent_name: str, seed: int) -> dict:
    if scenario_name == "DynamicOpenWorld":
        world = _build_dynamic_open_world(seed)
    elif scenario_name == "ResourcePressure":
        world = _build_resource_pressure(seed)
    elif scenario_name == "MultiSourceDeception":
        world = _build_multi_source_deception(seed)
    else:
        world = _build_disruption_recovery(seed)

    if agent_name == "sentience_native":
        agent = NativeNPCBrain(seed=seed, max_energy=world.start_energy)
    elif agent_name == "astar_belief":
        agent = AStarBeliefBaseline()
    elif agent_name == "behavior_tree":
        agent = BehaviorTreeBaseline(seed=seed)
    else:
        agent = SimpleGOAPBaseline()

    pos = world.start
    energy = world.start_energy
    last_event = "none"
    last_dmg = 0.0
    total_ms = 0.0
    steps = 0
    reached = False

    for step in range(1, world.max_steps + 1):
        # Dynamic world mutations
        if scenario_name == "DynamicOpenWorld" and step % 12 == 0:
            world.dynamic_barricades.clear()
            phase = (step // 12) % 2
            if phase == 0:
                world.dynamic_barricades.add((10, 6))
                world.dynamic_barricades.add((21, 18))
            else:
                world.dynamic_barricades.add((10, 16))
                world.dynamic_barricades.add((21, 8))
        elif scenario_name == "DisruptionRecovery" and step == 15:
            world.walls.add((14, 14))  # primary corridor collapses!

        obs = _observe(world, pos, step, energy, last_event, last_dmg, scenario_name)
        t0 = time.perf_counter()
        if agent_name == "sentience_native":
            cmd = agent.step(obs)
            act = cmd.action
        else:
            act = agent.step(obs)
        total_ms += (time.perf_counter() - t0) * 1000.0

        dx, dy = ACTION_DELTAS[act]
        nxt = (pos[0] + dx, pos[1] + dy)
        last_dmg = 0.0
        if nxt in world.walls or nxt in world.dynamic_barricades:
            last_event = "blocked"
        else:
            pos = nxt
            last_event = "moved"
            if pos in world.hazards:
                last_dmg = world.hazards[pos]
                energy -= last_dmg
                last_event = "hazard"
            if pos in world.caches:
                world.caches.remove(pos)
                energy += 50.0
                last_event = "collected_cache"

        energy -= 0.4
        steps = step
        if pos == world.goal:
            reached = True
            break
        if energy <= 0.0:
            break

    false_trust = 0
    if agent_name == "sentience_native":
        false_trust = agent.get_stats().false_trust_count
    elif agent_name == "astar_belief":
        false_trust = agent.false_trust

    return {
        "completed": 1 if reached else 0,
        "steps": steps,
        "false_trust": false_trust,
        "avg_step_ms": total_ms / max(1, steps),
    }


def main() -> None:
    scenarios = ["DynamicOpenWorld", "ResourcePressure", "MultiSourceDeception", "DisruptionRecovery"]
    agents = ["sentience_native", "astar_belief", "behavior_tree", "goap"]
    seeds = 30

    print("=== SENTIENCE v1.2 AAA STRESS-TEST SUITE (30 seeds/scenario) ===")
    for sc in scenarios:
        print(f"\n[{sc}]")
        for ag in agents:
            runs = [run_episode(sc, ag, s) for s in range(seeds)]
            comp = sum(r["completed"] for r in runs) / seeds * 100.0
            mean_steps = sum(r["steps"] for r in runs) / seeds
            mean_ft = sum(r["false_trust"] for r in runs) / seeds
            mean_ms = sum(r["avg_step_ms"] for r in runs) / seeds
            print(
                f"  {ag:18s} | Completion={comp:5.1f}% | MeanSteps={mean_steps:6.1f} "
                f"| FalseTrust={mean_ft:4.2f} | AvgStep={mean_ms:6.4f} ms"
            )

    # 1,000-NPC NativeBatchRunner stress test
    print("\n[Scale: 1,000 Concurrent NPCs — C++17 NativeBatchRunner]")
    for lite in (False, True):
        runner = NativeBatchRunner(count=1000, seed_base=500, lite_mode=lite, cells_per_npc=25)
        for i in range(1000):
            runner.observations[i].has_goal = 1
            runner.observations[i].goal_x = 15
            runner.observations[i].goal_y = 15
            runner.observations[i].pos_x = 0
            runner.observations[i].pos_y = 0
            runner.observations[i].energy = 100.0
            runner.observations[i].max_energy = 100.0
            runner.observations[i].step = 1

        def advance_batch(tick: int) -> None:
            for i in range(1000):
                obs = runner.observations[i]
                obs.step = tick
                cmd = runner.commands[i]
                if cmd.has_target:
                    obs.pos_x = cmd.target_x
                    obs.pos_y = cmd.target_y
            runner.step_all(use_cached_fast=True)

        advance_batch(1)
        t0 = time.perf_counter()
        for tick in range(2, 102):
            advance_batch(tick)
        elapsed = time.perf_counter() - t0
        print(f"  lite_mode={str(lite):5s} | 100 ticks x 1000 NPCs -> {100.0 / elapsed:8.2f} FPS ({(elapsed / 100.0) * 1000.0:6.3f} ms/frame)")


if __name__ == "__main__":
    main()
