extends Node
class_name SentienceBridge

@export var python_path: String = "python3"
@export var runner_script: String = "integrations/python_headless/runner.py"

var _pid: int = -1
var _stdio: FileAccess = null

func _ready() -> void:
	var res = OS.execute_with_pipe(python_path, [runner_script])
	if res.has("stdio"):
		_stdio = res["stdio"]
		_pid = res["pid"]

func step_brain(observation_dict: Dictionary) -> Dictionary:
	if _stdio == null:
		return {}
	_stdio.store_line(JSON.stringify(observation_dict))
	var reply := _stdio.get_line()
	var parsed = JSON.parse_string(reply)
	return parsed if typeof(parsed) == TYPE_DICTIONARY else {}

func _exit_tree() -> void:
	if _pid > 0:
		OS.kill(_pid)
