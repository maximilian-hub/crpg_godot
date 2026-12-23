extends "res://tools/dupre_danger_probe.gd"
## Follow-up diagnostic only. A lethal action can improve the frontier
## value for its actor or leave it unchanged. Use that one-sided bound.
class WindowLadder extends DangerLadder:
	var skipped := 0
	var lower := -INF
	var upper := INF

	func visit(s: ChessCoreState,left: int,alpha: float,beta: float,ply: int,first: String,
			on_hint: bool,siblings: Variant=null) -> Dictionary:
		# The witness is synchronous and never visits a child.
		if left==0 and ply==3:
			lower = alpha
			upper = beta
		return super.visit(s,left,alpha,beta,ply,first,on_hint,siblings)

	func witness(s: ChessCoreState,ply: int) -> Dictionary:
		var began := Time.get_ticks_usec()
		var v := score(s,ply)
		eval_us += Time.get_ticks_usec()-began
		if expired(): return {}
		var maximize := s.current_turn==perspective
		# On the wrong side of the window a win could reverse the decision.
		# Only skip when the cutoff already holds, including at equality.
		if absf(v)<1000000-ply-1 and (v>=upper if maximize else v<=lower):
			skipped += 1
		else:
			var result := super.witness(s,ply)
			if not result.is_empty(): return result
		return {"value":v,"line":[]}

	func run(s: ChessCoreState) -> Dictionary:
		var r := super.run(s)
		r["skipped"] = skipped
		return r


func _new_search() -> PromotionLadder:
	var e := WindowLadder.new()
	e.depth_limit = depth
	e.replay = replay
	e.charge_all_choices = true
	e.verify_immediate = true
	e.inspect_danger = true
	return e
