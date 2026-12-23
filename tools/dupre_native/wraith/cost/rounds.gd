extends "res://tools/dupre_native/wraith/worker/player.gd"
## Keep one live board, controller and brain for the entire pursuit. Force
## only the opponent's quiet king move. Never pass a defense to the CPU.

func _turn(item: Dictionary, cpu: ChessCpuPlayer, other: ChessCpuPlayer, start: ChessCoreState) -> Dictionary:
	if not item.has("rounds"): return await super._turn(item,cpu,other,start)
	var board := cpu.model
	var state := start
	var turns := []
	var rank := "8" if cpu.controlled_color=="white" else "1"
	for i in int(item.rounds):
		if not _require(board.current_turn==cpu.controlled_color and board.is_settled(),"wrong defender"): return {}
		var row := await super._turn({"id":label+"/"+str(i)},cpu,other,state)
		if row.is_empty(): return {}
		turns.append(row)
		if board.battle_over: break
		if not _require(board.current_turn==other.controlled_color,"wrong attacker"): return {}
		var reply := "e"+rank+"d"+rank if i%2==0 else "d"+rank+"e"+rank
		var current := _decode(row.settled)
		var a := _find(current,reply)
		if a==null: return {}
		var piece: ModelPiece = board.board[a.from.x][a.from.y]
		var accepted := await board.submit_move(piece,a.target)
		if not _require(accepted and board.is_settled(),"failed reply"): return {}
		state = _transition(current,reply,[],[])
		if state==null or not _require(_position(state)==ChessPositionCodec.to_dictionary(board.capture_position()),
				"live reply differs from core"): return {}
		row.reply = reply
		row.after = _position(state)
		if board.battle_over: break
	return {"id":label,"turns":turns}
