# Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.
class_name SentienceNavigator
extends RefCounted

const DIRS: Array[Vector2i] = [
	Vector2i(0, -1),
	Vector2i(0, 1),
	Vector2i(1, 0),
	Vector2i(-1, 0)
]

class MinHeap extends RefCounted:
	var _heap: Array[Dictionary] = []
	var _seq: int = 0

	func is_empty() -> bool:
		return _heap.is_empty()

	func push(item: Vector2i, prio: float, sec: float = 0.0) -> void:
		_heap.append({"p": prio, "s": sec, "seq": _seq, "v": item})
		_seq += 1
		var idx: int = _heap.size() - 1
		while idx > 0:
			var parent: int = (idx - 1) >> 1
			if _less(_heap[idx], _heap[parent]):
				var tmp := _heap[idx]
				_heap[idx] = _heap[parent]
				_heap[parent] = tmp
				idx = parent
			else:
				break

	func pop() -> Dictionary:
		var root := _heap[0]
		var last := _heap.pop_back()
		if not _heap.is_empty():
			_heap[0] = last
			_sift_down(0)
		return root

	func _sift_down(idx: int) -> void:
		var n := _heap.size()
		while true:
			var left := (idx << 1) + 1
			var right := left + 1
			var smallest := idx
			if left < n and _less(_heap[left], _heap[smallest]):
				smallest = left
			if right < n and _less(_heap[right], _heap[smallest]):
				smallest = right
			if smallest == idx:
				break
			var tmp := _heap[idx]
			_heap[idx] = _heap[smallest]
			_heap[smallest] = tmp
			idx = smallest

	func _less(a: Dictionary, b: Dictionary) -> bool:
		if a["p"] != b["p"]:
			return a["p"] < b["p"]
		if a["s"] != b["s"]:
			return a["s"] < b["s"]
		return a["seq"] < b["seq"]

var budget: SentienceTypes.BudgetConfig
var cached_path: Array[Vector2i] = []
var has_cached_goal: bool = false
var cached_goal: Vector2i = Vector2i.ZERO
var last_plan_step: int = -999
var total_nodes_expanded: int = 0

func _init(p_budget: SentienceTypes.BudgetConfig = null) -> void:
	budget = p_budget if p_budget != null else SentienceTypes.BudgetConfig.new()

func reset_episode() -> void:
	cached_path.clear()
	has_cached_goal = false
	last_plan_step = -999
	total_nodes_expanded = 0

func _manhattan(a: Vector2i, b: Vector2i) -> int:
	return absi(a.x - b.x) + absi(a.y - b.y)

func _cell_cost(coord: Vector2i, store: SentienceBeliefStore, hazard_cost: float, crack_cost: float, mult: float, anti_stuck: RefCounted, step: int) -> float:
	if anti_stuck != null and anti_stuck.is_blacklisted(coord, step):
		return 100.0
	if not store.cells.has(coord):
		return 1.25
	var c: SentienceTypes.BeliefCell = store.cells[coord]
	var cost: float = 1.0
	if c.tile_type == SentienceTypes.TileType.HAZARD or c.overlay == SentienceTypes.OverlayType.FIRE:
		var dmg: float = c.observed_damage if c.observed_damage > 0.0 else hazard_cost
		cost += dmg * mult
	elif c.overlay == SentienceTypes.OverlayType.CRACK:
		cost += crack_cost * minf(3.0, mult)
	elif c.overlay == SentienceTypes.OverlayType.TRAP:
		cost += 12.0 * mult
	return cost

