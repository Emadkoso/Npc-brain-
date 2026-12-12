# Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. Licensed under the Apache License, Version 2.0.
extends RichTextLabel

func _process(_delta: float) -> void:
	var world := get_parent().get_parent()
	if world == null or not world.has_method("step_simulation"):
		return
	var lines: PackedStringArray = []
	lines.append("[b]SENTIENCE v1.1 Godot 4 Demo[/b] | Step: %d | GateOpen: %s" % [world.current_step, str(world.gate_open)])
	for npc in world.npcs:
		var brain: SentienceNPCBrain = npc["brain"]
		var cmd = npc["last_cmd"]
		var act := str(cmd.action) if cmd != null else "N/A"
		var sg := str(cmd.subgoal) if cmd != null else "N/A"
		lines.append(
			"\n[b]%s[/b] Pos=%s Energy=%.0f Beliefs=%d Unc=%.2f Conf=%.2f\n  Goal=%s | Action=%s | Reached=%s" % [
				npc["id"], str(npc["pos"]), npc["energy"], brain.beliefs.cells.size(),
				brain.homeostasis.uncertainty, brain.homeostasis.confidence, sg, act, str(npc["goal_reached"])
			]
		)
	text = "\n".join(lines)
