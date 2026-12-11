"""Example 02: Detecting lying signs and adjusting source trust."""

from benchmarks.environments.deception import make_env
from benchmarks.metrics import run_episode
from benchmarks.baselines.sentience_full import SentienceFullAgent

if __name__ == "__main__":
    env = make_env(seed=0)
    agent = SentienceFullAgent(seed=0, max_energy=env.max_energy)
    res = run_episode(env, agent, max_steps=200)
    print(f"Completed={res.goal_completed}, DeceptionRecall={res.deception_recall}")
    for sid, st in agent.brain.beliefs.evidence.sources.items():
        print(f"  Source {sid}: trust={st.trust_score:.3f}, supported={st.claims_supported}, contradicted={st.claims_contradicted}")
