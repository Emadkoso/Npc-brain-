# Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.
class_name SentienceSubsystems
extends RefCounted

class HomeostasisController extends RefCounted:
	var energy: float = 100.0
	var max_energy: float = 100.0
	var stress: float = 0.0
	var confidence: float = 0.7
	var uncertainty: float = 0.5
	var memory_pressure: float = 0.0
	var goal_progress: float = 0.0

	func _init(p_max_energy: float = 100.0) -> void:
		max_energy = p_max_energy
		energy = p_max_energy

	func energy_ratio() -> float:
		return 0.0 if max_energy <= 0.0 else clampf(energy / max_energy, 0.0, 1.0)

	func update(p_energy: float, last_event: String, last_damage: float, belief_ratio: float, unknown_ratio: float, p_goal_progress: float, pred_error: float = 0.0) -> void:
		energy = maxf(0.0, p_energy)
		memory_pressure = clampf(belief_ratio, 0.0, 1.0)
		uncertainty = clampf(0.85 * unknown_ratio + 0.30 * pred_error, 0.0, 1.0)
		goal_progress = clampf(p_goal_progress, 0.0, 1.0)

		var stress_delta: float = -0.06
		if last_damage > 0.0:
			stress_delta += minf(0.35, 0.12 + last_damage / maxf(1.0, max_energy))
		if last_event == "blocked":
			stress_delta += 0.15
		if energy_ratio() < 0.3:
			stress_delta += 0.12
		if pred_error > 0.3:
			stress_delta += 0.10 * pred_error
		stress = clampf(stress + stress_delta, 0.0, 1.0)

		var conf_delta: float = 0.03
		if last_event in ["blocked", "hazard", "crack", "trap"]:
			conf_delta = -0.12
		elif pred_error > 0.3:
			conf_delta = -0.08
		elif last_event in ["picked_key", "unlocked_door", "collected_cache", "goal_reached"]:
			conf_delta = 0.12
		confidence = clampf(confidence + conf_delta, 0.05, 0.98)

	func hazard_multiplier(documented_damage: float = 0.0) -> float:
		if documented_damage >= energy and documented_damage > 0.0:
			return 25.0
		var mult: float = 1.0
		if energy_ratio() < 0.3:
			mult *= 2.0
		if stress > 0.8:
			mult *= 1.5
		return mult

	func should_prefer_explore() -> bool:
		return uncertainty > 0.7

	func needs_consolidation() -> bool:
		return memory_pressure > 0.8

	func recommended_blacklist_ttl(base_ttl: int = 5) -> int:
		return base_ttl * 2 if stress > 0.8 else base_ttl

class AntiStuckMonitor extends RefCounted:
	var stall_threshold: int = 3
	var oscillation_window: int = 6
	var history: Array[Vector2i] = []
	var blocked_streak: int = 0
	var path_fail_streak: int = 0
	var blacklist: Dictionary = {} # Vector2i -> int expiry_step
	var stuck_events: int = 0
	var escape_successes: int = 0
	var _escape_start: Vector2i = Vector2i.ZERO
	var _escape_step: int = -1

	func record_step(step: int, pos: Vector2i, blocked: bool, path_failed: bool) -> void:
		history.append(pos)
		if history.size() > maxi(stall_threshold, oscillation_window):
			history.pop_front()
		blocked_streak = blocked_streak + 1 if blocked else 0
		path_fail_streak = path_fail_streak + 1 if path_failed else 0

		for c in blacklist.keys():
			if step >= blacklist[c]:
				blacklist.erase(c)

		if _escape_step >= 0:
			var dist := absi(pos.x - _escape_start.x) + absi(pos.y - _escape_start.y)
			if dist >= 2:
				escape_successes += 1
				_escape_step = -1
			elif step - _escape_step > 6:
				_escape_step = -1

	func is_stuck() -> bool:
		if blocked_streak >= 2 or path_fail_streak >= 2:
			return true
		if history.size() >= stall_threshold:
			var first := history[history.size() - stall_threshold]
			var same := true
			for i in range(history.size() - stall_threshold + 1, history.size()):
				if history[i] != first:
					same = false
					break
			if same:
				return true
		if history.size() >= oscillation_window:
			var unique: Dictionary = {}
			for i in range(history.size() - oscillation_window, history.size()):
				unique[history[i]] = true
			if unique.size() <= 2:
				return true
		return false

	func trigger_escape(current_pos: Vector2i, failed_target: Vector2i, has_target: bool, step: int, ttl: int = 5) -> void:
		stuck_events += 1
		_escape_start = current_pos
		_escape_step = step
		if has_target and failed_target != current_pos:
			blacklist[failed_target] = step + ttl

	func is_blacklisted(coord: Vector2i, step: int) -> bool:
		if not blacklist.has(coord):
			return false
		if step >= blacklist[coord]:
			blacklist.erase(coord)
			return false
		return true

