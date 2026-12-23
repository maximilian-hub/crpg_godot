extends "res://tools/dupre_pair_probe.gd"
## Optional offline trial. An exact score nominates a move for a separate
## rules check. Policy-selected prompt answers cannot certify the outcome.

class WinLadder extends PairLadder:
	var verify_immediate := true
	var verification := "none"

	func stop_after_first(s: ChessCoreState, legal: Array[ChessCoreAction], found: Dictionary) -> bool:
		if not verify_immediate or not terminal_distance or found.value != 999999.0 or found.line.size() != 1:
			return false
		if perspective != s.current_turn or root_rows.size() != legal.size(): return false
		var move: Dictionary = found.line.front()
		var exact := false
		for row in root_rows:
			if row.action == move and row.bound == "exact" and row.value == found.value:
				exact = true
				break
		if not exact: return false
		for action in legal:
			if wire(B.describe(action)) != move: continue
			if expired(): return false
			if work_limit >= 0 and resolutions >= work_limit:
				stop = "work"
				return false
			resolutions += 1
			# Resolve the original legal route directly. No policy defaults,
			# further actions or undeclared work after the deadline.
			var step := ClassicChessCore.resolve_action(s,action,false)
			if after_step.is_valid(): after_step.call(self,step)
			verification = "rejected"
			if expired() or step.status != ChessCoreStepResult.Status.COMPLETED: return false
			var end := step.state
			if end == null or not end.battle_over or end.battle_result != perspective: return false
			if end.random_states != initial_streams or score(end,1) != found.value or expired(): return false
			verification = "won"
			return true
		return false

	func run(s: ChessCoreState) -> Dictionary:
		var result := super.run(s)
		if verify_immediate: result["verification"] = verification
		return result


var enabled := false


func _play(item: Dictionary) -> Dictionary:
	if not _require(item.arm in ["plain","verify"] and not item.staged, "unknown win trial"): return {}
	enabled = item.arm == "verify"
	return await super._play(item)


func _cpu(model: ChessBoardModel, side: String) -> ChessCpuPlayer:
	var cpu := super._cpu(model,side)
	if enabled and side == model.current_turn and replay.is_empty():
		var engine := WinLadder.new()
		engine.depth_limit = depth
		active.engine = engine
	return cpu
