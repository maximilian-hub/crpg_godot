extends "res://tools/dupre_native/handoff/player.gd"
## Retain the actual public board for a fresh decision after a delayed hit.
func _turn(item: Dictionary, cpu: ChessCpuPlayer, other: ChessCpuPlayer, start: ChessCoreState) -> Dictionary:
	var result := await super._turn(item, cpu, other, start)
	if result.is_empty(): return {}
	result["settled"] = ChessPositionCodec.to_dictionary(cpu.model.capture_position())
	return result
