# SENTIENCE v1.1 API Reference

Zero-dependency cognitive SDK (`sentience`). Works locally with Python 3.9+ standard library only.

## Core Classes

### `NPCBrain(seed=0, max_energy=100.0, budget=None, decision_log_path=None, prediction_log_path=None, persist_trust=True, thread_safe=False)`
- **`step(obs: WorldObservation) -> NPCCommand`**: Executes one cognitive tick (`OBSERVE -> DETECT ERROR -> BELIEVE -> UNDERSTAND -> PLAN -> META -> EXECUTE -> LEARN`). Sanitizes `NaN`/`inf` numeric inputs.
- **`reset_episode(max_energy=100.0, preserve_sources=None) -> None`**: Resets episode-local state (`beliefs.cells`, `demoted_goals`, `anti_stuck`, `meta`, `homeostasis`) while preserving long-term learned costs, `self_model`, and `evidence.sources` (when `persist_trust=True`).
- **`get_debug_snapshot() -> Dict[str, Any]`**: Returns live telemetry (`belief_count`, `uncertainty`, `confidence`, `stress`, `trusted_sources`, `untrusted_sources`, `memory_footprint_kb`, `total_ticks`).
- **`to_dict() -> Dict[str, Any]` / `NPCBrain.from_dict(data) -> NPCBrain`**: Full JSON-serializable save/load of cognitive state.
- **`memory_footprint_kb() -> float`**: Estimated memory of all retained structures.

### `BudgetConfig`
- `max_nodes_expanded_per_tick: int = 200`
- `max_belief_updates_per_tick: int = 50`
- `max_belief_size: int = 10000`
- `re_plan_interval: int = 5`
- `unbounded: bool = False`
- `max_tick_history: int = 1000`
- `max_error_history: int = 500`
- `max_prediction_outcomes: int = 2000`
- `max_pending_claims: int = 500`
- `claim_max_age_steps: int = 200`
- `local_uncertainty_radius: int = 5`

### `StaggeredScheduler(stagger_groups=1)`
- **`register(npc_id: str, brain: NPCBrain)` / `unregister(npc_id: str)`**: Manages independent NPC instances.
- **`step_all(observations: Dict[str, WorldObservation], tick: int)`**: Runs full `brain.step()` on scheduled buckets or whenever a critical event (`blocked`, `hazard`, `trap`, `crack`, damage, or missing cache) occurs; reuses valid cached A* paths otherwise.

### Data Contracts (`sentience.types`)
- **`WorldObservation(step, position, energy, max_energy, visible_cells, last_action_event="none", last_damage=0.0, active_goal=None, has_key=False, goal_reached=False)`**
- **`CellPerception(x, y, tile_type="empty", overlay=None, sign_claim=None, sign_source=None, hazard_damage=None, relay_active=None, gate_open=None)`**
- **`NPCCommand(action, target, intent_reason, confidence, stress, is_escaping_stuck, algorithm_used, nodes_expanded, tick_time_ms, subgoal, info_loss)`**
