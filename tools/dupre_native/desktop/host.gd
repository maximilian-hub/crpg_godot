extends BoardSandbox
## Only the development harness instantiates this host. Inject the preview
## before _ready so the real game connects its usual two CPU nodes once.
const PreviewCpu := preload("res://tools/dupre_native/worker/cpu.gd")
var identification := {}


func prepare(build: String, rules: String) -> void:
	identification = {"study":"development","build":build,"rules":rules}
	for side in ["white","black"]:
		var cpu := get_node("ChessGame/"+side.capitalize()+"CpuPlayer") as ChessCpuPlayer
		var board := cpu.model
		cpu.set_script(PreviewCpu)
		cpu.model = board
		dupre_settings[side] = {"think_seconds":7.0,"unlimited_time":false,"unlimited_replies":true}


func _on_ai_thought_changed(thought) -> void:
	super._on_ai_thought_changed(thought)
	if thought==null or replay_mode or replay_analysis_running: return
	if not thought.search_profile.has("native_preview"): return
	# Ordinary frames omit search_profile on export. Keep only the decision
	# summary outside it so unflagged moves remain attributable as well.
	var info: Dictionary = thought.search_profile.native_preview.duplicate()
	info.merge(identification)
	if info.stop.is_empty(): info.stop = String(thought.search_profile.selected_status)
	pending_ai["native_preview"] = info


func _on_primary_action_committed(descriptor: Dictionary) -> void:
	if pending_ai.has("native_preview") and not replay_mode and not replay_analysis_running:
		# A manual Think can be abandoned. Attribute only an action that
		# the same controller has actually begun submitting.
		var cpu := (game.white_cpu_player if descriptor.color=="white" else game.black_cpu_player) as PreviewCpu
		if cpu.executing==null or cpu.executing.thought==null or cpu.executing.thought.color!=descriptor.color:
			pending_ai.clear()
	super._on_primary_action_committed(descriptor)
