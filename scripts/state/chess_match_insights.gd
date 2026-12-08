extends Node
class_name ChessMatchInsights

## Match-long counters and pure position analysis for the optional diagnostic HUD.
## "Check" means that an opposing legal action can damage the King now.
## "Checkmate" means every legal response still lets the opponent damage the
## King on its immediately following turn. The pure rules simulation includes
## active abilities, reactions, autonomous entities, and turn-entry effects.

signal changed(snapshot: Dictionary)

const Tactics := preload("res://scripts/state/chess_insights_tactics.gd")
const SLICE_USEC := 2000
const COLORS := ["white", "black"]
const CENTER_SQUARES := [
	Vector2i(4, 3), # d4
	Vector2i(4, 4), # e4
	Vector2i(3, 3), # d5
	Vector2i(3, 4), # e5
]
const MATERIAL_VALUES := {
	&"pawn": 1,
	&"bone_pawn": 1,
	&"slime_pawn": 1,
	&"knight": 3,
	&"bishop": 3,
	&"rook": 5,
	&"queen": 9,
}

var model: ChessBoardModel
var ability_uses := {"white": 0, "black": 0}
var checks_received := {"white": 0, "black": 0}
var mate_threats_received := {"white": 0, "black": 0}
var ready_turns_unused := {"white": 0, "black": 0}
var center_control_streak := 0
var center_controller := ""

var _pending_action: Dictionary = {}
var _turn_started_ready := {"white": false, "black": false}
var _position_metrics: Dictionary = {}
var _jobs: Array[Tactics] = []
var _current: Tactics
## Optional timing probe for the rendered sandbox handoff benchmark.
var phase_trace: Callable


func configure(value: ChessBoardModel) -> void:
	if model == value:
		return
	_disconnect_model()
	model = value
	if model == null:
		reset()
		return
	model.primary_action_committed.connect(_on_primary_action_committed)
	model.settled_action_completed.connect(_on_settled_action_completed)
	model.board_rebuilt.connect(_on_board_rebuilt)
	reset()


func reset() -> void:
	_jobs.clear()
	_current = null
	set_process(false)
	ability_uses = {"white": 0, "black": 0}
	checks_received = {"white": 0, "black": 0}
	mate_threats_received = {"white": 0, "black": 0}
	ready_turns_unused = {"white": 0, "black": 0}
	center_control_streak = 0
	center_controller = ""
	_pending_action.clear()
	_turn_started_ready = {"white": false, "black": false}
	if model != null:
		_turn_started_ready[model.current_turn] = _king_ability_ready(model.current_turn)
	_refresh_position(false)
	changed.emit(snapshot())


func snapshot() -> Dictionary:
	return {
		"material": _position_metrics.get("material", _empty_side_metric()),
		"center": _position_metrics.get("center", _empty_side_metric()),
		"center_controller": center_controller,
		"center_control_streak": center_control_streak,
		"ability_uses": ability_uses.duplicate(),
		"checks_received": checks_received.duplicate(),
		"mate_threats_received": mate_threats_received.duplicate(),
		"ready_turns_unused": ready_turns_unused.duplicate(),
		"in_check": _position_metrics.get("in_check", {"white": false, "black": false}),
		"in_checkmate": _position_metrics.get("in_checkmate", {"white": false, "black": false}),
		"tactics_pending": _current != null,
		"pending_turns": _jobs.size(),
	}


func _on_primary_action_committed(descriptor: Dictionary) -> void:
	_pending_action = descriptor.duplicate(true)


func _on_settled_action_completed() -> void:
	if not _pending_action.is_empty():
		var owner := String(_pending_action.get("color", ""))
		if owner in COLORS:
			var used_ability := int(_pending_action.get("kind", -1)) == ChessPrimaryAction.Kind.ACTIVE_ABILITY
			if used_ability:
				ability_uses[owner] = int(ability_uses[owner]) + 1
			elif bool(_turn_started_ready.get(owner, false)):
				ready_turns_unused[owner] = int(ready_turns_unused[owner]) + 1
	_pending_action.clear()
	_refresh_position(true)
	_turn_started_ready[model.current_turn] = _king_ability_ready(model.current_turn)
	changed.emit(snapshot())


func _on_board_rebuilt(_board: Array) -> void:
	reset()


