extends "res://tools/dupre_engine/lines.gd"
## Verify the actual played choice before enumerating all opposing
## primaries and all consequent choices. Each statistic is a separate
## worst case. Independent minima need not occur on the same board.

var side := ""
var rival := ""
var king_id := ""
var protected_rooks := []
var initial_hp := 0
var leaves := 0
var prompts := 0


func _public(s: ChessCoreState) -> Dictionary:
	var pos := ClassicChessCore.export_position(s)
	pos.random_states.clear()
	for stream in [&"archer_volley", &"lunacy", &"wraith_curse_mark"]:
		var key := "dupre-v1/%s/%s/%d" % [stream,pos.current_turn,pos.global_turn_number]
		pos.random_states[stream] = ClassicChessCore.seeded_random_state(key.hash())
	return ChessPositionCodec.to_dictionary(pos)


func _facts(s: ChessCoreState) -> Dictionary:
	var hp := 0
	var material := 0
	var loose := 0
	for p in s.pieces:
		if p.is_king():
			if p.piece_id == king_id: hp = p.current_hp
			continue
		var value := 1
		if p.type_id == &"queen": value = 9
		elif p.type_id == &"rook": value = 5
		elif p.type_id in [&"bishop",&"knight"]: value = 3
		material += value if p.color == side else -value
		if p.color == side and value >= 5 and not s.battle_over:
			if not ClassicChessCore.attackers(s,p.coordinate,rival).is_empty() and \
					ClassicChessCore.attackers(s,p.coordinate,side).is_empty():
				loose += 1
	var keep := hp >= initial_hp
	for id in protected_rooks:
		if s.piece_by_id(id) == null: keep = false
	var won := s.battle_over and s.battle_result == side
	var safe := not s.battle_over or won or s.battle_result == "draw"
	return {"safe":int(safe),"hp":hp,"material":material,"covered":-loose,
			"fork":int(won or (safe and keep))}


func _merge(a: Dictionary, b: Dictionary, maximize: bool) -> Dictionary:
	if a.is_empty(): return b.duplicate()
	for k in a:
		a[k] = maxi(a[k],b[k]) if maximize else mini(a[k],b[k])
	return a


func _reply(step: ChessCoreStepResult) -> Dictionary:
	if step == null: return {}
	if step.status == OK_STEP:
		leaves += 1
		return _facts(step.state)
	prompts += 1
	var s := step.state
	var c := s.pending_choice
	if not _require(c != null and not c.options.is_empty(), "empty choice"): return {}
	var maximize := s.piece_by_id(c.piece_id).color == side
	var own := {}
	for pick in c.options:
		own = _merge(own,_reply(resolve(s,null,pick)),maximize)
	return own


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null or not _require(normalize_cargo(s), "invalid cargo"): return {}
	var original := immutable(s)
	side = s.current_turn
	rival = "white" if side=="black" else "black"
	king_id = ""
	initial_hp = 0
	protected_rooks.clear()
	leaves = 0
	prompts = 0
	for p in s.pieces:
		if p.color != side: continue
		if p.is_king():
			king_id = p.piece_id
			initial_hp = p.current_hp
		if p.type_id == &"rook": protected_rooks.append(p.piece_id)
	if not _require(king_id != "" and initial_hp>0, "missing king"): return {}
	var move: Dictionary
	if item.has("archived"):
		# The first audit retained notation and full path only. Require
		# one legal interpretation with zero unknown prompt answers.
		var matches := []
		for a in ClassicChessCore.legal_actions(s,side):
			if _move(a) != item.archived: continue
			var m := Desc.descriptor(a)
			if m.path != item.path: continue
			m.color = side
			m.choices = []
			matches.append(m)
		if not _require(matches.size()==1,"historical route"): return {}
		move = matches[0]
	else:
		move = item.played
	var line := []
	var q := _transition(s,move,move.choices,line)
	if q == null or not _require(q.random_states == s.random_states,"sampled action"): return {}
	var event = JSON.parse_string(JSON.stringify(line[0]))
	if not item.has("archived") and not _require(event==move,"changed selection"): return {}
	var details := []
	var worst := {}
	var winner := q.battle_result
	if q.battle_over:
		worst = _facts(q)
	elif _require(q.current_turn == rival, "retained primary requires a different grade"):
		for a in ClassicChessCore.legal_actions(q,rival):
			var value := _reply(resolve(q,a))
			if not _require(not value.is_empty(), "reply not settled"): return {}
			details.append({"move":_move(a),"grade":value})
			worst = _merge(worst,value,false)
		_require(not details.is_empty(),"missing opposing command")
	_require(immutable(s)==original,"mutated starting position")
	return {"id":item.id,"played":event,"settled":_position(q),"public":_public(q),"actor":side,"winner":winner,
			"start":_facts(s),"after":_facts(q),"worst":worst,"replies":details,
			"leaves":leaves,"prompts":prompts,"rooks":protected_rooks.size()}
