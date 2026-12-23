extends "res://tools/dupre_native/depth/proof.gd"
## Rebuild each primary decision from the complete legal list. Use the
## pawn's own explicit promotion only when it was the moving piece.
const CargoValue := preload("res://tools/dupre_native/cargo/material.gd")


func _primary(s: ChessCoreState, move: Dictionary) -> ChessCoreState:
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		if not Audit.matches(move,Desc.descriptor(a)): continue
		var next := transition(s,a)
		if next == null: return null
		if move.has("promotion"):
			var c := next.pending_choice
			if not _require(c != null and c.kind == &"promotion" and c.piece_id == a.piece_id,
					"unrelated promotion"): return null
			next = transition(next,null,StringName(move.promotion))
		return next
	_require(false,"missing primary")
	return null


func _settle(s: ChessCoreState, picks: Array) -> ChessCoreState:
	while s.pending_choice != null:
		var choice := s.pending_choice
		var answer = Backend.policy_option(s,choice)
		if not _require(answer in choice.options,"illegal assumed choice"): return null
		picks.append([s.piece_by_id(choice.piece_id).color,String(choice.kind),_wire(answer)])
		s = transition(s,null,answer)
		if s == null: return null
	return s


func _grade(item: Dictionary) -> Dictionary:
	var start := _decode(item.position)
	if start == null: return {}
	var before := immutable(start)
	own = start.current_turn
	work = 0
	prompts = 0
	win_required = false
	var e := Ladder.new()
	e.perspective = own
	e.terminal_distance = true
	var roots := []
	if item.get("roots",false):
		for a in ClassicChessCore.legal_actions(start,own):
			var child := transition(start,a)
			if child == null: return {}
			var move := Ladder.wire(Backend.describe(a))
			var c := child.pending_choice
			if c != null and c.kind == &"promotion" and c.piece_id == a.piece_id:
				for pick in c.options:
					roots.append({"move":move.merged({"promotion":String(pick)}),
						"safe":proves(transition(child,null,pick),1)})
			else:
				# Slime may have released the OTHER player's pawn. Follow
				# actual prompt ownership even when the first prompt promotes.
				roots.append({"move":move,"safe":proves(child,1)})
	var lines := {}
	for entry in item.lines:
		var s := start
		var picks := []
		var ply := 0
		var first := {}
		for move in entry.moves:
			s = _primary(s,move)
			if s == null: return {}
			s = _settle(s,picks)
			if s == null: return {}
			ply += 1
			if ply == 1 and item.get("roots",false):
				first = {"position":_position(s),"picks":picks.duplicate(true),"safe":proves(s,1)}
		var base := int(e.score(s,ply))
		var delta := CargoValue.stored(s,own)
		if entry.value != null:
			_require(base + (delta if entry.trial else 0) == entry.value,"line score "+entry.label)
		lines[entry.label] = {"base":base,"delta":delta,"first":first,"choices":picks,"winner":s.battle_result}
	_require(immutable(start)==before,"probe changed input")
	return {"id":item.id,"lines":lines,"roots":roots,"work":work,"prompts":prompts}
