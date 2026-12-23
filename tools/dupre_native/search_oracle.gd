extends "res://tools/dupre_native/rules.gd"
## Capture complete root tables at every depth, plus the interrupted prefix.
const Filtered := preload("res://tools/dupre_danger_window.gd")


class Observed extends Filtered.WindowLadder:
	var tables := []

	func visit(s: ChessCoreState, left: int, alpha: float, beta: float, ply: int, first: String,
			on_hint: bool, siblings: Variant=null) -> Dictionary:
		var found := super.visit(s,left,alpha,beta,ply,first,on_hint,siblings)
		if ply == 0: tables.append(root_rows)
		return found


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null: return {}
	var e := Observed.new()
	e.order = "tactical"
	e.terminal_distance = true
	e.assumptions = Backend.Assumptions.new()
	e.charge_all_choices = true
	e.verify_immediate = true
	e.inspect_danger = true
	e.depth_limit = int(item.depth)
	e.work_limit = int(item.work)
	var before := immutable(s)
	var result := e.run(s)
	_require(immutable(s)==before and result.stop in ["","work"],"invalid reference")
	result["assumptions"] = e.assumptions.summary()
	result["tables"] = e.tables
	return {"id":item.id,"search":result}
