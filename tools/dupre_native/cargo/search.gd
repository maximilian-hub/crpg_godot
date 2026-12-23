extends "res://tools/dupre_native/depth/oracle.gd"
## Compare the full search trace at the same command limit on both builds.
class CountStored extends Deeper:
	const CargoValue := preload("res://tools/dupre_native/cargo/material.gd")
	func score(s: ChessCoreState, ply := 0) -> float:
		return super.score(s,ply) + CargoValue.stored(s,perspective)


func _grade(item: Dictionary) -> Dictionary:
	if not item.trial: return super._grade(item)
	var s := _decode(item.position)
	if s == null: return {}
	var e := CountStored.new()
	e.order = "tactical"
	e.terminal_distance = true
	e.assumptions = Backend.Assumptions.new()
	e.charge_all_choices = true
	e.verify_immediate = true
	e.inspect_danger = item.witness
	e.depth_limit = int(item.depth)
	e.work_limit = int(item.work)
	e.exact_roots = item.get("exact",false)
	var before := immutable(s)
	var result := e.run(s)
	_require(immutable(s)==before and result.stop in ["","work"],"invalid reference")
	result["assumptions"] = e.assumptions.summary()
	result["tables"] = e.tables
	return {"id":item.id,"search":result}
