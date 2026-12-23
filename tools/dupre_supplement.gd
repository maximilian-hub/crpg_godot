extends SceneTree
## Offline rules checks and live CPU play for the planning supplement. The play
## process receives positions and history only. Other modes can see answers.
const Desc := preload("res://tools/dupre_last_defense_audit.gd")
const Audit := preload("res://tools/dupre_previous_defense_audit.gd")
const OK_STEP := ChessCoreStepResult.Status.COMPLETED
const PENDING := ChessCoreStepResult.Status.PENDING_CHOICE

var errors := []
var label := ""


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var requests: Array = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	var rows := []
	for item in requests:
		label = item.id
		match args[0]:
			"validate": rows.append(_validate(item))
			"play": rows.append(await _play(item))
			"grade": rows.append(_grade(item))
			_: errors.append("unknown mode")
	if not errors.is_empty():
		for message in errors: printerr("INVALID ", message)
		quit(1)
		return
	var file := FileAccess.open(args[2], FileAccess.WRITE)
	file.store_string(JSON.stringify(rows))
	file.close()
	quit(0)


func _require(ok: bool, reason: String) -> bool:
	if not ok: errors.append(label + " " + reason)
	return ok


func _decode(data: Dictionary) -> ChessCoreState:
	var pos: ChessPosition = ChessPositionCodec.from_dictionary(data).position
	if not _require(pos != null, "position decode"): return null
	var imported := ClassicChessCore.import_position(pos)
	if not _require(imported.ok, imported.get("error", "core import")): return null
	return imported.state


func _position(s: ChessCoreState) -> Dictionary:
	return ChessPositionCodec.to_dictionary(ClassicChessCore.export_position(s))


func _square(c: Vector2i) -> String:
	return String.chr(97 + c.y) + str(8 - c.x)


func _move(a: ChessCoreAction) -> String:
	return ("@" if a.kind == ChessCoreAction.Kind.ACTIVE_ABILITY else "") + _square(a.from) + _square(a.target)


# Author shorthand is accepted only for unambiguous routes. Recorded and
# played actions must identify the actor, piece, kind, both squares and path.
func _find(s: ChessCoreState, move) -> ChessCoreAction:
	var matches := []
	for a in ClassicChessCore.legal_actions(s, s.current_turn):
		if move is String:
			if _move(a) != move: continue
		else:
			if not Audit.matches(move, Desc.descriptor(a)) or move.color != a.color: continue
		matches.append(a)
	if not _require(matches.size() == 1, "expected one route for %s, found %d" % [move, matches.size()]): return null
	return matches[0]


func _option(value):
	if value is Array: return Vector2i(value[0], value[1])
	if value is String and value.length() == 2 and value[0] in "abcdefgh" and value[1] in "12345678":
		return Vector2i(8 - int(value[1]), value.unicode_at(0) - 97)
	return StringName(value)


func _wire(value):
	if value is Vector2i: return [value.x, value.y]
	return String(value)


func _transition(s: ChessCoreState, move, selections: Array, line: Array) -> ChessCoreState:
	var a := _find(s, move)
	if a == null: return null
	var event := Desc.descriptor(a)
	event["color"] = a.color
	event["choices"] = []
	var step := ClassicChessCore.resolve_action(s, a, false)
	for sel in selections:
		if not _require(step.status == PENDING, "unexpected extra choice"): return null
		if sel is Dictionary and not _require(String(step.choice.kind) == sel.kind, "choice kind"): return null
		var opt = _option(sel.option if sel is Dictionary else sel)
		var owner := step.state.piece_by_id(step.choice.piece_id).color
		event.choices.append({"kind":step.choice.kind, "owner":owner, "option":_wire(opt)})
		step = ClassicChessCore.resolve_choice(step.state, opt, false)
	if not _require(step.status == OK_STEP, "unsettled move " + _move(a) + " " + (str(step.choice.options) if step.choice != null else step.error)): return null
	event["winner"] = step.state.battle_result
	event["next"] = step.state.current_turn
	line.append(event)
	return step.state


func _line(s: ChessCoreState, moves: String, line: Array, context := {}) -> ChessCoreState:
	for token in moves.split(" ", false):
		var fields := token.split("=")
		s = _transition(s, fields[0], Array(fields).slice(1), line)
		if s == null: return null
		if not context.is_empty() and line.back().color == context.side:
			context.own_actions.append(line.back())
			context.settled_history.append(_position(s))
	return s


