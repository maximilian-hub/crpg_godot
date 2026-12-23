extends "res://tools/dupre_native/mobility/oracle.gd"
## Evaluate both sides directly on the authoritative settled board. Replay
## the actual forecast, including grants and chosen promotion types.

func _play_one(s: ChessCoreState, move: Dictionary) -> ChessCoreState:
	for a in ClassicChessCore.legal_actions(s, s.current_turn):
		if not Audit.matches(move, Desc.descriptor(a)): continue
		var step := ClassicChessCore.resolve_action(s, a, false)
		while step.status == PENDING:
			var option = Backend.policy_option(step.state, step.choice)
			if step.choice.kind == &"promotion":
				if not _require(move.has("promotion"), "missing branch"): return null
				option = StringName(move.promotion)
			step = ClassicChessCore.resolve_choice(step.state, option, false)
		if not _require(step.status == OK_STEP and s.random_states == step.state.random_states, "unresolved choice"): return null
		return step.state
	_require(false, "invalid forecast")
	return null


func _grade(item: Dictionary) -> Dictionary:
	var start := _initial(item)
	if start == null: return {}
	var e := Ladder.new()
	e.perspective = start.current_turn
	e.terminal_distance = true
	var samples := []
	var children := {}
	var scores := []
	for arm in item.lines:
		var s := start
		var ply := 0
		for a in item.lines[arm]:
			s = _play_one(s, a)
			if s == null: return {}
			ply += 1
			if ply == 1 and item.get("pair", false):
				if not _require(s.current_turn != start.current_turn and not s.battle_over, "unexpected next actor"): return {}
				children[arm] = _position(s)
		var w: int = _mobility(s, "white").count
		var b: int = _mobility(s, "black").count
		var delta := w - b if start.current_turn == "white" else b - w
		var value := int(e.score(s, ply))
		if arm == "after" and not s.battle_over:
			value = value * 10 + clampi(delta, -49, 49)
		samples.append({"position":_position(s), "counts":[w,b]})
		scores.append({"arm":arm, "value":value})
	return {"id":item.id, "samples":samples, "scores":scores, "children":children}
