extends "res://tools/dupre_combined_probe.gd"
## Both arms use the combined offline player. The only extra action considered
## is a deterministic terminal win by the actual actor at a three-ply leaf.
const Leaf := preload("res://tools/dupre_terminal_leaf.gd")
var danger := false


class DangerLadder extends PromotionLadder:
	var inspect_danger := false
	var extension := {"tested":0,"lists":0,"resolutions":0,"wins":0,"nonwins":0,
		"pending":0,"random":0,"sampled_prefix":0,"elapsed_us":0}

	func visit(s: ChessCoreState,left: int,alpha: float,beta: float,ply: int,first: String,
			on_hint: bool,siblings: Variant=null) -> Dictionary:
		if inspect_danger and left==0 and ply==3 and not s.battle_over:
			if expired(): return {}
			var start := Time.get_ticks_usec()
			var result := witness(s,ply)
			extension.elapsed_us += Time.get_ticks_usec()-start
			if expired(): return {}
			if not result.is_empty():
				nodes += 1
				leaves += 1
				return result
		return super.visit(s,left,alpha,beta,ply,first,on_hint,siblings)

	func witness(s: ChessCoreState,ply: int) -> Dictionary:
		extension.tested += 1
		if s.random_states!=initial_streams:
			extension.sampled_prefix += 1
			return {}
		var king := Leaf.threatened_king(s)
		if king==null or expired(): return {}
		extension.lists += 1
		for a in ClassicChessCore.legal_actions(s,s.current_turn):
			if expired(): return {}
			if not Leaf.candidate(s,a,king): continue
			if work_limit>=0 and resolutions>=work_limit:
				stop = "work"
				return {}
			resolutions += 1
			extension.resolutions += 1
			# Never answer a prompt or accept a single random scenario here.
			# Earlier policy choices remain conditional in the parent search.
			var step := ClassicChessCore.resolve_action(s,a,false)
			if after_step.is_valid(): after_step.call(self,step)
			if expired(): return {}
			if step.status==ChessCoreStepResult.Status.PENDING_CHOICE:
				extension.pending += 1
				continue
			if step.status!=ChessCoreStepResult.Status.COMPLETED or step.state==null:
				stop = "invalid_resolution"
				return {}
			var end := step.state
			if end.random_states!=s.random_states:
				extension.random += 1
				continue
			if end.battle_over and end.battle_result==s.current_turn:
				extension.wins += 1
				return {"value":score(end,ply+1),"line":[wire(B.describe(a))]}
			extension.nonwins += 1
		return {}

	func run(s: ChessCoreState) -> Dictionary:
		var r := super.run(s)
		r["extension"] = extension
		return r


func _new_search() -> PromotionLadder:
	var e := DangerLadder.new()
	e.depth_limit = depth
	e.replay = replay
	e.charge_all_choices = true
	e.verify_immediate = true
	e.inspect_danger = danger
	return e


func _play(item: Dictionary) -> Dictionary:
	if not _require(item.arm in ["combined","danger"] and item.depth==3,"expected three-ply trial"): return {}
	danger = item.arm=="danger"
	var request := item.duplicate()
	request.arm = "combined"
	return await super._play(request)
