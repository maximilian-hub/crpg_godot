extends RefCounted
## Offline only. One settled losing reply refutes a root; safety requires
## every legal opposing reply to settle. A forced pass isn't an enemy turn.
const Backend := preload("res://scripts/ai/dupre_classic_core_backend.gd")

static func descriptor(a: ChessCoreAction) -> Dictionary:
	return {"piece_id":a.piece_id, "kind":a.kind, "from":[a.from.x,a.from.y],
		"target":[a.target.x,a.target.y], "path":a.path.map(func(s): return [s.x,s.y])}

static func audit(position: ChessPosition) -> Dictionary:
	var initial := ClassicChessCore.import_position(position)
	if not initial.ok: return {"error":initial.get("error","import failed")}
	var state: ChessCoreState = initial.state
	var side := state.current_turn
	var enemy := "white" if side == "black" else "black"
	var rows := []
	for a in ClassicChessCore.legal_actions(state, side):
		var row := {"action":descriptor(a),"status":"unknown","witness":{},"total":0,"settled":0,"failed":0}
		rows.append(row)
		var root := Backend.resolve(state, Backend.describe(a))
		if root.status != ChessCoreStepResult.Status.COMPLETED:
			row.failed += 1
			continue
		if root.state.battle_over:
			if root.state.battle_result == enemy: row.status = "lost"
			elif root.state.battle_result == side: row.status = "won"
			elif root.state.battle_result == "draw": row.status = "draw"
			continue
		if root.state.current_turn == side:
			row.status = "extra_turn"
			continue
		if root.state.current_turn != enemy: continue
		var replies := ClassicChessCore.legal_actions(root.state, enemy)
		row.total = replies.size()
		for reply in replies:
			var result := Backend.resolve(root.state, Backend.describe(reply))
			if result.status != ChessCoreStepResult.Status.COMPLETED:
				row.failed += 1
				continue
			row.settled += 1
			if result.state.battle_over and result.state.battle_result == enemy:
				row.status = "lost"
				row.witness = descriptor(reply)
				break
		if row.status == "unknown" and row.total > 0 and row.failed == 0 and row.settled == row.total:
			row.status = "survives"
	return {"roots":rows}
