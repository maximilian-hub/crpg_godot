extends "res://tools/dupre_engine/proofs/proof.gd"
## The referee also records where the winner must start a new search.
## Track the ordinal of the chosen defense for replay by the real CPU.
var restarts := []
var _study_parent := -1
var by_reply := {}
var _study_counts := []
var _study_path := []
var _study_line := false


func visit(s: ChessCoreState,remaining: int,ply: int,commands: int) -> bool:
	if _study_line:
		if s.pending_choice != null or commands!=ply: return reject("unexpected choice")
		if ply>0:
			_study_path.resize(ply)
			_study_path[ply-1] = _study_counts[ply-1]
			_study_counts[ply-1] += 1
		if s.battle_over:
			if ply<3 or (ply%2)!=1: return reject("unexpected end of demonstration")
			var moves := []
			for i in range(1,ply,2): moves.append(_study_path[i])
			var key := str(moves[0])
			if not by_reply.has(key) or moves.size()>by_reply[key].size():
				by_reply[key] = moves
		else:
			if (s.current_turn==side)!=(ply%2==0): return reject("unexpected actor")
			_study_counts.resize(ply+1)
			_study_counts[ply] = 0
	if s.battle_over or s.pending_choice!=null or s.current_turn!=side:
		return super.visit(s,remaining,ply,commands)
	var before := _study_parent
	var id := restarts.size()
	restarts.append({"parent":_study_parent,"first":cursor,"ply":ply,"position":_position(s)})
	_study_parent = id
	var ok := super.visit(s,remaining,ply,commands)
	_study_parent = before
	restarts[id].last = cursor
	return ok


func _grade(item: Dictionary) -> Dictionary:
	_study_parent = -1
	restarts = []
	_study_counts = []
	_study_path = []
	by_reply = {}
	_study_line = item.get("exercise",false)
	var result := super._grade(item)
	if result.get("error","missing result")=="":
		result.restarts = restarts
		result.examples = by_reply
	return result
