extends "res://tools/dupre_engine/proofs/proof.gd"
## Extract one longest line from a verified Classic strategy. The opponent
## can choose differently. Keep the entire proof alongside the illustration.
var states: Array[ChessCoreState] = []
var study_line: Array = []
var route_counts := {}


func visit(s: ChessCoreState, remaining: int, ply: int, commands: int) -> bool:
	if s.pending_choice != null or commands != ply: return reject("unexpected prompt in study")
	states.resize(ply + 1)
	states[ply] = s
	if s.battle_over and ply > study_line.size():
		study_line.clear()
		for i in range(ply):
			var prev := states[i]
			var next := states[i+1]
			var last := next.last_move
			var choices := ClassicChessCore.legal_actions(prev,prev.current_turn)
			var matches := choices.filter(func(a): return a.from == last["from"] and a.target == last["to"])
			if matches.size() != 1: return reject("ambiguous last move")
			var a: ChessCoreAction = matches[0]
			var played := plain(Desc.descriptor(a)) as Dictionary
			played.color = prev.current_turn
			played.piece_type = String(prev.piece_by_id(a.piece_id).type_id)
			study_line.append({"move":_move(a),"action":played,"options":choices.size(),"next":_position(next)})
	if s.battle_over and ply >= 2:
		var last := states[2].last_move
		var key := _square(last["from"]) + _square(last["to"])
		if not route_counts.has(key): route_counts[key] = {"leaves":0,"latest":0}
		route_counts[key].leaves += 1
		route_counts[key].latest = maxi(route_counts[key].latest,ply)
	return super.visit(s,remaining,ply,commands)


func _grade(item: Dictionary) -> Dictionary:
	states = []
	study_line = []
	route_counts = {}
	var result := super._grade(item)
	if result.get("error","unknown") != "": return result
	if not _require(result.summary.latest == study_line.size(),"incomplete line"): return {}
	result.line = study_line
	result.responses = route_counts
	states.clear()
	return result
