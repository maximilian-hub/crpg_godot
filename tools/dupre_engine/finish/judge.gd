extends "res://tools/dupre_native/wraith/play/oracle.gd"
## Enumerate every reply and every unconditionally winning continuation without
## using the engine's threat screen, score, response policy or chosen defense.

func _command(a: ChessCoreAction) -> Dictionary:
	return plain(Desc.descriptor(a))


func _result(s: ChessCoreState, actor: String) -> String:
	if s.pending_choice: return "pending"
	if s.battle_over: return s.battle_result
	return "normal" if actor==s.current_turn else "retained"


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s==null or not _require(normalize_cargo(s),"cargo"): return {}
	var before := immutable(s)
	var actor := s.current_turn
	var move = item.move
	if move is Dictionary: move.color = actor
	var a := _find(s,move)
	if a==null: return {}
	work = 0
	var initial := resolve(s,a)
	if initial==null: return {}
	var first := initial.state
	var rows := []
	var status := _result(first,"white" if actor=="black" else "black")
	if status=="normal":
		for defense in ClassicChessCore.legal_actions(first,first.current_turn):
			var t := resolve(first,defense)
			if t==null: return {}
			var reply := {"reply":_command(defense),"result":_result(t.state,actor),"wins":[]}
			if reply.result=="normal":
				for finish in ClassicChessCore.legal_actions(t.state,actor):
					var f := resolve(t.state,finish)
					if f==null: return {}
					if _result(f.state,actor)==actor:
						reply.wins.append(_command(finish))
			rows.append(reply)
	_require(before==immutable(s),"root changed")
	return {"id":label,"actor":actor,"first":_command(a),"status":status,"replies":rows,"work":work}