func _refresh_position(advance_center_streak: bool) -> void:
	_current = null
	if model == null:
		_position_metrics = {}
		return
	if phase_trace.is_valid(): phase_trace.call(&"insights_snapshot")
	var imported := ClassicChessCore.import_position(model.capture_position())
	if not bool(imported.get("ok", false)):
		_position_metrics = {}
		return
	var state: ChessCoreState = imported.state
	var material := material_counts(state)
	var center := center_counts(state)
	var next_controller := leading_color(center)
	if advance_center_streak:
		if next_controller.is_empty():
			center_controller = ""
			center_control_streak = 0
		elif next_controller == center_controller:
			center_control_streak += 1
		else:
			center_controller = next_controller
			center_control_streak = 1
	else:
		center_controller = next_controller
		center_control_streak = 0
	if not state.battle_over and state.current_turn in COLORS:
		_current = Tactics.new(state, state.current_turn)
		_jobs.append(_current)
		set_process(true)
	if phase_trace.is_valid(): phase_trace.call(&"insights_captured")
	_position_metrics = {
		"material": material,
		"center": center,
		"in_check": {"white": false, "black": false},
		"in_checkmate": {"white": false, "black": false},
	}


func _process(_delta: float) -> void:
	if _jobs.is_empty():
		set_process(false)
		return
	var deadline := Time.get_ticks_usec() + SLICE_USEC
	if phase_trace.is_valid(): phase_trace.call(&"insights_slice_start")
	var updated := false
	while not _jobs.is_empty():
		var job := _jobs[0]
		job.advance()
		if job.phase == Tactics.Phase.DONE:
			_jobs.pop_front()
			if job.in_check:
				checks_received[job.color] += 1
			if job.in_mate:
				mate_threats_received[job.color] += 1
			if job == _current:
				var check := {"white": false, "black": false}
				var mate := {"white": false, "black": false}
				check[job.color] = job.in_check
				mate[job.color] = job.in_mate
				_position_metrics.in_check = check
				_position_metrics.in_checkmate = mate
				_current = null
			updated = true
		if Time.get_ticks_usec() >= deadline:
			break
	set_process(not _jobs.is_empty())
	if updated:
		changed.emit(snapshot())
	if phase_trace.is_valid(): phase_trace.call(&"insights_slice_end")


func _king_ability_ready(color: String) -> bool:
	if model == null:
		return false
	var king := model.get_king(color) as KingPiece
	return king != null and king.has_active_ability() and king.is_active_ability_ready()


func _disconnect_model() -> void:
	if model == null:
		return
	if model.primary_action_committed.is_connected(_on_primary_action_committed):
		model.primary_action_committed.disconnect(_on_primary_action_committed)
	if model.settled_action_completed.is_connected(_on_settled_action_completed):
		model.settled_action_completed.disconnect(_on_settled_action_completed)
	if model.board_rebuilt.is_connected(_on_board_rebuilt):
		model.board_rebuilt.disconnect(_on_board_rebuilt)


static func material_counts(state: ChessCoreState) -> Dictionary:
	var result := {"white": 0, "black": 0}
	if state == null:
		return result
	for piece in state.pieces:
		if piece.color in COLORS and not piece.is_king():
			result[piece.color] = int(result[piece.color]) + int(MATERIAL_VALUES.get(piece.type_id, 1))
	return result


static func center_counts(state: ChessCoreState) -> Dictionary:
	var result := {"white": 0, "black": 0}
	if state == null:
		return result
	for coordinate in CENTER_SQUARES:
		var piece := state.occupant(coordinate)
		if piece != null and piece.color in COLORS:
			result[piece.color] = int(result[piece.color]) + 1
	return result


static func leading_color(counts: Dictionary) -> String:
	var white := int(counts.get("white", 0))
	var black := int(counts.get("black", 0))
	if white == black:
		return ""
	return "white" if white > black else "black"


## Synchronous single-query entry points for callers outside the live HUD.
static func is_king_in_check(state: ChessCoreState, king_color: String) -> bool:
	var job := Tactics.new(state, king_color)
	while job.phase in [Tactics.Phase.START_CHECK, Tactics.Phase.CHECK]:
		job.advance()
	return job.in_check


static func is_king_mate_threatened(state: ChessCoreState, king_color: String) -> bool:
	var job := Tactics.new(state, king_color)
	if job.phase != Tactics.Phase.DONE:
		job.phase = Tactics.Phase.START_MATE
	while job.phase != Tactics.Phase.DONE:
		job.advance()
	return job.in_mate


static func _empty_side_metric() -> Dictionary:
	return {"white": 0, "black": 0}
