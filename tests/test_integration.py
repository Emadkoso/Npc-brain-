"""Integration and Anti-Cheat tests for SENTIENCE SDK."""

from benchmarks.baselines.astar_belief_only import AStarBeliefOnlyAgent
from benchmarks.baselines.sentience_full import SentienceFullAgent
from benchmarks.environments.base import GridWorld
from benchmarks.environments.deception import make_env as make_deception_env
from benchmarks.metrics import run_episode
from benchmarks.run_all import make_multi_hop_env, make_stuck_recovery_env
from sentience.brain import NPCBrain
from sentience.registry import ToolRegistry
from sentience.types import ActionType, TileType


def test_partial_observability_enforced_radius_3():
    env = GridWorld(width=15, height=15, seed=0, vision_radius=3)
    env.npc_pos = (7, 7)
    obs = env.get_observation()
    for cell in obs.visible_cells:
        assert abs(cell.x - 7) <= 3
        assert abs(cell.y - 7) <= 3


def test_no_hidden_map_leakage_into_astar():
    env1 = GridWorld(width=15, height=15, seed=1, vision_radius=3)
    env2 = GridWorld(width=15, height=15, seed=1, vision_radius=3)
    # Place walls far outside radius=3
    for y in range(1, 14):
        env2.set_tile((12, y), TileType.WALL.value)

    b1 = NPCBrain(seed=1)
    b2 = NPCBrain(seed=1)
    cmd1 = b1.step(env1.get_observation())
    cmd2 = b2.step(env2.get_observation())
    assert cmd1.nodes_expanded == cmd2.nodes_expanded
    assert cmd1.action == cmd2.action


def test_budget_parity_with_baseline():
    s = SentienceFullAgent(seed=0, max_nodes=200)
    b = AStarBeliefOnlyAgent(seed=0, max_nodes=200)
    assert s.brain.budget.max_nodes_expanded_per_tick == 200
    assert b.budget.max_nodes_expanded_per_tick == 200


def test_goal_completion_not_triggered_by_proximity():
    env = GridWorld(width=7, height=7, seed=0)
    env.npc_pos = (4, 5)
    env.set_tile((5, 5), TileType.GOAL.value)
    assert env.goal_reached is False
    env.step(ActionType.WAIT)
    assert env.goal_reached is False
    env.step(ActionType.MOVE_E)
    assert env.goal_reached is True


def test_deterministic_seed_reproducibility():
    e1 = make_deception_env(seed=7)
    e2 = make_deception_env(seed=7)
    a1 = SentienceFullAgent(seed=7, max_energy=e1.max_energy)
    a2 = SentienceFullAgent(seed=7, max_energy=e2.max_energy)
    r1 = run_episode(e1, a1, max_steps=150)
    r2 = run_episode(e2, a2, max_steps=150)
    assert r1.steps == r2.steps
    assert r1.reward == r2.reward
    assert r1.goal_completed == r2.goal_completed


def test_autonomous_multi_hop_key_door_goal():
    env = make_multi_hop_env(seed=0)
    agent = SentienceFullAgent(seed=0, max_energy=env.max_energy)
    res = run_episode(env, agent, max_steps=300)
    assert res.goal_completed is True
    assert env.has_key is True


def test_autonomous_u_trap_escape():
    env = make_stuck_recovery_env(seed=0)
    agent = SentienceFullAgent(seed=0, max_energy=env.max_energy)
    res = run_episode(env, agent, max_steps=250)
    assert res.goal_completed is True


def test_tool_registry_inspects_environment():
    info = ToolRegistry.inspect_environment()
    assert info["python_3_9_plus"] is True
    assert info["headless_runtime"] is True
