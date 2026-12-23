extends "res://tools/dupre_native/rules.gd"
## Untimed reference. Rebuild only fields used for scoring and classification.
const Leaf := preload("res://tools/dupre_terminal_leaf.gd")


func _grade(item: Dictionary) -> Dictionary:
	var state: Dictionary = item.state
	var s := _decode(state.position)
	if s == null: return {}
	s.pieces.assign(state.piece_order.map(func(id): return s.piece_by_id(id)))
	if not state.last_move.is_empty(): s.last_move.piece_id = String(state.last_move.piece_id)
	if state.choice != null:
		var c := ChessCoreChoice.new()
		c.piece_id = state.choice.piece_id
		c.kind = StringName(state.choice.kind)
		for opt in state.choice.options: c.options.append(_option(opt))
		s.pending_choice = c

	var before := immutable(s)
	var e := Ladder.new()
	e.order = "tactical"
	e.terminal_distance = true
	var scores := []
	for side in ["white","black"]:
		e.perspective = side
		for ply in [0,3,4]: scores.append(int(e.score(s,ply)))
	var attacks := []
	for p in s.pieces:
		var hits := []
		for i in 64:
			if ClassicChessCore.directly_attacks_square(s,p,Vector2i(i/8,i%8)): hits.append(i)
		attacks.append(hits)
	var legal := ClassicChessCore.legal_actions(s,s.current_turn)
	var ranked := []
	for d in e.rank_list(s,legal):
		ranked.append([Ladder.wire(d),d.index,d.reply_class,int(d.priority)])
	var k := Leaf.threatened_king(s) if not s.battle_over and s.pending_choice==null else null
	var candidates := []
	if k != null:
		for i in legal.size():
			if Leaf.candidate(s,legal[i],k): candidates.append(i)
	var policy = null
	var values := []
	if s.pending_choice != null:
		var c := s.pending_choice
		policy = plain(Backend.policy_option(s,c))
		if c.kind == &"raise_dead":
			for opt in c.options:
				var value := Backend._assess_summon(s,s.piece_by_id(c.piece_id),opt,Backend.SummonUse.RAISE_DEAD)
				values.append(roundi(100.0*value.score))
	_require(immutable(s)==before,"judgment changed the position")
	return {"id":item.id,"scores":scores,"attacks":attacks,"ranked":ranked,
		"screen":k!=null,"candidates":candidates,"policy":policy,"values":values}
