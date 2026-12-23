extends "res://tools/dupre_native/rules.gd"
## Classic-only diagnostic. Replay each independently searched branch from
## the original board. Also let the defender answer the published forecast.
func settle(s: ChessCoreState, a: ChessCoreAction) -> ChessCoreState:
	var step := ClassicChessCore.resolve_action(s,a,false)
	if not _require(step.status==OK_STEP and step.state.random_states==s.random_states and
			(step.state.battle_over or step.state.current_turn!=s.current_turn),
			"expected a deterministic alternating Classic decision"): return null
	return step.state


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	var e := Ladder.new()
	e.perspective = s.current_turn
	e.terminal_distance = true
	var n := 0
	for raw in item.moves:
		var desc: Dictionary = raw.duplicate()
		desc.color = s.current_turn
		var a := _find(s,desc)
		if a==null: return {}
		s = settle(s,a)
		if s==null: return {}
		n += 1
	if not _require(not s.battle_over and e.score(s,n)==item.score,"changed Classic horizon"): return {}
	var row := {"id":item.id,"score":item.score}
	if not item.spoil: return row
	if not _require(s.current_turn!=e.perspective,"expected opponent at frontier"): return {}
	var replies := ClassicChessCore.legal_actions(s,s.current_turn)
	var worst := INF
	for a in replies:
		var child := settle(s,a)
		if child==null: return {}
		var value := e.score(child,n+1)
		if value>=worst: continue
		worst = value
		var victim := s.occupant(a.target)
		row["reply"] = _move(a)
		row["victim"] = "" if victim==null else String(victim.type_id)
		row["after"] = int(value)
	row["replies"] = replies.size()
	return row
