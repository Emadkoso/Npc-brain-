# Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.
class_name SentienceBeliefStore
extends RefCounted

const DEFAULT_TRUST: float = 0.35

var budget: SentienceTypes.BudgetConfig
var cells: Dictionary = {} # Vector2i -> SentienceTypes.BeliefCell
var sources: Dictionary = {} # String -> SentienceTypes.SourceTrust
var pending_claims: Dictionary = {} # Vector2i -> Array[Dictionary]
var boundary_changed: bool = false
var contradictions_detected: int = 0
var deceptions_detected: int = 0
var deceptions_encountered: int = 0

func _init(p_budget: SentienceTypes.BudgetConfig = null) -> void:
	budget = p_budget if p_budget != null else SentienceTypes.BudgetConfig.new()

func get_source_trust(source_id: String) -> SentienceTypes.SourceTrust:
	if not sources.has(source_id):
		sources[source_id] = SentienceTypes.SourceTrust.new(source_id, DEFAULT_TRUST)
	return sources[source_id]

func register_claim(claim: SentienceTypes.SignClaim, source_id: String, step: int) -> void:
	var src := get_source_trust(source_id)
	src.claims_made += 1
	var coord := Vector2i(claim.x, claim.y)
	if not pending_claims.has(coord):
		pending_claims[coord] = []
	pending_claims[coord].append({"kind": claim.kind, "source_id": source_id, "step": step})

func contradict_source(source_id: String) -> void:
	var src := get_source_trust(source_id)
	src.claims_contradicted += 1
	src.trust_score = maxf(0.02, src.trust_score * 0.4 - 0.05)
	deceptions_detected += 1

func support_source(source_id: String) -> void:
	var src := get_source_trust(source_id)
	src.claims_supported += 1
	src.trust_score = minf(0.98, src.trust_score + 0.15 * (1.0 - src.trust_score))

func _claim_matches(claimed_kind: String, cell: SentienceTypes.CellPerception) -> bool:
	var k := claimed_kind.to_lower()
	if k == "safe":
		return (cell.tile_type in [
			SentienceTypes.TileType.EMPTY,
			SentienceTypes.TileType.GOAL,
			SentienceTypes.TileType.KEY,
			SentienceTypes.TileType.CACHE
		]) and cell.overlay == SentienceTypes.OverlayType.NONE
	var t_name := str(SentienceTypes.TileType.keys()[cell.tile_type]).to_lower()
	return k == t_name

func verify_against_observation(cell: SentienceTypes.CellPerception) -> void:
	var coord := Vector2i(cell.x, cell.y)
	if not pending_claims.has(coord):
		return
	var claims: Array = pending_claims[coord]
	pending_claims.erase(coord)
	for pc in claims:
		if _claim_matches(pc["kind"], cell):
			support_source(pc["source_id"])
		else:
			deceptions_encountered += 1
			contradict_source(pc["source_id"])

func is_passable(coord: Vector2i, has_key: bool = false) -> bool:
	if not cells.has(coord):
		return true
	var c: SentienceTypes.BeliefCell = cells[coord]
	if c.tile_type == SentienceTypes.TileType.WALL or c.tile_type == SentienceTypes.TileType.PIT:
		return false
	if c.tile_type == SentienceTypes.TileType.DOOR:
		return has_key
	if c.tile_type == SentienceTypes.TileType.GATE:
		return c.gate_open == 1
	return true

func lower_confidence(coord: Vector2i, factor: float = 0.5) -> void:
	if cells.has(coord):
		var c: SentienceTypes.BeliefCell = cells[coord]
		c.confidence = maxf(0.05, c.confidence * factor)

func update_from_observation(step: int, visible_cells: Array[SentienceTypes.CellPerception]) -> int:
	var max_u: int = visible_cells.size() if budget.unbounded else budget.max_belief_updates_per_tick
	var applied: int = 0
	var contradictions: int = 0

	for cp in visible_cells:
		if applied >= max_u:
			break
		var coord := Vector2i(cp.x, cp.y)
		verify_against_observation(cp)
		if cp.sign_claim != null and not cp.sign_source.is_empty():
			register_claim(cp.sign_claim, cp.sign_source, step)

		if not cells.has(coord):
			var b := SentienceTypes.BeliefCell.new()
			b.coord = coord
			b.tile_type = cp.tile_type
			b.overlay = cp.overlay
			b.sign_claim = cp.sign_claim
			b.sign_source = cp.sign_source
			b.first_seen_step = step
			b.last_seen_step = step
			b.confidence = 1.0
			b.observed_damage = cp.hazard_damage if cp.has_hazard_damage else 0.0
			b.gate_open = cp.gate_open
			b.relay_active = cp.relay_active
			cells[coord] = b
			if cp.tile_type in [SentienceTypes.TileType.WALL, SentienceTypes.TileType.GATE, SentienceTypes.TileType.DOOR] or cp.overlay == SentienceTypes.OverlayType.TRAP:
				boundary_changed = true
		else:
			var prev: SentienceTypes.BeliefCell = cells[coord]
			var cell_contradiction := false
			if prev.tile_type != cp.tile_type or prev.gate_open != cp.gate_open or prev.overlay != cp.overlay:
				boundary_changed = true
				if prev.tile_type != SentienceTypes.TileType.WALL and (cp.tile_type == SentienceTypes.TileType.WALL or cp.tile_type == SentienceTypes.TileType.PIT):
					cell_contradiction = true
					contradictions += 1
					contradictions_detected += 1
			prev.tile_type = cp.tile_type
			prev.overlay = cp.overlay
			prev.last_seen_step = step
			if cell_contradiction:
				prev.confidence = 0.7
			else:
				prev.confidence = 1.0 if prev.confidence >= 0.99 else minf(1.0, prev.confidence + 0.15)
			if cp.has_hazard_damage:
				prev.observed_damage = maxf(prev.observed_damage, cp.hazard_damage)
			prev.gate_open = cp.gate_open
			prev.relay_active = cp.relay_active
		applied += 1

	if not budget.unbounded and cells.size() > budget.max_belief_size:
		consolidate(Vector2i(-99999, -99999), 0.9)

	return contradictions

func consolidate(goal: Vector2i, keep_ratio: float = 0.75) -> int:
	if cells.is_empty():
		return 0
	var target_len: int = maxi(1, int(cells.size() * keep_ratio))
	if cells.size() <= target_len:
		return 0

	var items: Array = cells.values()
	items.sort_custom(func(a: SentienceTypes.BeliefCell, b: SentienceTypes.BeliefCell) -> bool:
		var imp_a := 1 if (a.coord == goal or a.tile_type in [SentienceTypes.TileType.GOAL, SentienceTypes.TileType.KEY, SentienceTypes.TileType.DOOR, SentienceTypes.TileType.HAZARD]) else 0
		var imp_b := 1 if (b.coord == goal or b.tile_type in [SentienceTypes.TileType.GOAL, SentienceTypes.TileType.KEY, SentienceTypes.TileType.DOOR, SentienceTypes.TileType.HAZARD]) else 0
		if imp_a != imp_b:
			return imp_a > imp_b
		return a.last_seen_step > b.last_seen_step
	)

	var kept: Dictionary = {}
	for i in range(target_len):
		var bc: SentienceTypes.BeliefCell = items[i]
		kept[bc.coord] = bc
	var pruned: int = cells.size() - kept.size()
	cells = kept
	return pruned

func memory_pressure() -> float:
	if budget.max_belief_size <= 0:
		return 0.0
	return minf(1.0, float(cells.size()) / float(budget.max_belief_size))
