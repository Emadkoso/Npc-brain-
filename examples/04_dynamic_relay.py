"""Example 04: Adapting to dynamic relays, gates, and moving walls."""

from benchmarks.environments.dynamic_rules import make_env
from benchmarks.metrics import run_episode
from benchmarks.baselines.sentience_full import SentienceFullAgent

if __name__ == "__main__":
    env = make_env(seed=0)
    agent = SentienceFullAgent(seed=0, max_energy=env.max_energy)
    res = run_episode(env, agent, max_steps=200)
    print(f"Completed={res.goal_completed}, Steps={res.steps}, MetaInterventions={agent.brain.meta.total_interventions}")
