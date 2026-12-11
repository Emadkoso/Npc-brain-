"""Architectural quality, save/load, thread-safety, scheduler, and error-resilience tests for SENTIENCE v1.1."""

from __future__ import annotations

import json
import threading

from sentience import NPCBrain, StaggeredScheduler
from sentience.types import (
    BudgetConfig,
    CellPerception,
    SignClaim,
    TileType,
    WorldObservation,
)


def test_save_load_json_roundtrip_consistency():
    brain = NPCBrain(seed=42, max_energy=120.0, budget=BudgetConfig(max_belief_size=500))
    obs0 = WorldObservation(
        step=0,
        position=(1, 1),
        energy=95.0,
        max_energy=120.0,
        visible_cells=[
            CellPerception(x=1, y=1, tile_type=TileType.EMPTY.value),
            CellPerception(
                x=2,
                y=1,
                tile_type=TileType.SIGN.value,
                sign_claim=SignClaim(kind="goal", x=8, y=8),
                sign_source="scout_1",
            ),
            CellPerception(x=1, y=2, tile_type=TileType.HAZARD.value, hazard_damage=12.0),
        ],
        active_goal=(8, 8),
    )
    brain.step(obs0)
    brain.prediction.learned_hazard_cost = 15.0
    brain.demoted_goals.add((4, 4))
    brain.finalize_episode("save_load_test", success=True, steps=12)

    raw_json = json.dumps(brain.to_dict())
    restored = NPCBrain.from_dict(json.loads(raw_json))

    assert restored.seed == brain.seed
    assert restored.total_ticks == brain.total_ticks
    assert restored.prediction.learned_hazard_cost == 15.0
    assert (4, 4) in restored.demoted_goals
    assert len(restored.beliefs.cells) == len(brain.beliefs.cells)
    assert restored.beliefs.get((1, 2)).observed_damage == 12.0
    assert restored.beliefs.get_source_trust("scout_1").claims_made == 1
    assert restored.self_model.scenarios["save_load_test"].successes == 1

    # Both brains must produce identical next command for the same next observation
    obs1 = WorldObservation(step=1, position=(2, 1), energy=94.0, max_energy=120.0, active_goal=(8, 8))
    c_orig = brain.step(obs1)
    c_rest = restored.step(obs1)
    assert c_orig.action == c_rest.action
    assert c_orig.target == c_rest.target


def test_invalid_and_nan_observations_handled_safely():
    brain = NPCBrain(seed=0, max_energy=100.0)
    bad_obs = WorldObservation(
        step=0,
        position=(1, 1),
        energy=float("nan"),
        max_energy=-10.0,
        visible_cells=None,  # type: ignore[arg-type]
        last_action_event="unexpected_custom_event",
        last_damage=float("inf"),
    )
    cmd = brain.step(bad_obs)
    assert cmd is not None
    assert 0.0 <= cmd.confidence <= 1.0
    assert 0.0 <= cmd.stress <= 1.0
    snap = brain.get_debug_snapshot()
    assert snap["energy"] >= 0.0
    assert snap["total_ticks"] == 1


def test_thread_safe_concurrent_steps_and_snapshot():
    brain = NPCBrain(seed=5, max_energy=100.0, thread_safe=True)
    errors = []

    def worker(offset: int) -> None:
        try:
            for s in range(50):
                obs = WorldObservation(
                    step=offset * 100 + s,
                    position=(2, 2),
                    energy=90.0,
                    max_energy=100.0,
                    visible_cells=[CellPerception(x=2, y=2, tile_type=TileType.EMPTY.value)],
                    active_goal=(6, 6),
                )
                brain.step(obs)
                _ = brain.get_debug_snapshot()
        except Exception as exc:  # pragma: no cover
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors
    assert brain.total_ticks == 200


def test_staggered_scheduler_multi_npc_lifecycle_and_safety():
    sched = StaggeredScheduler(stagger_groups=4)
    for i in range(8):
        sched.register(f"npc_{i}", NPCBrain(seed=i, max_energy=100.0))

    # Creation & destruction
    sched.register("temp_npc", NPCBrain(seed=99))
    sched.unregister("temp_npc")

    obs_map = {
        f"npc_{i}": WorldObservation(
            step=0,
            position=(1, 1),
            energy=100.0,
            max_energy=100.0,
            visible_cells=[CellPerception(x=1, y=1, tile_type=TileType.EMPTY.value)],
            active_goal=(8, 8),
        )
        for i in range(8)
    }
    cmds0, stats0 = sched.step_all(obs_map, tick=0)
    assert stats0.total_npcs == 8
    assert stats0.full_cognitive_updates == 8  # No cached path yet

    # Tick 1: most NPCs can use cached fast path, except npc_2 which reports 'blocked'
    obs_map1 = {
        f"npc_{i}": WorldObservation(
            step=1,
            position=cmds0[f"npc_{i}"].target or (1, 1),
            energy=99.0,
            max_energy=100.0,
            visible_cells=[],
            last_action_event="blocked" if i == 2 else "moved",
            active_goal=(8, 8),
        )
        for i in range(8)
    }
    cmds1, stats1 = sched.step_all(obs_map1, tick=1)
    assert stats1.total_npcs == 8
    assert cmds1["npc_2"].algorithm_used != "A*_CACHED"


def test_memory_boundary_consolidation_enforced():
    brain = NPCBrain(seed=0, budget=BudgetConfig(max_belief_size=15, max_belief_updates_per_tick=100))
    cells = [CellPerception(x=x, y=y, tile_type=TileType.EMPTY.value) for x in range(10) for y in range(4)]
    brain.step(WorldObservation(step=0, position=(0, 0), energy=100.0, max_energy=100.0, visible_cells=cells))
    assert len(brain.beliefs.cells) <= 15
