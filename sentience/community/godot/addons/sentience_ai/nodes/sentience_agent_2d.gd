# Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.
@tool
class_name SentienceAgent2D
extends Node2D

@export var tilemap_layer: TileMapLayer
@export var seed_value: int = 0
@export var max_energy: float = 100.0
@export var vision_radius: int = 3
@export var tick_interval: float = 0.15
@export var wall_source_id: int = 1
@export var hazard_source_id: int = 2
@export var goal_source_id: int = 3
@export var draw_debug_overlay: bool = true

var brain: SentienceNPCBrain
var _timer: float = 0.0
var _step: int = 0
var _energy: float = 100.0
var _last_event: String = "none"
var _last_damage: float = 0.0
var _goal_reached: bool = false

func _ready() -> void:
	if Engine.is_editor_hint():
		return
	_energy = max_energy
	brain = SentienceNPCBrain.new(seed_value, max_energy)

func _process(delta: float) -> void:
	if Engine.is_editor_hint() or _goal_reached or _energy <= 0.0 or brain == null:
		return
	_timer += delta
	if _timer < tick_interval:
		return
	_timer = 0.0
	step_tick()

func step_tick() -> void:
	var grid_pos: Vector2i = tilemap_layer.local_to_map(tilemap_layer.to_local(global_position)) if tilemap_layer != null else Vector2i(roundi(global_position.x / 32.0), roundi(global_position.y / 32.0))
	var obs := SentienceTypes.WorldObservation.new()
	obs.step = _step
	obs.position = grid_pos
	obs.energy = _energy
	obs.max_energy = max_energy
	obs.last_action_event = _last_event
	obs.last_damage = _last_damage
	obs.goal_reached = _goal_reached
	obs.visible_cells = _gather_visible(grid_pos)

	var cmd := brain.step(obs)
	_execute(cmd, grid_pos)
	_step += 1
	if draw_debug_overlay:
		queue_redraw()

func _gather_visible(center: Vector2i) -> Array[SentienceTypes.CellPerception]:
	var cells: Array[SentienceTypes.CellPerception] = []
	if tilemap_layer == null:
		return cells
	for dx in range(-vision_radius, vision_radius + 1):
		for dy in range(-vision_radius, vision_radius + 1):
			var c := Vector2i(center.x + dx, center.y + dy)
			var sid := tilemap_layer.get_cell_source_id(c)
			var cp := SentienceTypes.CellPerception.new()
			cp.x = c.x
			cp.y = c.y
			if sid == wall_source_id:
				cp.tile_type = SentienceTypes.TileType.WALL
			elif sid == hazard_source_id:
				cp.tile_type = SentienceTypes.TileType.HAZARD
			elif sid == goal_source_id:
				cp.tile_type = SentienceTypes.TileType.GOAL
			else:
				cp.tile_type = SentienceTypes.TileType.EMPTY
			cells.append(cp)
	return cells

func _execute(cmd: SentienceTypes.NPCCommand, current: Vector2i) -> void:
	_last_damage = 0.0
	_last_event = "moved"
	var target := current + SentienceTypes.get_delta(cmd.action)
	if cmd.action == SentienceTypes.ActionType.WAIT or cmd.action == SentienceTypes.ActionType.INTERACT:
		_energy = maxf(0.0, _energy - 0.25)
		return
	_energy = maxf(0.0, _energy - 1.0)
	if tilemap_layer != null:
		var sid := tilemap_layer.get_cell_source_id(target)
		if sid == wall_source_id:
			_last_event = "blocked"
			return
		if sid == hazard_source_id:
			_last_damage = 5.0
			_energy = maxf(0.0, _energy - _last_damage)
			_last_event = "hazard"
		elif sid == goal_source_id:
			_goal_reached = true
			_last_event = "goal_reached"
		global_position = tilemap_layer.to_global(tilemap_layer.map_to_local(target))

func _draw() -> void:
	if not draw_debug_overlay or brain == null or tilemap_layer == null:
		return
	var tile_size := Vector2(tilemap_layer.tile_set.tile_size) if tilemap_layer.tile_set != null else Vector2(32, 32)
	for coord in brain.beliefs.cells.keys():
		var bc: SentienceTypes.BeliefCell = brain.beliefs.cells[coord]
		var col := Color(0.2, 0.8, 0.3, 0.25 * bc.confidence)
		if bc.tile_type == SentienceTypes.TileType.WALL:
			col = Color(0.3, 0.3, 0.3, 0.45)
		elif bc.tile_type == SentienceTypes.TileType.HAZARD:
			col = Color(1.0, 0.2, 0.2, 0.45)
		elif bc.tile_type == SentienceTypes.TileType.GOAL:
			col = Color(1.0, 0.85, 0.1, 0.55)
		var local_pos := to_local(tilemap_layer.to_global(tilemap_layer.map_to_local(coord)))
		draw_rect(Rect2(local_pos - tile_size * 0.45, tile_size * 0.9), col, true)

	if brain.navigator.cached_path.size() >= 2:
		var pts := PackedVector2Array()
		for p in brain.navigator.cached_path:
			pts.append(to_local(tilemap_layer.to_global(tilemap_layer.map_to_local(p))))
		draw_polyline(pts, Color.CYAN, 2.0)

	# Stress bar above agent
	draw_rect(Rect2(Vector2(-16, -24), Vector2(32 * brain.homeostasis.stress, 4)), Color.ORANGE_RED, true)
