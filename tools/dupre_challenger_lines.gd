extends "res://tools/dupre_supplement.gd"
## Offline intervention after actual play. Only return the new position and
## the acting side's ordinary history to the next decision process.
const B := preload("res://scripts/ai/dupre_classic_core_backend.gd")


func _reply(s: ChessCoreState, preferred: String, strict: bool, line: Array) -> ChessCoreState:
	var best: ChessCoreAction
	var priority := -INF
	var count := 0
	for a in ClassicChessCore.legal_actions(s, s.current_turn):
		var rank := B._reply_priority(s, a)
		if _move(a) == preferred:
			count += 1
			rank = INF
		if rank > priority:
			best = a
			priority = rank
	if not _require(best != null and count <= 1 and (not strict or count == 1), "missing or ambiguous defense " + preferred):
		return null
	var step := ClassicChessCore.resolve_action(s, best, false)
	var choices := []
	while step.status == PENDING:
		var opt = B.policy_option(step.state, step.choice)
		if not _require(opt != null, "cannot settle defense"): return null
		choices.append(_wire(opt))
		step = ClassicChessCore.resolve_choice(step.state, opt, false)
	if not _require(step.status == OK_STEP, "illegal defense"): return null
	var event := Desc.descriptor(best)
	event["color"] = best.color
	return _transition(s, event, choices, line)


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	var side := s.current_turn
	var rng := s.random_states.duplicate()
	var line := []
	var own_history := []
	var projectile := ""
	var landed := false
	for i in item.actions.size():
		var a: Dictionary = item.actions[i]
		if not _require(s.current_turn == side and not s.battle_over, "wrong player"): return {}
		s = _transition(s, a, a.choices, line)
		if s == null or not _require(JSON.parse_string(JSON.stringify(line.back())) == a, "altered play"): return {}
		own_history.append(_position(s))
		if not projectile.is_empty() and not s.entities_by_id.has(projectile): landed = true
		if s.battle_over or landed or i >= item.replies.size(): break
		if not _require(s.current_turn != side, "unexpected extra turn"): return {}
		s = _reply(s, item.replies[i], i == 0, line)
		if s == null: return {}
		if i == 0 and item.replies[0] == "@b3e3":
			for e in s.autonomous_entities:
				if e.type_id == &"arc_mortar": projectile = e.entity_id
			_require(not projectile.is_empty(), "shot missing")
	_require(own_history.size() == item.actions.size() and s.random_states == rng, "changed or sampled branch")
	return {"id":item.id,"line":line,"position":_position(s),"own_history":own_history,
		"projectile":projectile,"landed":landed,"winner":s.battle_result}
