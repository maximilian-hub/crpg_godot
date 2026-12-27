extends "res://tools/dupre_native/wraith/pursuit/oracle.gd"
## Independent four-action proof on Charge 48. No native engine, response
## policy or numerical evaluation. A grant belongs to its actual owner.
var steps := 0


func outcomes(s: ChessCoreState, a: ChessCoreAction, rows: Array, choices: Array, option = null) -> void:
	var step := ClassicChessCore.resolve_action(s, a, false) if a else ClassicChessCore.resolve_choice(s, option, false)
	steps += 1
	if not _require(step.status in [OK_STEP, PENDING] and s.random_states == step.state.random_states,
			"unresolved or stochastic action"): return
	var child := step.state
	if step.status == PENDING:
		var choice := child.pending_choice
		if not _require(child.piece_by_id(choice.piece_id).color == "white" and
				choice.kind in [&"movement_type_grant", &"promotion"] and not choice.options.is_empty(), "unexpected choice " + str(choice.kind)): return
		for value in choice.options:
			outcomes(child, null, rows, choices + [{"kind":String(choice.kind), "option":plain(value)}], value)
	else:
		rows.append({"state":child, "choices":choices})


func successors(s: ChessCoreState, a: ChessCoreAction) -> Array:
	var rows := []
	outcomes(s, a, rows, [])
	_require(not rows.is_empty(), "missing successor")
	return rows


# A single verified winning action is sufficient at the last ply.
func finish(s: ChessCoreState) -> Dictionary:
	if s.battle_over: return {"terminal":true} if s.battle_result == "white" else {}
	if not _require(s.current_turn == "white", "unexpected last actor"): return {}
	for a in ClassicChessCore.legal_actions(s, "white"):
		for result in successors(s, a):
			if result.state.battle_over and result.state.battle_result == "white":
				return {"move":_move(a), "choices":result.choices}
	return {}


func defenses(s: ChessCoreState) -> Array:
	if s.battle_over or s.current_turn != "black": return []
	var rows := []
	for a in ClassicChessCore.legal_actions(s, "black"):
		var next := successors(s, a)
		if not _require(next.size() == 1 and next.front().choices.is_empty(), "Black response has choices"): return []
		var witness := finish(next.front().state)
		if witness.is_empty(): return []
		rows.append({"move":_move(a), "answer":witness})
	return rows


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null or not _require(s.current_turn == "black", "expected Black"): return {}
	var before := immutable(s)
	steps = 0
	var roots := []
	for a in ClassicChessCore.legal_actions(s, "black"):
		var results := successors(s, a)
		if not _require(results.size() == 1 and results.front().choices.is_empty(), "unexpected Black choice"): return {}
		var child: ChessCoreState = results.front().state
		if not _require(not child.battle_over and child.current_turn == "white", "expected White"): return {}
		var replies := ClassicChessCore.legal_actions(child, "white")
		var record := {"first":_move(a), "primaries":replies.size(), "answers":0, "immediate":[], "forced":[]}
		var quiet := []
		for move in replies:
			for result in successors(child, move):
				record.answers += 1
				var pick := {"move":_move(move), "choices":result.choices}
				if result.state.battle_over and result.state.battle_result == "white":
					record.immediate.append(pick)
				else:
					quiet.append([pick, result.state])
		if record.immediate.is_empty():
			for entry in quiet:
				var proof := defenses(entry[1])
				if not proof.is_empty():
					var pick: Dictionary = entry[0]
					pick.replies = proof
					record.forced.append(pick)
		roots.append(record)
	_require(before == immutable(s), "modified root")
	return {"id":label, "steps":steps, "roots":roots}
