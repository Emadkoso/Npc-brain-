# Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.
class_name SentienceNPCBrain
extends RefCounted

var rng := RandomNumberGenerator.new()
var budget: SentienceTypes.BudgetConfig
var beliefs: SentienceBeliefStore
var homeostasis: SentienceSubsystems.HomeostasisController
var navigator: SentienceNavigator
var anti_stuck: SentienceSubsystems.AntiStuckMonitor
var prediction: SentienceSubsystems.PredictionEngine
var meta: SentienceSubsystems.MetaMonitor

var demoted_goals: Dictionary = {}
var last_energy: float = 100.0
var last_target: Vector2i = Vector2i.ZERO
var has_last_target: bool = false

func _init(seed_val: int = 0, max_energy: float = 100.0, p_budget: SentienceTypes.BudgetConfig = null) -> void:
	rng.seed = seed_val
	budget = p_budget if p_budget != null else SentienceTypes.BudgetConfig.new()
	beliefs = SentienceBeliefStore.new(budget)
	homeostasis = SentienceSubsystems.HomeostasisController.new(max_energy)
	navigator = SentienceNavigator.new(budget)
	anti_stuck = SentienceSubsystems.AntiStuckMonitor.new()
	prediction = SentienceSubsystems.PredictionEngine.new()
	meta = SentienceSubsystems.MetaMonitor.new()
	last_energy = max_energy

func step(obs: SentienceTypes.WorldObservation) -> SentienceTypes.NPCCommand:
	var t0 := Time.get_ticks_usec()
	var eval := prediction.evaluate_observation(obs.position, obs.last_action_event, obs.last_damage)
	var err_val: float = eval["error"]
	if eval["has_error"]:
		if eval["cause"] == "belief_error":
			beliefs.lower_confidence(eval["expected_pos"], 0.5)
		elif eval["cause"] == "source_error" and not str(eval["source_id"]).is_empty():
			beliefs.contradict_source(eval["source_id"])

	beliefs.update_from_observation(obs.step, obs.visible_cells)

	var energy_drop := maxf(0.0, last_energy - obs.energy)
	last_energy = obs.energy
	var unknown_ratio := compute_local_unknown_ratio(obs)
	var gp := 1.0 if obs.goal_reached else (0.5 if obs.has_key else 0.1)
	homeostasis.update(obs.energy, obs.last_action_event, obs.last_damage, beliefs.memory_pressure(), unknown_ratio, gp, err_val)

	if homeostasis.needs_consolidation():
		beliefs.consolidate(obs.active_goal if obs.has_active_goal else Vector2i(-99999, -99999), 0.7)

	anti_stuck.record_step(obs.step, obs.position, obs.last_action_event == "blocked", false)

	var sg := _select_subgoal(obs)
	var subgoal_name: String = sg["name"]
	var has_target: bool = sg["has_target"]
	var target_coord: Vector2i = sg["target"]

	var hazard_mult := homeostasis.hazard_multiplier(prediction.learned_hazard_cost if homeostasis.energy <= prediction.learned_hazard_cost else 0.0)
	var plan_res: Dictionary = {}
	if has_target:
		if target_coord == obs.position:
			return _build_cmd(SentienceTypes.ActionType.INTERACT, true, target_coord, "interact_" + subgoal_name, false, "INTERACT", 0, subgoal_name, t0, obs)
		plan_res = navigator.plan(obs.position, target_coord, beliefs, obs.step, obs.has_key, prediction.learned_hazard_cost, prediction.learned_crack_cost, hazard_mult, anti_stuck)

	var path: Array = plan_res.get("path", [])
	var astar_failed := has_target and path.size() < 2
	var est_steps := absi(obs.position.x - target_coord.x) + absi(obs.position.y - target_coord.y) if has_target else 10
	var meta_int := meta.evaluate(anti_stuck.is_stuck(), astar_failed, obs.energy, homeostasis.max_energy, maxf(1.0, energy_drop), est_steps)

	if meta_int["demote_goal"] and has_target:
		demoted_goals[target_coord] = true
		navigator.cached_path.clear()

	if meta_int["activate_escape"]:
		anti_stuck.trigger_escape(obs.position, last_target, has_last_target, obs.step, homeostasis.recommended_blacklist_ttl(5))
		var esc := navigator.find_frontier_bfs(obs.position, beliefs, obs.has_key, anti_stuck, obs.step)
		var ep: Array = esc["path"]
		if ep.size() >= 2:
			var np: Vector2i = ep[1]
			return _build_cmd(SentienceTypes.delta_to_action(np - obs.position), true, np, "escape_stuck_bfs", true, "ESCAPE", esc["nodes"], "frontier", t0, obs)

	if path.size() >= 2:
		var np: Vector2i = path[1]
		beliefs.boundary_changed = false
		return _build_cmd(SentienceTypes.delta_to_action(np - obs.position), true, np, "navigate_to_" + subgoal_name, false, "A*", plan_res["nodes"], subgoal_name, t0, obs)

	var bfs := navigator.find_frontier_bfs(obs.position, beliefs, obs.has_key, anti_stuck, obs.step)
	var bp: Array = bfs["path"]
	if bp.size() >= 2:
		var np: Vector2i = bp[1]
		beliefs.boundary_changed = false
		return _build_cmd(SentienceTypes.delta_to_action(np - obs.position), true, np, "explore_frontier", false, "BFS", bfs["nodes"], "frontier", t0, obs)

	return _build_cmd(SentienceTypes.ActionType.WAIT, true, obs.position, "wait_no_valid_move", false, "WAIT", 0, "wait", t0, obs)

