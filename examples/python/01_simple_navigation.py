"""Example 01: Simple navigation in a partially observable unknown grid."""

from benchmarks.environments.grid_unknown import make_env
from benchmarks.metrics import run_episode
from benchmarks.baselines.sentience_full import SentienceFullAgent

if __name__ == "__main__":
    env = make_env(seed=0)
    agent = SentienceFullAgent(seed=0, max_energy=env.max_energy)
    res = run_episode(env, agent, max_steps=200)
    print(f"Completed={res.goal_completed}, Steps={res.steps}, Reward={res.reward}, BeliefRecall={res.belief_recall_accuracy}")
