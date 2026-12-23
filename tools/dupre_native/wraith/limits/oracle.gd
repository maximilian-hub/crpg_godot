extends "res://tools/dupre_native/depth/proof.gd"
## Test survival with the actual player at each decision, including prompts.
## A retained turn is another primary action by the same player.
const Slime := preload("res://tools/dupre_native/slime/oracle.gd")


func boundary(s: ChessCoreState) -> Dictionary:
	var events := []
	for i in 2:
		var actions := ClassicChessCore.legal_actions(s, s.current_turn)
		if not _require(actions.size() == 1, "expected forced move"): return {}
		var step := ClassicChessCore.resolve_action(s, actions[0], true)
		if not _require(step.status == (OK_STEP if i == 0 else PENDING), "unexpected continuation"): return {}
		for event in step.events: events.append(String(event.kind))
		s = step.state
	var c := s.pending_choice
	return {"id":label, "events":events, "kind":String(c.kind), "owner":s.piece_by_id(c.piece_id).color}


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null or not _require(Slime.normalize_cargo(s), "invalid cargo"): return {}
	for e in s.autonomous_entities:
		if e.type_id == &"arc_mortar": e.custom_state.landing_turn = int(e.custom_state.landing_turn)
		if e.type_id == &"wraith": e.custom_state.next_move_turn = int(e.custom_state.next_move_turn)
	if item.get("boundary", false): return boundary(s)
	var before := immutable(s)
	own = s.current_turn
	win_required = false
	work = 0
	prompts = 0
	var rows := []
	for a in ClassicChessCore.legal_actions(s, own):
		var child := transition(s, a)
		if child == null: return {}
		var move := Ladder.wire(Backend.describe(a))
		var c := child.pending_choice
		var picks := [null]
		if c != null and c.kind == &"promotion" and c.piece_id == move.piece_id and s.piece_by_id(c.piece_id).color == own:
			picks.assign(c.options)
		for pick in picks:
			var settled := child if pick == null else transition(child, null, pick)
			if settled == null: return {}
			var plan := move.duplicate()
			if pick != null: plan.promotion = String(pick)
			rows.append({"move":plan, "direct":child.battle_over and child.battle_result == own,
				"pending":c != null, "safe":proves(settled, int(item.horizon)-1)})
	_require(before == immutable(s), "mutated root")
	return {"id":item.id, "work":work, "prompts":prompts, "plans":rows}