func _select_subgoal(obs: SentienceTypes.WorldObservation) -> Dictionary:
	var caches: Array[Vector2i] = []
	var keys: Array[Vector2i] = []
	var goals: Array[Vector2i] = []
	for coord in beliefs.cells.keys():
		if demoted_goals.has(coord):
			continue
		var c: SentienceTypes.BeliefCell = beliefs.cells[coord]
		if c.tile_type == SentienceTypes.TileType.KEY and not obs.has_key:
			keys.append(coord)
		elif c.tile_type == SentienceTypes.TileType.CACHE:
			caches.append(coord)
		elif c.tile_type == SentienceTypes.TileType.GOAL:
			goals.append(coord)

	if obs.has_active_goal and not demoted_goals.has(obs.active_goal) and not goals.has(obs.active_goal):
		goals.append(obs.active_goal)

	if homeostasis.energy_ratio() < 0.45 and not caches.is_empty():
		return {"name": "cache", "has_target": true, "target": _nearest(obs.position, caches)}
	if not obs.has_key and not keys.is_empty():
		return {"name": "key", "has_target": true, "target": _nearest(obs.position, keys)}
	if homeostasis.should_prefer_explore() and goals.is_empty():
		return {"name": "frontier", "has_target": false, "target": Vector2i.ZERO}
	if not caches.is_empty() and homeostasis.energy_ratio() < 0.7:
		return {"name": "cache", "has_target": true, "target": _nearest(obs.position, caches)}
	if not goals.is_empty():
		return {"name": "goal", "has_target": true, "target": _nearest(obs.position, goals)}
	return {"name": "frontier", "has_target": false, "target": Vector2i.ZERO}

func _nearest(pos: Vector2i, list: Array[Vector2i]) -> Vector2i:
	var best := list[0]
	var bd := absi(best.x - pos.x) + absi(best.y - pos.y)
	for i in range(1, list.size()):
		var d := absi(list[i].x - pos.x) + absi(list[i].y - pos.y)
		if d < bd:
			bd = d
			best = list[i]
	return best

func _build_cmd(act: SentienceTypes.ActionType, has_t: bool, target: Vector2i, reason: String, escaping: bool, algo: String, nodes: int, subgoal: String, t0_usec: int, obs: SentienceTypes.WorldObservation) -> SentienceTypes.NPCCommand:
	var exp_pos := obs.position + SentienceTypes.get_delta(act)
	var exp_dmg := 0.0
	var used_src := ""
	if beliefs.cells.has(exp_pos):
		var bc: SentienceTypes.BeliefCell = beliefs.cells[exp_pos]
		exp_dmg = bc.observed_damage
		used_src = bc.sign_source
	prediction.record_prediction(act, exp_pos, exp_dmg, used_src)
	last_target = exp_pos
	has_last_target = true

	var cmd := SentienceTypes.NPCCommand.new()
	cmd.action = act
	cmd.has_target = has_t
	cmd.target = target
	cmd.intent_reason = reason
	cmd.confidence = homeostasis.confidence
	cmd.stress = homeostasis.stress
	cmd.is_escaping_stuck = escaping
	cmd.algorithm_used = algo
	cmd.nodes_expanded = nodes
	cmd.tick_time_ms = float(Time.get_ticks_usec() - t0_usec) / 1000.0
	cmd.subgoal = subgoal
	return cmd

func compute_local_unknown_ratio(obs: SentienceTypes.WorldObservation) -> float:
	var r := 5
	var local_total := float((2 * r + 1) * (2 * r + 1))
	if beliefs.cells.is_empty():
		return 1.0
	var local_known := 0
	for coord in beliefs.cells.keys():
		if absi(coord.x - obs.position.x) <= r and absi(coord.y - obs.position.y) <= r:
			local_known += 1
	if obs.visible_cells.is_empty() and local_known == 0:
		return 1.0
	return clampf(1.0 - (float(local_known) / local_total), 0.0, 1.0)
