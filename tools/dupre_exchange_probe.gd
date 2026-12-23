extends "res://tools/dupre_horizon_probe.gd"
## One optional, bounded exchange on a square that actually changed hands.
## Stop is an evaluation option, never an action or a passed turn.


class Exchange extends Horizon:
	var parent: ChessCoreState
	var candidates := 0
	var lists_built := 0
	var captures := 0
	var counters := 0
	var declined := 0
	var window_stops := 0

	func metrics() -> Dictionary:
		var result := super.metrics()
		result["exchange"] = {"candidates":candidates, "lists":lists_built,
			"resolutions":captures, "counters":counters, "declined":declined,
			"window_stops":window_stops}
		return result

	func visit(s: ChessCoreState, left: int, alpha: float, beta: float, ply: int,
			first: String, on_hint: bool, siblings: Variant=null) -> Dictionary:
		# Depth-first search finishes every third move from this position
		# before visiting the next parent. Neither position is mutated.
		if ply == 2 and left == 1: parent = s
		var base := super.visit(s,left,alpha,beta,ply,first,on_hint,siblings)
		if ply != 3 or left != 0 or base.is_empty() or s.battle_over or not base.line.is_empty():
			return base
		if parent == null or s.last_move.is_empty(): return base
		var square: Vector2i = s.last_move.to
		var prior := parent.occupant(square)
		var now := s.occupant(square)
		if prior == null or now == null or now.color == prior.color or now.piece_id != s.last_move.piece_id:
			return base
		if s.piece_by_id(prior.piece_id) != null: return base
		return exchange(s, square, ply, 2, alpha, beta, base)

	func continuation(s: ChessCoreState, square: Vector2i, ply: int, left: int,
			alpha: float, beta: float) -> Dictionary:
		if expired(): return {}
		nodes += 1
		leaves += 1
		if not s.battle_over:
			var start := Time.get_ticks_usec()
			var win := witness(s,ply)
			var elapsed := Time.get_ticks_usec()-start
			if expired():
				abort_us += elapsed
				return {}
			if not win.is_empty():
				hit_us += elapsed
				return win
			miss_us += elapsed
		var tick := Time.get_ticks_usec()
		var base := {"value":score(s,ply),"line":[]}
		eval_us += Time.get_ticks_usec()-tick
		if expired(): return {}
		if left == 0 or s.battle_over: return base
		return exchange(s,square,ply,left,alpha,beta,base)

	func exchange(s: ChessCoreState, square: Vector2i, ply: int, left: int,
			alpha: float, beta: float, base: Dictionary) -> Dictionary:
		var victim := s.occupant(square)
		if victim == null or victim.is_king() or s.current_turn == victim.color: return base
		candidates += 1
		var maximize := s.current_turn == perspective
		var best := base
		if maximize: alpha = maxf(alpha, best.value)
		else: beta = minf(beta, best.value)
		if alpha >= beta:
			window_stops += 1
			return best
		lists_built += 1
		var tried := false
		for a in ClassicChessCore.legal_actions(s, s.current_turn):
			if expired(): return {}
			if a.kind != ChessCoreAction.Kind.MOVE or a.target != square: continue
			if work_limit >= 0 and resolutions >= work_limit:
				stop = "work"
				return {}
			var d := B.describe(a)
			captures += 1
			resolutions += 1
			if left == 1: counters += 1
			var step := B.resolve(s,d,timer,assumptions)
			if after_step.is_valid(): after_step.call(self,step)
			if step.status != ChessCoreStepResult.Status.COMPLETED or step.state == null:
				stop = "invalid_resolution"
				return {}
			if expired(): return {}
			# A hit, a changed occupant or a reaction need not be a capture.
			if step.state.piece_by_id(victim.piece_id) != null: continue
			tried = true
			var child := continuation(step.state,square,ply+1,left-1,alpha,beta)
			if child.is_empty() or expired(): return {}
			if (maximize and child.value > best.value) or (not maximize and child.value < best.value):
				best = {"value":child.value,"line":[wire(d)]+child.line}
			if maximize: alpha = maxf(alpha,best.value)
			else: beta = minf(beta,best.value)
			if alpha >= beta:
				cutoffs += 1
				break
		if tried and best.line.is_empty(): declined += 1
		return {} if expired() else best


var exchanges := false


func _play(item: Dictionary) -> Dictionary:
	exchanges = item.exchange
	return await super._play(item)


func _cpu(model: ChessBoardModel, side: String) -> ChessCpuPlayer:
	var cpu := super._cpu(model, side)
	if exchanges and side == model.current_turn and replay.is_empty():
		var engine := Exchange.new()
		engine.trace_roots = true
		engine.trace_root_lines = true
		engine.depth_limit = depth
		active.engine = engine
	return cpu
