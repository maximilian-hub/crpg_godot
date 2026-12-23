extends "res://tools/dupre_native/search_oracle.gd"
## Untimed. Use the original three-ply player verbatim, then ask the same
## witness question at each subsequent iteration's frontier.
class Deeper extends Observed:
	func visit(s: ChessCoreState, left: int, alpha: float, beta: float, ply: int, first: String,
			on_hint: bool, siblings: Variant=null) -> Dictionary:
		if inspect_danger and left==0 and ply>3 and not s.battle_over:
			if expired(): return {}
			lower = alpha
			upper = beta
			var leaf := witness(s,ply)
			if expired(): return {}
			nodes += 1
			leaves += 1
			return leaf
		return super.visit(s,left,alpha,beta,ply,first,on_hint,siblings)


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s==null: return {}
	for entity in s.autonomous_entities:
		entity.custom_state.landing_turn = int(entity.custom_state.landing_turn)
	var e := Deeper.new()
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
