extends "res://tools/dupre_native/wraith/timed/observer.gd"
## Follow up on a forced pass with a fresh search on the same live board.
## Never inject moves from the first forecast.

func _turn(item: Dictionary, cpu: ChessCpuPlayer, other: ChessCpuPlayer, start: ChessCoreState) -> Dictionary:
	var turns := []
	var state := start
	var board := cpu.model
	for i in 5:
		if board.battle_over or board.current_turn != cpu.controlled_color: break
		var row := await _decision(item.id+"/"+str(i),cpu,other,state)
		if row.is_empty(): return {}
		turns.append(row)
		if board.battle_over or board.current_turn != cpu.controlled_color: break
		state = _decode(row.settled)
		if state == null: return {}
	return {"id":item.id,"turns":turns}
