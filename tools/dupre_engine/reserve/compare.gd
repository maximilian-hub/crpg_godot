extends "player.gd"
## Feed both emergency selectors the same authoritative action list. The old
## ticket is reconstructed from the five-ply controller by the Python harness.
const Previous := preload("previous.gd")


func _turn(item: Dictionary, cpu: ChessCpuPlayer, _other: ChessCpuPlayer, _start: ChessCoreState) -> Dictionary:
	var board := cpu.model
	var before := board.position_revision
	var actions := board.get_legal_primary_actions(cpu.controlled_color)
	var old := Previous.new(cpu)._reserve(actions)
	var thought = await cpu.think()
	if not _require(thought and thought.brain_id==&"emergency" and cpu.ticket.calls==0 and
			cpu.ticket.forecast.is_empty() and cpu.ticket.reason=="deadline", "deadline fallback"): return {}
	_require(before==board.position_revision and cpu.ticket.lookup(old)!=null and
			cpu.ticket.lookup(cpu.ticket.selected)!=null, "invalid selection")
	return {"id":item.id,"before":old,"after":cpu.ticket.selected}