class PredictionEngine extends RefCounted:
	var has_pending: bool = false
	var pending_expected_pos: Vector2i = Vector2i.ZERO
	var pending_expected_dmg: float = 0.0
	var pending_used_source: String = ""
	var pending_action: SentienceTypes.ActionType = SentienceTypes.ActionType.WAIT
	var learned_hazard_cost: float = 5.0
	var learned_crack_cost: float = 3.0
	var adjusted_causes: Dictionary = {}

	func reset_episode() -> void:
		has_pending = false
		adjusted_causes.clear()

	func record_prediction(action: SentienceTypes.ActionType, expected_pos: Vector2i, expected_dmg: float, used_source: String) -> void:
		has_pending = true
		pending_action = action
		pending_expected_pos = expected_pos
		pending_expected_dmg = expected_dmg
		pending_used_source = used_source

	func evaluate_observation(actual_pos: Vector2i, last_event: String, actual_dmg: float) -> Dictionary:
		if not has_pending:
			return {"has_error": false, "error": 0.0, "cause": "none"}
		has_pending = false
		var pos_mismatch := actual_pos != pending_expected_pos
		var dmg_diff := maxf(0.0, actual_dmg - pending_expected_dmg)
		var cause := "none"
		var err := 0.0
		if pos_mismatch and last_event == "blocked":
			cause = "source_error" if not pending_used_source.is_empty() else "belief_error"
			err = 1.0
		elif dmg_diff > 0.5:
			cause = "cost_error"
			err = minf(1.0, dmg_diff / 10.0)
		elif pos_mismatch and pending_action != SentienceTypes.ActionType.WAIT and pending_action != SentienceTypes.ActionType.INTERACT:
			cause = "belief_error"
			err = 0.8

		if cause == "cost_error" and not adjusted_causes.has(cause):
			if last_event == "crack":
				learned_crack_cost = maxf(learned_crack_cost, actual_dmg + 1.0)
			else:
				learned_hazard_cost = maxf(learned_hazard_cost, actual_dmg + 1.0)
			adjusted_causes[cause] = true

		return {"has_error": true, "error": err, "cause": cause, "expected_pos": pending_expected_pos, "source_id": pending_used_source}

class MetaMonitor extends RefCounted:
	var consecutive_astar_failures: int = 0
	var total_interventions: int = 0

	func reset_episode() -> void:
		consecutive_astar_failures = 0

	func evaluate(is_stuck: bool, astar_failed: bool, energy: float, max_energy: float, energy_drop: float, est_steps: int) -> Dictionary:
		consecutive_astar_failures = consecutive_astar_failures + 1 if astar_failed else 0
		var energy_crit := (energy_drop > 0.0 and est_steps > 0 and (energy / energy_drop) < est_steps) or (max_energy > 0.0 and (energy / max_energy) < 0.25)
		var escape := is_stuck or consecutive_astar_failures >= 2
		var demote := consecutive_astar_failures >= 2
		if escape or demote or energy_crit:
			total_interventions += 1
		return {"activate_escape": escape, "demote_goal": demote, "energy_critical": energy_crit}