func _validate(item: Dictionary) -> Dictionary:
	var s: ChessCoreState
	var prefix := []
	var ctx := {"side":item.side, "own_actions":[], "settled_history":[]}
	if item.has("opening"):
		var pos := ChessPositionPresets.normal_start(&"classic_king", &"classic_king")
		for i in pos.pieces.size(): pos.pieces[i].piece_id = "piece_%d" % (i+1)
		pos.next_state_id = 33
		for stream in [&"lunacy", &"archer_volley", &"wraith_curse_mark"]:
			pos.random_states[stream] = ClassicChessCore.seeded_random_state(90210)
		s = _line(ClassicChessCore.import_position(pos).state, item.opening, prefix, ctx)
	else:
		s = _decode(item.position)
	if s == null or not _require(s.current_turn == item.side and not s.battle_over, "wrong turn"): return {}
	var kings := {}
	var danger := []
	for p in s.pieces:
		if p.is_king(): kings[p.color] = String(p.type_id)
		if p.is_king() or p.type_id in [&"rook", &"queen"]:
			var enemy := "white" if p.color == "black" else "black"
			if not ClassicChessCore.attackers(s, p.coordinate, enemy).is_empty():
				danger.append(_square(p.coordinate))
	var legal := []
	var captures := 0
	for a in ClassicChessCore.legal_actions(s, s.current_turn):
		legal.append(Desc.descriptor(a))
		if a.kind == ChessCoreAction.Kind.MOVE and s.occupant(a.target) != null: captures += 1
	var result := {"id":item.id, "legal":legal, "kings":kings, "pieces":s.pieces.size(),
		"captures":captures, "attacked":danger, "lines":[], "history":ctx, "prefix":prefix}
	if item.has("opening"): result["position"] = _position(s)
	if item.has("recorded"):
		var original: Dictionary = item.recorded
		var played := _transition(s, original.action, original.selections, [])
		if played != null:
			var after := _decode(original.after)
			if after != null:
				_require(_position(played) == _position(after), "recorded transition changed")
	for moves in item.lines:
		var line := []
		var end := _line(s, moves, line)
		if end == null: continue
		_require(s.random_states == end.random_states, "stochastic reference line")
		result.lines.append(line)
	return result


func _new_cpu() -> ChessCpuPlayer:
	return ChessCpuPlayer.new()


func _cpu(model: ChessBoardModel, side: String) -> ChessCpuPlayer:
	var cpu := _new_cpu()
	cpu.model = model
	root.add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, side)
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	return cpu


func _play(item: Dictionary) -> Dictionary:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	model.forced_pass_delay_seconds = 0
	root.add_child(model)
	var start := _decode(item.position)
	if start == null or not _require(model.load_position(ClassicChessCore.export_position(start)), "model import"):
		model.free()
		return {}
	var side := model.current_turn
	var cpu := _cpu(model, side)
	var other := _cpu(model, model.get_other_color(side))
	var cfg: Dictionary = item.context
	cpu.set_random_seed(int(cfg.seed))
	other.set_random_seed(90210)
	if cfg.has("rng_state"): cpu.rng.state = int(String(cfg.rng_state))
	cpu.king_safety_turns_remaining = int(cfg.get("king_safety_turns", 0))
	var brain := cpu.brain as DupreAiBrain
	for h in cfg.get("settled_history", []):
		brain.on_position_settled(ChessPositionCodec.from_dictionary(h).position)
	for a in cfg.get("own_actions", []):
		brain.previous_own_actions[a.piece_id] = {"from":Vector2i(a.from[0],a.from[1]), "to":Vector2i(a.target[0],a.target[1])}
	brain.max_book_moves = 0
	brain.think_budget_msec = int(item.ms)
	brain.max_reply_leaves = int(item.work)
	brain.candidate_limit = 6
	var result := await _turn(item,cpu,other,start)
	cpu.free()
	other.free()
	model.free()
	return result


func _turn(item: Dictionary, cpu: ChessCpuPlayer, other: ChessCpuPlayer, start: ChessCoreState) -> Dictionary:
	var model := cpu.model
	var side := cpu.controlled_color
	var selections := []
	var collect := func(kind, option): selections.append({"kind":kind, "option":_wire(option)})
	model.authoritative_selection_committed.connect(collect)
	var began := Time.get_ticks_usec()
	var thought: ChessAiThought = await cpu.think()
	var elapsed := Time.get_ticks_usec() - began
	var result := {}
	if _require(thought != null, "no thought"):
		var selected := ChessActionCodec.describe(ChessPrimaryAction.new(thought.action_kind,
			model.board[thought.piece_coordinate.x][thought.piece_coordinate.y], thought.target, thought.path))
		var p := thought.search_profile
		_require(not p.opening_book_hit and p.invalid_root_candidates == 0 and p.get("chance_policy") == &"public_sample_v1", "invalid search")
		_require(_position(start) == ChessPositionCodec.to_dictionary(model.capture_position()), "mutated root")
		var accepted := await cpu.execute_thought()
		for i in 12:
			if not model.has_pending_reaction(): break
			var pending := model.get_pending_reaction()
			var decider := cpu if pending.calling_piece.color == side else other
			await decider._resolve_manual_reactions()
		await process_frame
		_require(accepted and model.is_settled(), "live action failed")
		var line := []
		var played := _transition(start, selected, selections, line)
		if played != null:
			_require(_position(played) == ChessPositionCodec.to_dictionary(model.capture_position()), "live/core divergence")
			result = {"id":item.id, "played":line.front(), "elapsed_us":elapsed, "score":thought.score,
				"performance":thought.to_dictionary().performance, "candidates":thought.candidates}
	model.authoritative_selection_committed.disconnect(collect)
	return result


func _grade(_item: Dictionary) -> Dictionary:
	return {}
