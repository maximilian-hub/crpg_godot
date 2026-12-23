extends "res://tools/dupre_supplement.gd"
## Offline only. Enter through the real player and execute its choice, including
## live prompts. Only the public snapshot enters the synchronous search.
const Ladder := preload("res://tools/dupre_depth_ladder.gd")
const Backend := preload("res://scripts/ai/dupre_classic_core_backend.gd")


class Challenger extends DupreAiBrain:
	var engine := Ladder.new()
	var engine_factory: Callable
	var snapshot: ChessCoreState
	var measurement := {}
	var start_us := 0

	func trace(phase: StringName) -> void:
		if phase == &"clear_thought": start_us = Time.get_ticks_usec()

	func choose_plan(actions: Array[ChessPrimaryAction]) -> ChessAiPlan:
		# Preserve the brain's game history while isolating per-search state.
		if engine_factory.is_valid(): engine = engine_factory.call()
		_begin_profile(actions.size())
		_begin_book_profile()
		var public_root := _search_position()
		if not public_root.fool_captures.is_empty() or actions.is_empty() or start_us == 0: return null
		var imported := ClassicChessCore.import_position(public_root)
		if not imported.ok: return null
		snapshot = imported.state
		engine.order = "tactical"
		engine.terminal_distance = true
		engine.assumptions = Backend.Assumptions.new()
		engine.work_limit = max_reply_leaves
		# Charge the CPU's legal generation, public snapshot and import. Round
		# the remaining budget down. Execution and witness replay are separate.
		var setup := Time.get_ticks_usec() - start_us
		if think_budget_msec >= 0:
			engine.budget_ms = maxi(0, think_budget_msec - ceili(setup / 1000.0))
		measurement = engine.run(snapshot)
		if engine.trace_roots:
			measurement["root_visits"] = engine.root_visits
			measurement["royal_hints"] = engine.royal_hints
		if measurement.get("line", []).is_empty(): return null
		measurement["setup_us"] = setup
		measurement["legal"] = actions.size()
		measurement["assumptions"] = engine.assumptions.summary()
		var action: ChessPrimaryAction
		for candidate in actions:
			if Audit.matches(measurement.line[0], ChessActionCodec.describe(candidate)):
				if action != null: return null
				action = candidate
		if action == null: return null
		last_profile["selected_status"] = measurement.status
		last_profile["simulation_backend"] = &"core"
		var plan := ChessAiPlan.new(action)
		plan.brain_id = &"dupre"
		if measurement.value != null: plan.score = measurement.value
		plan.analyzed_leaf_count = measurement.leaves
		plan.search_profile = get_last_profile()
		return plan


var active: Challenger
var depth := 0
var staged := false
var royal := false
var trace_roots := false


func _cpu(model: ChessBoardModel, side: String) -> ChessCpuPlayer:
	var cpu := super._cpu(model, side)
	if side == model.current_turn:
		active = Challenger.new(cpu)
		active.engine.depth_limit = depth
		active.engine.sibling_first = staged
		active.engine.royal_first = royal
		active.engine.trace_roots = trace_roots
		cpu.brain = active
		cpu.decision_trace = active.trace
	return cpu


# Reconstruct each predicted decision and its exact policy choices outside the
# clock. Even the incomplete-search fallback has to be a legal native route.
func _forecast(moves: Array, score) -> Array:
	var s := active.snapshot
	var line := []
	for action in moves:
		var move: Dictionary = action.duplicate()
		var promotion := StringName(move.get("promotion",""))
		move.erase("promotion")
		move["color"] = s.current_turn
		var a := _find(s, move)
		if a == null: return []
		var step := ClassicChessCore.resolve_action(s, a, false)
		var picks := []
		while step.status == PENDING:
			var choice := step.choice
			var owner := step.state.piece_by_id(choice.piece_id).color
			var opt = Backend.policy_option(step.state, choice)
			if promotion != &"":
				if not _require(choice.kind==&"promotion" and choice.piece_id==a.piece_id and
						owner==a.color and promotion in choice.options,"wrong promotion choice"): return []
				opt = promotion
				promotion = &""
			if not _require(opt != null, "unsupported choice"): return []
			picks.append({"kind":choice.kind, "option":_wire(opt), "owner":owner})
			step = ClassicChessCore.resolve_choice(step.state, opt, false)
		if not _require(step.status == OK_STEP and promotion==&"", "illegal forecast"): return []
		move["choices"] = picks
		move["winner"] = step.state.battle_result
		move["next"] = step.state.current_turn
		move["sampled"] = s.random_states != step.state.random_states
		line.append(move)
		s = step.state
	if score != null: _require(active.engine.score(s, line.size()) == score, "forecast score mismatch")
	return line


func _play(item: Dictionary) -> Dictionary:
	depth = int(item.depth)
	staged = item.staged
	royal = item.get("royal",false)
	trace_roots = item.get("trace_roots",false)
	var result := await super._play(item)
	active = null
	return result


func _turn(item: Dictionary, cpu: ChessCpuPlayer, other: ChessCpuPlayer, start: ChessCoreState) -> Dictionary:
	var result := await super._turn(item,cpu,other,start)
	if result.is_empty(): return {}
	var m := active.measurement
	_require(m.stop in ["", "clock", "work"], "invalid search " + m.stop)
	_require(m.depth == 0 or m.root_rows.size() == m.legal, "different primary counts")
	for it in m.iterations:
		it.line = _forecast(it.line, it.score)
		it["ready_us"] = it.elapsed_us + m.setup_us
	for visit in m.get("root_visits", []):
		if visit.has("line"): visit.line = _forecast(visit.line, visit.value)
	m.line = _forecast(m.line, m.value)
	var prediction: Dictionary = m.line[0].duplicate()
	var sampled: bool = prediction.sampled
	prediction.erase("sampled")
	m["execution_matches"] = prediction == result.played
	_require(sampled or m.execution_matches, "policy and CPU diverged")
	return {"id":result.id, "played":result.played, "elapsed_us":result.elapsed_us, "search":m}
