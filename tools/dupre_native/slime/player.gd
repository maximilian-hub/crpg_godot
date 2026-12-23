extends "res://tools/dupre_native/worker/player.gd"
const SlimeCpu := preload("res://tools/dupre_native/slime/cpu.gd")


func _new_cpu() -> ChessCpuPlayer:
	return SlimeCpu.new()


func _decode(data: Dictionary) -> ChessCoreState:
	var s := super._decode(data)
	if s == null: return null
	var rules := preload("res://tools/dupre_native/slime/oracle.gd")
	if not _require(rules.normalize_cargo(s), "invalid cargo"): return null
	return s
