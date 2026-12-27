extends "res://tools/dupre_engine/proofs/proof.gd"
## A branch includes the selected attack and the actual defenses in the game's
## own order. A Cannon shot may leave the last piece movement unchanged.
var _path := []
var _visits := []
var _actions := []
var _replies := {}


func visit(s: ChessCoreState,remaining: int,ply: int,commands: int) -> bool:
	if commands != ply or s.pending_choice != null: return reject("unexpected choice")
	if ply > 0:
		var choices: Array = _actions[ply-1]
		var slot: int = _visits[ply-1]
		if slot<0 or slot>=choices.size(): return reject("bad branch")
		_path.resize(ply)
		_path[ply-1] = _move(choices[slot])
		_visits[ply-1] += 1
	if s.battle_over:
		if ply<2: return reject("game ended before defense")
		var reply: String = _path[1]
		if not _replies.has(reply):
			_replies[reply] = {"leaves":0,"line":[]}
		var item: Dictionary = _replies[reply]
		item.leaves += 1
		if ply>item.line.size(): item.line = _path.duplicate()
	elif cursor<tokens.size():
		_actions.resize(ply+1)
		_actions[ply] = ClassicChessCore.legal_actions(s,s.current_turn)
		_visits.resize(ply+1)
		_visits[ply] = maxi(0,int(tokens[cursor])-1)
	return super.visit(s,remaining,ply,commands)


func _grade(item: Dictionary) -> Dictionary:
	_path = []
	_visits = []
	_actions = []
	_replies = {}
	var row := super._grade(item)
	if row.get("error","missing")=="": row.examples = _replies
	_actions.clear()
	return row
