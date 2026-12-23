extends "res://tools/dupre_native/depth/proof.gd"
## Post-search counterexample check. A single legal White setup suffices
## only if it refutes every Black response, including abilities and prompts.
var finishes := 0


func finish(s: ChessCoreState) -> String:
	if s.battle_over: return "won" if s.battle_result=="white" else ""
	if s.pending_choice!=null:
		var c := s.pending_choice
		if not _require(s.piece_by_id(c.piece_id).color=="white","unexpected Black choice"): return ""
		for opt in c.options:
			var hit := finish(transition(s,null,opt))
			if hit!="": return hit
		return ""
	if not _require(s.current_turn=="white","expected final White turn"): return ""
	for a in Audit.threats_first(s):
		if not proves(transition(s,a),0):
			finishes += 1
			return _move(a)
	return ""


func attack(s: ChessCoreState) -> Dictionary:
	if s.battle_over: return {"setup":"won","hits":[]} if s.battle_result=="white" else {}
	if not _require(s.pending_choice==null and s.current_turn=="white","unexpected attacker"): return {}
	var actions := Audit.threats_first(s)
	# The forecast affects the order of the trial, never the legal list.
	for a in actions:
		if _move(a)=="a6a8":
			actions.erase(a)
			actions.push_front(a)
			break
	for a in actions:
		var next := transition(s,a)
		if next.pending_choice!=null: continue # White can choose a different setup.
		if next.battle_over:
			if next.battle_result=="white": return {"setup":_move(a),"hits":[]}
			continue
		if not _require(next.current_turn=="black","unexpected defender"): return {}
		var replies := ClassicChessCore.legal_actions(next,next.current_turn)
		if not _require(not replies.is_empty(),"unsettled defense"): return {}
		var hits := []
		for b in replies:
			var kill := finish(transition(next,b))
			if kill=="": break
			hits.append([_move(b),kill])
		if hits.size()==replies.size(): return {"setup":_move(a),"hits":hits}
	return {}


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	own = "black"
	win_required = false
	var before := immutable(s)
	var child := transition(s,_find(s,"d3a6"))
	var taken := transition(child,_find(child,"b6a6"))
	var c := taken.pending_choice
	var b7 := Vector2i(1,1)
	if not _require(c!=null and c.kind==&"raise_dead" and taken.piece_by_id(c.piece_id).color=="white" and
			b7 in c.options,"invalid summon"): return {}
	var start := transition(taken,null,b7)
	if not _require(start.current_turn=="black" and start.pending_choice==null,"invalid third ply"): return {}
	var defenses := []
	for a in ClassicChessCore.legal_actions(start,start.current_turn):
		var r := attack(transition(start,a))
		r["defense"] = _move(a)
		defenses.append(r)
	_require(before==immutable(s),"changed root")
	return {"id":item.id,"defenses":defenses,"work":work,"finishes":finishes}
