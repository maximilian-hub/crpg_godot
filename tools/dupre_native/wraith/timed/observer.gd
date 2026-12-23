extends "res://tools/dupre_native/wraith/worker/player.gd"
## Observe the actual board commit, before any subsequent prompt or replay.
## The second CPU gets the settled board and its own clock, never a forecast.

func _turn(item: Dictionary, cpu: ChessCpuPlayer, other: ChessCpuPlayer, start: ChessCoreState) -> Dictionary:
	var row := await _decision(item.id, cpu, other, start)
	if row.is_empty() or not item.get("respond", false): return row
	var model := cpu.model
	if model.battle_over or model.current_turn != other.controlled_color: return row
	var child := ClassicChessCore.import_position(model.capture_position())
	if not _require(child.ok, "reply import"): return {}
	row.response = await _decision(item.id+"/reply", other, cpu, child.state)
	return row


func _decision(id: String, cpu: ChessCpuPlayer, other: ChessCpuPlayer, start: ChessCoreState) -> Dictionary:
	var brain := cpu.brain as DupreAiBrain
	if not _require(brain.think_budget_msec == 7000 and brain.max_reply_leaves == -1 and
			brain.max_book_moves == 0, "changed search limits"): return {}
	var stamps := []
	var capture := func(_action): stamps.append(Time.get_ticks_usec())
	cpu.model.primary_action_committed.connect(capture)
	var row := await super._turn({"id":id}, cpu, other, start)
	cpu.model.primary_action_committed.disconnect(capture)
	if row.is_empty() or not _require(stamps.size() == 1, "commit time missing"): return {}
	var job = cpu.ticket
	if not _require(job.deadline - job.began == 7000000, "changed ticket budget"): return {}
	row.commit_us = stamps[0] - row.begin_us
	row.submit_us = job.sent - row.begin_us
	row.ticket_us = job.began - row.begin_us
	row.erase("begin_us")
	return row


# Quarterly can grant a second copy of the same command. Keep every
# route in search. Only execution may use one identical representative.
func _find(s: ChessCoreState, move) -> ChessCoreAction:
	if move is String: return super._find(s,move)
	var p := s.piece_by_id(move.piece_id)
	if p == null or p.granted_movement_types.is_empty(): return super._find(s,move)
	for a in ClassicChessCore.legal_actions(s, s.current_turn):
		if a.color == move.color and Audit.matches(move, Desc.descriptor(a)): return a
	_require(false, "missing granted route")
	return null
