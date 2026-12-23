extends "res://tools/dupre_native/rules.gd"
## Untimed differential checks. Observe the real three-ply reference without
## changing its ordering, score, cutoff decisions or choice policy.
const Filtered := preload("res://tools/dupre_danger_window.gd")


class Samples extends Filtered.WindowLadder:
	var samples := []
	var seen := {}
	var visits := [0,0,0,0]

	func remember(s: ChessCoreState, ply: int) -> void:
		var key := Census.state_bytes(s)
		if seen.has(key): return
		seen[key] = true
		samples.append([s.copy(),ply])

	func visit(s: ChessCoreState, left: int, alpha: float, beta: float, ply: int, first: String,
			on_hint: bool, siblings: Variant=null) -> Dictionary:
		if ply>0 and not s.battle_over:
			visits[ply] += 1
			if visits[ply]<=3 or visits[ply]%97==0: remember(s,ply)
		return super.visit(s,left,alpha,beta,ply,first,on_hint,siblings)

	func choose(s: ChessCoreState, option) -> ChessCoreStepResult:
		remember(s,-1)
		return super.choose(s,option)


func probe(s: ChessCoreState, ply: int, actions: Array) -> Dictionary:
	var before := immutable(s)
	var state := inspect_state(s)
	state.erase("legal")
	var steps := []
	for a in actions:
		if s.pending_choice!=null: steps.append(expand(s,null,a))
		else: steps.append(expand(s,a))
	_require(immutable(s)==before,"mutated sampled parent")
	return {"state":state,"ply":ply,"steps":steps}


func selection(s: ChessCoreState, index: int) -> Array:
	if s.pending_choice!=null: return s.pending_choice.options.duplicate()
	var actions := ClassicChessCore.legal_actions(s,s.current_turn)
	if actions.is_empty(): return []
	# One legal reply plus the first available capture and ability.
	var chosen := [actions[index%actions.size()]]
	var capture := false
	var ability := false
	for a in actions:
		if a.kind==ChessCoreAction.Kind.ACTIVE_ABILITY:
			if ability: continue
			ability = true
		elif s.occupant(a.target)!=null and not capture: capture = true
		else: continue
		if a not in chosen: chosen.append(a)
	return chosen


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s==null: return {}
	if item.has("sample_index"):
		var selected := selection(s,int(item.sample_index))
		return {"id":item.id,"samples":[] if selected.is_empty() else [probe(s,0,selected)]}
	if item.has("moves"):
		# JSON numbers in an untyped custom dictionary decode as floats.
		# Author these synthetic hazards with the integer used at launch.
		for entity in s.autonomous_entities:
			var turn = entity.custom_state.landing_turn
			if not _require(int(turn)==turn and turn>0,"invalid authored landing turn"): return {}
			entity.custom_state.landing_turn = int(turn)
		var commands := []
		for m in item.moves:
			var a := _find(s,m)
			if a==null: return {}
			commands.append(a)
		return {"id":item.id,"samples":[probe(s,0,commands)]}
	var e := Samples.new()
	e.order = "tactical"
	e.terminal_distance = true
	e.assumptions = Backend.Assumptions.new()
	e.charge_all_choices = true
	e.verify_immediate = true
	e.inspect_danger = true
	var before := immutable(s)
	var result := e.run(s)
	_require(immutable(s)==before and result.stop=="" and result.depth==3,"incomplete search")
	var samples := []
	for pair in e.samples:
		var parent: ChessCoreState = pair[0]
		var chosen := selection(parent,samples.size())
		if not _require(not chosen.is_empty(),"no settled decision"): return {}
		samples.append(probe(parent,pair[1],chosen))
	return {"id":item.id,"samples":samples,"visits":e.visits,"value":result.value,
		"work":result.resolutions,"depth":result.depth,"line":result.line}
