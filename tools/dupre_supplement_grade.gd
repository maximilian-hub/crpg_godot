extends "res://tools/dupre_supplement.gd"
## Run after decisions have been committed. Enumerate every immediate reply
## and every nested option after the actual played root. Single scenario
## draws are unknown. No evaluation weights or Dupré choice policy here.
enum Outcome { FAIL, UNKNOWN, HOLD }

var side := ""
var goal := ""
var king: ChessCorePiece
var protected_ids := []
var observed := {}


func _holds(s: ChessCoreState, protect: bool) -> int:
	if s.battle_over:
		if s.battle_result == side: return Outcome.HOLD
		if s.battle_result != "draw": return Outcome.FAIL
	if protect:
		for id in protected_ids:
			if s.piece_by_id(id) == null: return Outcome.FAIL
		if goal == "fork14":
			var remaining := s.piece_by_id(king.piece_id)
			if remaining == null or remaining.current_hp < king.current_hp: return Outcome.FAIL
	return Outcome.HOLD


func _branch(step: ChessCoreStepResult, path: Array, streams: Dictionary) -> Dictionary:
	if step.status == PENDING:
		var caller := step.state.piece_by_id(step.choice.piece_id)
		var own := caller.color == side
		var result := {"safety":Outcome.FAIL if own else Outcome.HOLD, "goal":Outcome.FAIL if own else Outcome.HOLD}
		if not _require(not step.choice.options.is_empty(), "empty prompt"): return result
		for option in step.choice.options:
			var pick := {"kind":String(step.choice.kind),"owner":caller.color,"option":_wire(option)}
			var next := ClassicChessCore.resolve_choice(step.state, option, false)
			var child := _branch(next, path + [pick], streams)
			for key in result:
				result[key] = maxi(result[key], child[key]) if own else mini(result[key], child[key])
		return result
	_require(step.status == OK_STEP, "illegal resolution during grade")
	observed.leaves += 1
	if step.state.random_states != streams:
		observed.random_leaves += 1
		return {"safety":Outcome.UNKNOWN, "goal":Outcome.UNKNOWN}
	var value := _holds(step.state, true)
	if value == Outcome.FAIL and not observed.has("example"):
		# One concrete adverse leaf. It may be avoidable by a friendly choice.
		observed["example"] = path
	return {"safety":_holds(step.state, false), "goal":value}


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	side = s.current_turn
	goal = item.category
	protected_ids = []
	for p in s.pieces:
		if p.color != side: continue
		if p.is_king(): king = p
		if goal == "fork14" and p.type_id == &"rook": protected_ids.append(p.piece_id)
		if goal == "queen20" and p.type_id == &"queen": protected_ids.append(p.piece_id)
	if goal == "fork14": _require(protected_ids.size() == 2, "missing rooks")
	if goal == "queen20": _require(protected_ids.size() == 1, "missing queen")
	var line := []
	var root_action: Dictionary = item.played
	var child := _transition(s, root_action, root_action.choices, line)
	if child == null: return {}
	_require(JSON.parse_string(JSON.stringify(line[0])) == root_action, "changed actual execution")
	observed = {"id":item.id, "replies":0, "leaves":0, "random_leaves":0}
	var safety := _holds(child, false)
	var value := _holds(child, true)
	if child.random_states != s.random_states:
		observed.random_leaves += 1
		safety = Outcome.UNKNOWN
		value = Outcome.UNKNOWN
	elif child.battle_over:
		observed["terminal"] = child.battle_result
	elif child.current_turn == side:
		observed["retained"] = true
		if goal in ["knight","queen","grant"]:
			observed["follow"] = _position(child)
		safety = Outcome.UNKNOWN
		value = Outcome.UNKNOWN
	else:
		var replies := ClassicChessCore.legal_actions(child, child.current_turn)
		_require(not replies.is_empty(), "unsettled turn without legal reply")
		observed.replies = replies.size()
		for reply in replies:
			var resolved := ClassicChessCore.resolve_action(child, reply, false)
			var grade := _branch(resolved, [Desc.descriptor(reply)], child.random_states)
			safety = mini(safety, grade.safety)
			value = mini(value, grade.goal)
	observed["safety"] = Outcome.keys()[safety]
	observed["goal"] = Outcome.keys()[value]
	return observed