func plan(
	start: Vector2i,
	goal: Vector2i,
	store: SentienceBeliefStore,
	step: int,
	has_key: bool = false,
	hazard_cost: float = 5.0,
	crack_cost: float = 3.0,
	hazard_mult: float = 1.0,
	anti_stuck: RefCounted = null,
	force_replan: bool = false
) -> Dictionary:
	if not force_replan and not store.boundary_changed and not cached_path.is_empty() and has_cached_goal and cached_goal == goal and (step - last_plan_step) < budget.re_plan_interval:
		var idx := cached_path.find(start)
		if idx >= 0 and cached_path.size() - idx >= 2:
			var sub: Array[Vector2i] = []
			for i in range(idx, cached_path.size()):
				sub.append(cached_path[i])
			if store.is_passable(sub[1], has_key) and (anti_stuck == null or not anti_stuck.is_blacklisted(sub[1], step)):
				return {"path": sub, "nodes": 0, "info_loss": false, "algorithm": "A*"}

	last_plan_step = step
	has_cached_goal = true
	cached_goal = goal
	var max_nodes: int = 10000000 if budget.unbounded else budget.max_nodes_expanded_per_tick

	var heap := MinHeap.new()
	heap.push(start, float(_manhattan(start, goal)), 0.0)
	var came_from: Dictionary = {}
	var g_score: Dictionary = {start: 0.0}
	var closed: Dictionary = {}
	var nodes: int = 0
	var best_partial: Vector2i = start
	var best_h: int = _manhattan(start, goal)
	var info_loss: bool = false

	while not heap.is_empty():
		if nodes >= max_nodes:
			info_loss = true
			break
		var node := heap.pop()
		var curr: Vector2i = node["v"]
		var curr_g: float = node["s"]
		if closed.has(curr):
			continue
		closed[curr] = true
		nodes += 1

		var ch := _manhattan(curr, goal)
		if ch < best_h and curr != start:
			best_h = ch
			best_partial = curr

		if curr == goal:
			var p := _reconstruct(came_from, curr)
			cached_path = p
			total_nodes_expanded += nodes
			return {"path": p, "nodes": nodes, "info_loss": false, "algorithm": "A*"}

		for d in DIRS:
			var nxt := curr + d
			if closed.has(nxt) or not store.is_passable(nxt, has_key):
				continue
			var tg: float = curr_g + _cell_cost(nxt, store, hazard_cost, crack_cost, hazard_mult, anti_stuck, step)
			if not g_score.has(nxt) or tg < g_score[nxt]:
				came_from[nxt] = curr
				g_score[nxt] = tg
				heap.push(nxt, tg + float(_manhattan(nxt, goal)), tg)

	total_nodes_expanded += nodes
	if info_loss and best_partial != start:
		var pp := _reconstruct(came_from, best_partial)
		cached_path = pp
		return {"path": pp, "nodes": nodes, "info_loss": true, "algorithm": "A*"}

	cached_path.clear()
	var empty_path: Array[Vector2i] = []
	return {"path": empty_path, "nodes": nodes, "info_loss": info_loss, "algorithm": "A*"}

func find_frontier_bfs(start: Vector2i, store: SentienceBeliefStore, has_key: bool = false, anti_stuck: RefCounted = null, step: int = 0, max_nodes: int = 120) -> Dictionary:
	var queue: Array[Vector2i] = [start]
	var came_from: Dictionary = {}
	var visited: Dictionary = {start: true}
	var nodes: int = 0
	var head: int = 0

	while head < queue.size() and nodes < max_nodes:
		var curr := queue[head]
		head += 1
		nodes += 1
		for d in DIRS:
			var nxt := curr + d
			if visited.has(nxt):
				continue
			if anti_stuck != null and anti_stuck.is_blacklisted(nxt, step):
				continue
			if not store.cells.has(nxt):
				came_from[nxt] = curr
				total_nodes_expanded += nodes
				return {"path": _reconstruct(came_from, nxt), "nodes": nodes, "algorithm": "BFS"}
			if store.is_passable(nxt, has_key):
				visited[nxt] = true
				came_from[nxt] = curr
				queue.append(nxt)

	total_nodes_expanded += nodes
	var empty_path: Array[Vector2i] = []
	return {"path": empty_path, "nodes": nodes, "algorithm": "BFS"}

func _reconstruct(came_from: Dictionary, curr: Vector2i) -> Array[Vector2i]:
	var path: Array[Vector2i] = [curr]
	while came_from.has(curr):
		curr = came_from[curr]
		path.append(curr)
	path.reverse()
	return path
