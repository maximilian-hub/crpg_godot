extends "res://tools/dupre_native/wraith/pursuit/oracle.gd"
## Reconstruct the actor and each prompt from the core. The search output
## supplies primary actions and moving-pawn promotions only.
var evaluator := Ladder.new()
var work := 0


func resolve(s: ChessCoreState, a: ChessCoreAction, option = null) -> ChessCoreStepResult:
	var step := ClassicChessCore.resolve_action(s, a, true) if a else ClassicChessCore.resolve_choice(s, option, true)
	work += 1
	if not _require(step.status in [OK_STEP, PENDING] and step.state.random_states == s.random_states,
			"invalid or stochastic transition"): return null
	return step


# Quarterly can grant a second copy of an existing command. As in the
# Quarterly player, only execution can take one identical representative.
func _find(s: ChessCoreState, move) -> ChessCoreAction:
	var p := s.piece_by_id(move.piece_id)
	if p == null or p.granted_movement_types.is_empty(): return super._find(s, move)
	for a in ClassicChessCore.legal_actions(s, s.current_turn):
		if a.color == move.color and Audit.matches(move, Desc.descriptor(a)): return a
	_require(false, "missing granted route")
	return null


func replay(s: ChessCoreState, moves: Array) -> Dictionary:
	var turns := []
	for move in moves:
		var actor := s.current_turn
		var command: Dictionary = move.duplicate()
		command.color = actor
		var a := _find(s, command)
		if a == null: return {}
		var step := resolve(s, a)
		if step == null: return {}
		var passes := 0
		var answers := []
		while true:
			for event in step.events:
				if event.kind == &"turn_passed": passes += 1
			s = step.state
			if step.status != PENDING: break
			var c := s.pending_choice
			var owner := s.piece_by_id(c.piece_id).color
			var branch: bool = answers.is_empty() and c.kind == &"promotion" and c.piece_id == move.piece_id and owner == actor
			if branch and not _require(move.has("promotion"), "missing searched promotion"): return {}
			var option = StringName(move.promotion) if branch else Backend.policy_option(s, c)
			answers.append({"kind":c.kind, "owner":owner, "option":plain(option), "searched":branch})
			step = resolve(s, null, option)
			if step == null: return {}
		if not _require(move.has("promotion") == (not answers.is_empty() and answers[0].searched),
				"unexpected promotion"): return {}
		turns.append({"actor":actor, "passes":passes, "answers":answers})
	return {"turns":turns, "result":s.battle_result, "score":int(evaluator.score(s, turns.size()))}


# Small, prompt-free positions only. Exhaust every reply without pruning,
# move ordering, or any extension. Keep the full score for every first action.
func exhaustive(s: ChessCoreState, left: int, ply: int) -> int:
	if left == 0 or s.battle_over: return int(evaluator.score(s, ply))
	var values := []
	for a in ClassicChessCore.legal_actions(s, s.current_turn):
		var child := resolve(s, a)
		if child == null or not _require(child.status == OK_STEP, "unexpected choice in defense"): return 0
		values.append(exhaustive(child.state, left-1, ply+1))
	if not _require(not values.is_empty(), "unsettled turn"): return 0
	return values.max() if s.current_turn == evaluator.perspective else values.min()


func outcomes(s: ChessCoreState, queen: String, totals: Dictionary) -> void:
	if s.pending_choice != null:
		for option in s.pending_choice.options:
			var step := resolve(s, null, option)
			if step != null: outcomes(step.state, queen, totals)
		return
	totals.answers += 1
	if s.battle_over and s.battle_result not in ["draw", evaluator.perspective]: totals.losses += 1
	if s.piece_by_id(queen) == null: totals.captures += 1


func replies(s: ChessCoreState, move: Dictionary) -> Dictionary:
	var queen := ""
	for p in s.pieces:
		if p.type_id == &"queen" and p.color == s.current_turn: queen = p.piece_id
	if not _require(not queen.is_empty(), "missing queen"): return {}
	move.color = s.current_turn
	var a := _find(s, move)
	if a == null: return {}
	var step := resolve(s, a)
	if step == null or not _require(step.status == OK_STEP and not step.state.battle_over and
			step.state.current_turn != evaluator.perspective, "expected opponent turn"): return {}
	s = step.state
	var rows := []
	for reply in ClassicChessCore.legal_actions(s, s.current_turn):
		var result := resolve(s, reply)
		if result == null: return {}
		var row := {"move":plain(route(reply)), "answers":0, "losses":0, "captures":0}
		outcomes(result.state, queen, row)
		rows.append(row)
	return {"queen":s.piece_by_id(queen) != null, "replies":rows}


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null or not _require(normalize_cargo(s), "invalid cargo"): return {}
	var before := immutable(s)
	evaluator.perspective = s.current_turn
	evaluator.terminal_distance = true
	work = 0
	var row := {"id":item.id}
	if item.has("horizon"):
		row.roots = []
		for a in ClassicChessCore.legal_actions(s, s.current_turn):
			var step := resolve(s, a)
			if step == null or not _require(step.status == OK_STEP, "pending defense"): return {}
			row.roots.append({"move":plain(route(a)), "score":exhaustive(step.state, int(item.horizon)-1, 1)})
	elif item.has("reply"):
		row.merge(replies(s, item.reply))
	else:
		row.merge(replay(s, item.moves))
	_require(immutable(s) == before, "mutated initial position")
	row.work = work
	return row
