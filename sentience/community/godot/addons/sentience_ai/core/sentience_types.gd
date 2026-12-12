# Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.
class_name SentienceTypes
extends RefCounted

enum TileType {
	EMPTY,
	WALL,
	HAZARD,
	GOAL,
	KEY,
	DOOR,
	CACHE,
	SIGN,
	PIT,
	RELAY,
	GATE,
	UNKNOWN
}

enum OverlayType {
	NONE,
	CRACK,
	FIRE,
	TRAP
}

enum SourceType {
	DIRECT,
	SIGN,
	RUMOR,
	INFERRED
}

enum ActionType {
	MOVE_N,
	MOVE_S,
	MOVE_E,
	MOVE_W,
	WAIT,
	INTERACT
}

static func get_delta(action: ActionType) -> Vector2i:
	match action:
		ActionType.MOVE_N: return Vector2i(0, -1)
		ActionType.MOVE_S: return Vector2i(0, 1)
		ActionType.MOVE_E: return Vector2i(1, 0)
		ActionType.MOVE_W: return Vector2i(-1, 0)
		_: return Vector2i.ZERO

static func delta_to_action(delta: Vector2i) -> ActionType:
	if delta == Vector2i(0, -1): return ActionType.MOVE_N
	if delta == Vector2i(0, 1): return ActionType.MOVE_S
	if delta == Vector2i(1, 0): return ActionType.MOVE_E
	if delta == Vector2i(-1, 0): return ActionType.MOVE_W
	return ActionType.WAIT

class SignClaim extends RefCounted:
	var kind: String
	var x: int
	var y: int

	func _init(p_kind: String = "", p_x: int = 0, p_y: int = 0) -> void:
		kind = p_kind
		x = p_x
		y = p_y

class CellPerception extends RefCounted:
	var x: int
	var y: int
	var tile_type: TileType = TileType.EMPTY
	var overlay: OverlayType = OverlayType.NONE
	var sign_claim: SignClaim = null
	var sign_source: String = ""
	var hazard_damage: float = 0.0
	var has_hazard_damage: bool = false
	var relay_active: int = -1 # -1 = null, 0 = false, 1 = true
	var gate_open: int = -1

class WorldObservation extends RefCounted:
	var step: int = 0
	var position: Vector2i = Vector2i.ZERO
	var energy: float = 100.0
	var max_energy: float = 100.0
	var visible_cells: Array[CellPerception] = []
	var last_action_event: String = "none"
	var last_damage: float = 0.0
	var has_active_goal: bool = false
	var active_goal: Vector2i = Vector2i.ZERO
	var has_key: bool = false
	var goal_reached: bool = false
	var scenario_name: String = "default"

class BeliefCell extends RefCounted:
	var coord: Vector2i
	var tile_type: TileType
	var overlay: OverlayType = OverlayType.NONE
	var sign_claim: SignClaim = null
	var sign_source: String = ""
	var first_seen_step: int = 0
	var last_seen_step: int = 0
	var confidence: float = 1.0
	var source_type: SourceType = SourceType.DIRECT
	var observed_damage: float = 0.0
	var gate_open: int = -1
	var relay_active: int = -1

class SourceTrust extends RefCounted:
	var source_id: String
	var trust_score: float = 0.35
	var claims_made: int = 0
	var claims_supported: int = 0
	var claims_contradicted: int = 0

	func _init(p_id: String, p_trust: float = 0.35) -> void:
		source_id = p_id
		trust_score = p_trust

class BudgetConfig extends RefCounted:
	var max_nodes_expanded_per_tick: int = 200
	var max_belief_updates_per_tick: int = 50
	var max_belief_size: int = 10000
	var re_plan_interval: int = 5
	var unbounded: bool = false

class NPCCommand extends RefCounted:
	var action: ActionType = ActionType.WAIT
	var has_target: bool = false
	var target: Vector2i = Vector2i.ZERO
	var intent_reason: String = ""
	var confidence: float = 0.7
	var stress: float = 0.0
	var is_escaping_stuck: bool = false
	var algorithm_used: String = "A*"
	var nodes_expanded: int = 0
	var tick_time_ms: float = 0.0
	var subgoal: String = "unknown"
	var info_loss: bool = false
