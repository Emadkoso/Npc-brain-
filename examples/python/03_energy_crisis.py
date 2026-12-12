"""Example 03: Surviving energy starvation by prioritizing caches and avoiding hazards."""

from benchmarks.environments.energy_starvation import make_env
from benchmarks.metrics import run_episode
from benchmarks.baselines.sentience_full import SentienceFullAgent

if __name__ == "__main__":
    env = make_env(seed=0)
    agent = SentienceFullAgent(seed=0, max_energy=env.max_energy)
    res = run_episode(env, agent, max_steps=200)
    print(f"Completed={res.goal_completed}, Steps={res.steps}, EnergyUsed={res.energy_used}, RemainingEnergy={env.energy}")
