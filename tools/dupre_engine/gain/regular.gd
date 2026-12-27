extends "res://tools/dupre_supplement.gd"
## Headless control. Measure the same CPU interval as the native worker,
## including live handoff to ChessBoardModel. Keep answer delays separate.


func _turn(item: Dictionary, cpu: ChessCpuPlayer, other: ChessCpuPlayer, start: ChessCoreState) -> Dictionary:
	var stamps := []
	var answers := []
	var board := cpu.model
	var capture := func(_action): stamps.append(Time.get_ticks_usec())
	var response := func(_kind, _choice): answers.append(Time.get_ticks_usec())
	board.primary_action_committed.connect(capture)
	board.authoritative_selection_committed.connect(response)
	var began := Time.get_ticks_usec()
	var result := await super._turn(item,cpu,other,start)
	board.primary_action_committed.disconnect(capture)
	board.authoritative_selection_committed.disconnect(response)
	if not _require(stamps.size()==1 and not result.is_empty(), "missing commitment"): return {}
	if not _require(result.played.choices.size()==answers.size(), "missing response"): return {}
	result.commit_us = stamps[0]-began
	result.answers_us = answers.map(func(t): return t-began)
	result.settled = ChessPositionCodec.to_dictionary(board.capture_position())
	return result
