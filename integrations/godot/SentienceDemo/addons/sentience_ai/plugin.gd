# Copyright (c) 2026 ENTITY 8 / SENTIENCE Research. All Rights Reserved.
@tool
extends EditorPlugin

func _enter_tree() -> void:
	add_custom_type(
		"SentienceAgent2D",
		"Node2D",
		preload("res://addons/sentience_ai/nodes/sentience_agent_2d.gd"),
		null
	)

func _exit_tree() -> void:
	remove_custom_type("SentienceAgent2D")
