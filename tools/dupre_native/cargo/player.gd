extends "res://tools/dupre_native/slime/player.gd"
## The native library makes the decision. When the CPU harness replays the
## resulting forecast it must use the trial's endpoint score for comparison.
class CountStored extends Deep:
	const CargoValue := preload("res://tools/dupre_native/cargo/material.gd")
	func score(s: ChessCoreState, ply := 0) -> float:
		return super.score(s,ply) + CargoValue.stored(s,perspective)


func _new_search() -> PromotionLadder:
	if not replay.is_empty(): return super._new_search()
	var e := CountStored.new()
	e.depth_limit = depth
	e.enabled = witness
	engines.append(e)
	return e
