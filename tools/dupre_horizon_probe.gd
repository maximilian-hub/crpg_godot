extends "res://tools/dupre_pair_probe.gd"
## A common three-ply search, differing only in the treatment of its frontier.
const Leaf := preload("res://tools/dupre_terminal_leaf.gd")


class Horizon extends Leaf:
	func run(s: ChessCoreState) -> Dictionary:
		var r := super.run(s)
		r["extension"] = metrics()
		return PairLadder.handoff(r, root_rows, assumptions.sampled_steps > 0)


var arm: String


func _play(item: Dictionary) -> Dictionary:
	arm = item.arm
	if not _require(arm in ["plain", "kill"] and item.depth == 3 and not item.staged, "unknown horizon"):
		return {}
	return await super._play(item)


func _cpu(model: ChessBoardModel, side: String) -> ChessCpuPlayer:
	var cpu := super._cpu(model, side)
	if side == model.current_turn and replay.is_empty():
		var engine := Horizon.new()
		engine.enabled = arm == "kill"
		engine.trace_roots = true
		engine.trace_root_lines = true
		engine.depth_limit = depth
		active.engine = engine
	return cpu
