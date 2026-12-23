extends "res://tools/dupre_native/worker/player.gd"
const Guarded := preload("res://tools/dupre_native/handoff/cpu.gd")
const SlimeOracle := preload("res://tools/dupre_native/slime/oracle.gd")


func _new_cpu() -> ChessCpuPlayer:
	# Replaying a prior move for the paired comparison has no worker ticket.
	return Guarded.new() if background and replay.is_empty() else super._new_cpu()


func _decode(data: Dictionary) -> ChessCoreState:
	var s := super._decode(data)
	if s == null or not _require(SlimeOracle.normalize_cargo(s),"invalid cargo"): return null
	return s
