"""Regression tests for SENTIENCE v1.0.2 audit, memory, belief integrity, uncertainty, evidence aging, and bridge."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from integrations.python_headless.runner import process_json_line
from sentience.beliefs import BeliefStore
from sentience.brain import NPCBrain
from sentience.meta import MetaMonitor
from sentience.self_model import SelfModel
from sentience.types import (
    ActionType,
    BudgetConfig,
    CellPerception,
    SignClaim,
    TileType,
    WorldObservation,
)


def test_memory_bounded_over_10000_ticks_and_warmup_stability():
    budget = BudgetConfig(
        max_tick_history=200,
        max_error_history=150,
        max_prediction_outcomes=300,
        max_pending_claims=100,
        claim_max_age_steps=50,
        max_belief_size=500,
    )
    brain = NPCBrain(seed=7, max_energy=100.0, budget=budget)

    cells = [
        CellPerception(x=x, y=y, tile_type=TileType.EMPTY.value)
        for x in range(1, 6)
        for y in range(1, 6)
    ]

    mem_after_1000 = 0.0
    for step in range(10000):
        obs = WorldObservation(
            step=step,
            position=(3, 3),
            energy=100.0,
            max_energy=100.0,
            visible_cells=cells,
            active_goal=(5, 5),
        )
        brain.step(obs)
        if step == 1000:
            mem_after_1000 = brain.memory_footprint_kb()

    mem_after_10000 = brain.memory_footprint_kb()
    assert brain.total_ticks == 10000
    assert len(brain.tick_times_ms) == 200
    assert len(brain.prediction.errors_history) == 150
    assert len(brain.self_model.prediction_outcomes) == 300
    assert brain.self_model.total_prediction_count == 9999
    # Memory after 10,000 ticks must remain bounded near warm-up footprint
    assert mem_after_10000 <= mem_after_1000 * 1.15 + 1.0


def test_cumulative_brier_preserved_after_ring_buffer_eviction():
    sm = SelfModel(max_prediction_outcomes=10)
    for i in range(100):
        sm.record_prediction_outcome(0.8, i % 2 == 0)
    assert len(sm.prediction_outcomes) == 10
    assert sm.total_prediction_count == 100
    # Exact expected Brier: 50*(0.2^2) + 50*(0.8^2) = 50*0.04 + 50*0.64 = 34.0 / 100 = 0.34
    assert abs(sm.brier_score() - 0.34) < 1e-9
    assert abs(sm.prediction_accuracy() - 0.5) < 1e-9


def test_episode_reset_preserves_long_term_learning_and_clears_episode_state():
    brain = NPCBrain(seed=3, persist_trust=True)
    brain.beliefs.evidence.support_source("oracle_sign")
    trust_before = brain.beliefs.get_source_trust("oracle_sign").trust_score
    brain.prediction.learned_hazard_cost = 18.0
    brain.demoted_goals.add((9, 9))
    brain.anti_stuck.blacklist[(2, 2)] = 50
    brain.meta.consecutive_astar_failures = 3

    for _ in range(5):
        brain.step(
            WorldObservation(
                step=0,
                position=(1, 1),
                energy=100.0,
                max_energy=100.0,
                visible_cells=[CellPerception(x=1, y=1, tile_type=TileType.EMPTY.value)],
            )
        )
        brain.reset_episode()

    assert len(brain.demoted_goals) == 0
    assert len(brain.anti_stuck.blacklist) == 0
    assert brain.meta.consecutive_astar_failures == 0
    assert len(brain.beliefs.cells) == 0
    assert brain.prediction.learned_hazard_cost == 18.0
    assert brain.beliefs.get_source_trust("oracle_sign").trust_score == trust_before


def test_belief_confidence_isolation_and_recovery():
    bs = BeliefStore()
    # Initial consistent observation for two independent cells (1,1) and (2,2)
    bs.update_from_observation(
        0,
        [
            CellPerception(x=1, y=1, tile_type=TileType.EMPTY.value),
            CellPerception(x=2, y=2, tile_type=TileType.EMPTY.value),
            CellPerception(x=3, y=3, tile_type=TileType.EMPTY.value),
        ],
    )
    assert bs.get((1, 1)).confidence == 1.0
    assert bs.get((2, 2)).confidence == 1.0
    assert bs.get((3, 3)).confidence == 1.0

    # Contradiction at (1,1) ONLY; (2,2) and (3,3) must NOT be contaminated
    stats = bs.update_from_observation(
        1,
        [
            CellPerception(x=1, y=1, tile_type=TileType.WALL.value),
            CellPerception(x=2, y=2, tile_type=TileType.EMPTY.value),
            CellPerception(x=3, y=3, tile_type=TileType.EMPTY.value),
        ],
    )
    assert stats["contradictions"] == 1
    assert bs.get((1, 1)).confidence == 0.7
    assert bs.get((2, 2)).confidence == 1.0
    assert bs.get((3, 3)).confidence == 1.0

    # Recovery after repeated reliable direct evidence at (1,1)
    bs.update_from_observation(2, [CellPerception(x=1, y=1, tile_type=TileType.WALL.value)])
    assert abs(bs.get((1, 1)).confidence - 0.85) < 1e-6
    bs.update_from_observation(3, [CellPerception(x=1, y=1, tile_type=TileType.WALL.value)])
    assert bs.get((1, 1)).confidence == 1.0


def test_local_uncertainty_separated_from_global_memory():
    brain = NPCBrain(seed=0, budget=BudgetConfig(local_uncertainty_radius=5, max_belief_size=5000, max_belief_updates_per_tick=500))

    # 1. Empty observation region
    empty_obs = WorldObservation(step=0, position=(0, 0), energy=100.0, max_energy=100.0, visible_cells=[])
    assert brain.compute_local_unknown_ratio(empty_obs) == 1.0

    # 2. Extensive global historical memory far away at (100..119, 100..119) = 400 cells
    far_cells = [
        CellPerception(x=x, y=y, tile_type=TileType.EMPTY.value)
        for x in range(100, 120)
        for y in range(100, 120)
    ]
    brain.beliefs.update_from_observation(0, far_cells)
    assert len(brain.beliefs.cells) == 400

    # NPC is at (0, 0) with only 3x3 visibility (9 cells) -> local uncertainty must be HIGH (> 0.9)
    local_3x3 = [
        CellPerception(x=x, y=y, tile_type=TileType.EMPTY.value)
        for x in range(-1, 2)
        for y in range(-1, 2)
    ]
    brain.beliefs.update_from_observation(1, local_3x3)
    obs_local = WorldObservation(step=1, position=(0, 0), energy=100.0, max_energy=100.0, visible_cells=local_3x3)
    unc_partial = brain.compute_local_unknown_ratio(obs_local)
    assert 0.85 < unc_partial < 1.0

    # 3. Fully observed 11x11 local region -> uncertainty == 0.0
    full_11x11 = [
        CellPerception(x=x, y=y, tile_type=TileType.EMPTY.value)
        for x in range(-5, 6)
        for y in range(-5, 6)
    ]
    brain.beliefs.update_from_observation(2, full_11x11)
    obs_full = WorldObservation(step=2, position=(0, 0), energy=100.0, max_energy=100.0, visible_cells=full_11x11)
    assert brain.compute_local_unknown_ratio(obs_full) == 0.0


def test_evidence_aging_and_meta_source_contradiction_signal():
    budget = BudgetConfig(claim_max_age_steps=20, max_pending_claims=50)
    bs = BeliefStore(budget=budget)

    # Register claim at step 0 from source_a
    bs.update_from_observation(
        0,
        [
            CellPerception(
                x=1,
                y=1,
                tile_type=TileType.SIGN.value,
                sign_claim=SignClaim(kind="goal", x=8, y=8),
                sign_source="source_a",
            )
        ],
    )
    trust_initial = bs.get_source_trust("source_a").trust_score

    # Visit (8,8) much later at step 50 (> claim_max_age_steps=20): must expire as stale, NOT punish source_a
    stats = bs.update_from_observation(50, [CellPerception(x=8, y=8, tile_type=TileType.WALL.value)])
    assert stats["stale_claims_expired"] >= 1
    assert stats["source_contradictions"] == 0
    assert bs.get_source_trust("source_a").trust_score == trust_initial

    # Fresh false claim at step 51 verified at step 52 -> must detect source contradiction
    bs.update_from_observation(
        51,
        [
            CellPerception(
                x=1,
                y=1,
                tile_type=TileType.SIGN.value,
                sign_claim=SignClaim(kind="goal", x=4, y=4),
                sign_source="liar_src",
            )
        ],
    )
    stats2 = bs.update_from_observation(52, [CellPerception(x=4, y=4, tile_type=TileType.WALL.value)])
    assert stats2["source_contradictions"] == 1
    assert bs.get_source_trust("liar_src").trust_score < trust_initial

    # MetaMonitor responds to source contradiction signal
    mm = MetaMonitor()
    mi = mm.evaluate(
        is_stuck=False,
        has_contradiction=False,
        astar_failed=False,
        energy=90.0,
        max_energy=100.0,
        energy_drop_rate=1.0,
        estimated_steps_to_goal=5,
        confidence=0.8,
        has_source_contradiction=True,
    )
    assert mi.source_contradiction_alert is True
    assert mi.should_reorder_subgoals is True


def test_multiple_npc_isolation_and_json_bridge_error_handling():
    brains = {}
    # Invalid JSON
    err1 = json.loads(process_json_line("{not valid json", brains))
    assert err1["status"] == "error"
    assert err1["error_type"] == "JSONDecodeError"

    # Missing required field
    err2 = json.loads(process_json_line(json.dumps({"step": 0}), brains))
    assert err2["status"] == "error"
    assert err2["error_type"] == "MissingFieldError"

    # Two isolated NPCs
    r1 = json.loads(
        process_json_line(
            json.dumps({"npc_id": "npc_a", "step": 0, "position": [1, 1], "energy": 100.0, "active_goal": [5, 5]}),
            brains,
        )
    )
    r2 = json.loads(
        process_json_line(
            json.dumps({"npc_id": "npc_b", "step": 0, "position": [10, 10], "energy": 80.0}),
            brains,
        )
    )
    assert r1["status"] == "ok" and r2["status"] == "ok"
    assert "npc_a" in brains and "npc_b" in brains
    assert brains["npc_a"].beliefs is not brains["npc_b"].beliefs
    assert brains["npc_a"].homeostasis.state.energy != brains["npc_b"].homeostasis.state.energy

    # Stats and reset commands
    st = json.loads(process_json_line(json.dumps({"command": "stats", "npc_id": "npc_a"}), brains))
    assert st["status"] == "ok" and st["total_ticks"] == 1
    rst = json.loads(process_json_line(json.dumps({"command": "reset", "npc_id": "npc_a"}), brains))
    assert rst["status"] == "ok" and rst["command"] == "reset"


def test_benchmark_script_syntax_and_module_invocation():
    script = Path("run_full_benchmark.sh")
    assert script.exists()
    content = script.read_text(encoding="utf-8")
    assert "python3 -m benchmarks.run_all" in content
    res = subprocess.run(["sh", "-n", str(script)], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
