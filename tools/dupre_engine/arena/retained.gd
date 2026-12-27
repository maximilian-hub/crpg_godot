extends "res://tools/dupre_engine/gain/replies.gd"
## There is no opposing primary before this actor plays again. Check the
## real sequence including all choices and measure only its settled cost.

func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null or not _require(normalize_cargo(s),"invalid cargo"): return {}
	var original := immutable(s)
	side = s.current_turn
	rival = "white" if side=="black" else "black"
	king_id = ""
	initial_hp = 0
	protected_rooks.clear()
	for p in s.pieces:
		if p.color == side and p.is_king():
			king_id = p.piece_id
			initial_hp = p.current_hp
	if not _require(king_id!="" and initial_hp>0,"missing king"): return {}
	var line := []
	var q := _transition(s,item.played,item.played.choices,line)
	if q==null: return {}
	if not _require(q.random_states==s.random_states and not q.battle_over and
			q.current_turn==side and q.pending_choice==null,"turn did not return"): return {}
	_require(immutable(s)==original,"mutated start")
	return {"id":item.id,"played":line[0],"settled":_position(q),"start":_facts(s),"after":_facts(q)}
