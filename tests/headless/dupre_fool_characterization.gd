extends Node
## Small, deterministic positions with no policy-resolved choices. The reference
## enumerates complete routes directly from the rules, independently of Dupré's
## scheduling, cutoffs, candidate records and simulation adapter.
var failures: Array[String] = []
var checks := 0


class RejectionBrain extends DupreAiBrain:
	var reject_root := false
	var reject_all := false

	func _describe_action(action: ChessPrimaryAction) -> Dictionary:
		var d := super._describe_action(action)
		if reject_all or (reject_root and action.target == Vector2i(4,1)): d.piece_id = "missing_piece"
		return d

	func _evaluate_core_record_reply(record: Dictionary, reply: Dictionary) -> Dictionary:
		if not reject_root and last_profile.work_units_started == 2:
			reply = reply.duplicate()
			reply.piece_id = "missing_piece"
		return await super._evaluate_core_record_reply(record, reply)


func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok: failures.append(label)


func _board(turn: String, tally: Dictionary, units: Array) -> ChessPosition:
	var pos := ChessPosition.new()
	pos.current_turn = turn
	pos.fool_captures = tally
	for unit in units:
		ChessPositionPresets._add(pos, unit[0], unit[1], Vector2i(unit[2], unit[3]))
		pos.pieces.back().has_moved = true
	return pos


func _trap() -> ChessPosition:
	# d3-d4 forces the last crowned checker from c5 over d4 to e3.
	# White's already airborne mortar lands on e3 at the next turn entry.
	var pos := _board("white", {"black":0}, [
		["cannon_king","white",1,7], ["pawn","white",5,3], ["checker","black",3,2]])
	pos.pieces[0].current_cooldown = 2
	pos.pieces[2].custom_state["crowned"] = true
	pos.global_turn_number = 8
	var shell := ChessAutonomousEntityState.new()
	shell.entity_id = "entity_90"
	shell.type_id = &"arc_mortar"
	shell.coordinate = Vector2i(5,4)
	shell.owner_color = "white"
	shell.custom_state["landing_turn"] = 9
	pos.autonomous_entities.append(shell)
	return pos


func _mixed() -> ChessPosition:
	return _board("white", {"white":0}, [["checker","white",5,2], ["classic_king","black",0,7]])


func _mirror() -> ChessPosition:
	return _board("black", {"white":0,"black":0}, [["checker","white",5,2], ["checker","black",1,4]])


func _cpu(pos: ChessPosition) -> ChessCpuPlayer:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	add_child(model)
	check(model.load_position(pos), "load Fool board")
	var cpu := ChessCpuPlayer.new()
	cpu.model = model
	add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, pos.current_turn)
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	cpu.set_random_seed(90210)
	var brain := cpu.brain as DupreAiBrain
	brain.think_budget_msec = -1
	brain.max_reply_leaves = -1
	return cpu


func _close(cpu: ChessCpuPlayer) -> void:
	var model := cpu.model
	cpu.free()
	model.free()


func _key(a: ChessCoreAction) -> String:
	return str([a.kind, [a.from.x,a.from.y], [a.target.x,a.target.y], a.path.map(func(q): return [q.x,q.y])])


func _reference(cpu: ChessCpuPlayer) -> Dictionary:
	var brain := cpu.brain as DupreAiBrain
	var state := ClassicChessCore.import_position(cpu.model.capture_position()).state as ChessCoreState
	var side := state.current_turn
	var rows := {}
	for action in ClassicChessCore.legal_actions(state, side):
		var step := ClassicChessCore.resolve_action(state, action, false)
		check(step.status == ChessCoreStepResult.Status.COMPLETED, "reference root settles")
		var child := step.state
		var before := brain._fool_position_score(child, side)
		var values: Array[float] = []
		if not child.battle_over:
			for reply in ClassicChessCore.legal_actions(child, child.current_turn):
				var leaf := ClassicChessCore.resolve_action(child, reply, false)
				check(leaf.status == ChessCoreStepResult.Status.COMPLETED, "reference reply settles")
				values.append(brain._fool_position_score(leaf.state, side))
			check(not values.is_empty(), "reference forced pass settled")
		var value := before if child.battle_over else float(values.max() if child.current_turn == side else values.min())
		rows[_key(action)] = {"before":before, "value":value, "count":values.size(), "actor":child.current_turn}
	return rows


func _branch() -> ChessPosition:
	return _board("white", {"white":1}, [["checker","white",5,2], ["classic_king","black",0,7],
		["bone_pawn","black",4,1], ["bone_pawn","black",4,3], ["bone_pawn","black",2,1], ["bone_pawn","black",2,3]])


func _retained() -> ChessPosition:
	var pos := _mixed()
	pos.pieces[1].coordinate = Vector2i(3,4)
	pos.pieces[1].stunned = true
	pos.pieces[1].stun_timer = 2
	return pos


func _partial(king_file := 0) -> ChessPosition:
	# Only c3 can move. Ka5 can take b4. Ke5 can take d4 instead.
	var pos := _board("white", {"white":0}, [["checker","white",5,2],
		["checker","white",6,7], ["classic_king","black",3,king_file]])
	pos.pieces[1].stunned = true
	pos.pieces[1].stun_timer = 3
	return pos


func _positions() -> Dictionary:
	var crown := _board("white", {"white":0}, [["checker","white",2,1], ["classic_king","black",0,7],
		["pawn","black",1,2], ["pawn","black",1,4]])
	var hit := _board("white", {"white":2}, [["checker","white",5,2], ["classic_king","black",4,3]])
	hit.pieces[1].max_hp = 2
	hit.pieces[1].current_hp = 2
	var blocked := _board("white", {"white":2,"black":0}, [["checker","white",5,2],
		["checker","black",4,3], ["checker","black",6,7], ["checker","white",7,6]])
	var mobile := blocked.copy()
	mobile.pieces[2].coordinate = Vector2i(0,1)
	var elimination := _board("white", {"white":0,"black":0}, [["checker","white",5,2], ["checker","black",4,3]])
	return {"mixed":_mixed(), "mirror":_mirror(), "trap":_trap(), "retained":_retained(), "branch":_branch(),
		"partial":_partial(), "prune":_partial(4),
		"crown":crown, "surviving king":hit, "blocked":blocked, "third in mirror":mobile, "elimination":elimination}


func _compare(name: String, pos: ChessPosition) -> void:
	var cpu := _cpu(pos)
	var before := ChessPositionCodec.to_json(cpu.model.capture_position())
	var rows := _reference(cpu)
	var best := -INF
	for row in rows.values(): best = maxf(best, row.value)
	var winners := {}
	for key in rows:
		if rows[key].value == best: winners[key] = true
	if name == "trap":
		var win: Dictionary = rows[winners.keys()[0]]
		check(winners.size() == 1 and win.count == 1 and win.before == 36.0 and best == 1000000.0,
			"the only winning move forces a reply that improves the mover's value")
	for pruning in [false,true]:
		cpu.brain.alpha_beta_enabled = pruning
		var thought = await cpu.think()
		check(thought != null, name + " produces a decision")
		if thought == null: continue
		var p: Dictionary = thought.search_profile
		var found := {}
		var covered := 0
		var selected := 0
		for c in thought.candidates:
			var a: Dictionary = c.action
			var key := str([a.kind, a.from, a.target, a.path])
			check(rows.has(key), name + " preserves route identity")
			if not rows.has(key): continue
			var row: Dictionary = rows[key]
			covered += int(c.replies_evaluated)
			if c.selected:
				selected += 1
				check(winners.has(key) and thought.score == best, name + " chooses an optimal route and score")
			if c.status == "pruned":
				check(pruning and c.upper_bound < best and c.upper_bound >= row.value, name + " safe pruning")
				continue
			if c.status == "not_prepared" or c.status == "prepared":
				check(pruning and best == 1000000.0, name + " stops early only on a proof")
				continue
			check(c.status in ["complete","winning_continuation","refuted"] and c.search_score == row.value
				and c.replies_available == row.count and (row.count == 0 or c.next_actor == row.actor),
				name + " score, coverage and next player match exhaustive evaluation")
			if c.status == "complete":
				check(c.replies_evaluated == row.count, name + " exact root covers every required reply")
			if c.search_score == best: found[key] = true
		check(selected == 1 and (pruning or found == winners), name + " full optimal set with cutoffs disabled")
		check(thought.candidates.size() == rows.size() and p.invalid_root_candidates == 0
			and p.covered_reply_count == covered and p.work_units_started == covered
			and p.evaluated_reply_count == covered and p.exact_reply_score_count == covered
			and p.core_resolution_count == p.prepared_root_candidates + covered,
			name + " reports actual settled work")
		check(p.unverified_selection == (best == -1000000.0), name + " distinguishes all-refuted fallback")
		check(before == ChessPositionCodec.to_json(cpu.model.capture_position()), name + " search leaves the live game intact")
		if name == "branch":
			check(winners.size() == 2 and thought.path.size() == 2, "two distinct winning routes share an endpoint")
		if name == "retained":
			check(p.selected_status == &"winning_continuation" and p.selected_next_actor == "white"
				and thought.target == Vector2i(4,3), "the forced pass makes the original player maximize")
		if name == "third in mirror":
			check(best < 1000000.0, "a mirror's third capture alone does not win")
		if name in ["elimination","blocked"]:
			check(best == 1000000.0 and covered == 0, name + " settles on the root")
		if name == "surviving king":
			check(best == -1000000.0 and p.refuted_root_candidates == 1, "jumping a surviving king allows a terminal recapture")
		if name == "prune" and pruning:
			check(p.pruned_root_candidates == 1 and covered < p.total_available_replies, "losing upper bound cuts off a root")
	_close(cpu)


func _play_trap() -> void:
	var cpu := _cpu(_trap())
	cpu.brain.max_reply_leaves = 1
	var thought = await cpu.think()
	check(thought != null and thought.target == Vector2i(4,3) and thought.score == 1000000.0
		and thought.search_profile.selected_status == &"verified" and thought.search_profile.covered_reply_count == 1,
		"d4 is proved on the last allowed reply")
	check(await cpu.execute_thought() and cpu.model.current_turn == "black" and not cpu.model.battle_over,
		"d4 sets up the trap without claiming an immediate kill")
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, "black")
	var reply = await cpu.think()
	check(reply != null and reply.target == Vector2i(5,4) and reply.search_profile.selected_status == &"refuted_fallback",
		"the only legal jump is a witnessed loss")
	check(await cpu.execute_thought() and cpu.model.battle_over and cpu.model.battle_result == "white"
		and cpu.model.capture_position().victory_reason == "checkers_eliminated",
		"mortar eliminates the last checker on turn entry")
	_close(cpu)


func _work_stops() -> void:
	for pos in [_mixed(), _mirror(), _trap()]:
		var cpu := _cpu(pos)
		for cap in [0,1,-1]:
			cpu.brain.max_reply_leaves = cap
			var thought = await cpu.think()
			var p: Dictionary = thought.search_profile
			var fallback: bool = cap == 0 or (cap == 1 and pos.autonomous_entities.is_empty())
			check(p.unverified_selection == fallback and p.fallback_used == fallback
				and p.selected_status == (&"fool_fallback" if fallback else &"verified"),
				"status matches available evidence at cap %d" % cap)
			check(p.work_units_started == p.covered_reply_count and (cap < 0 or p.work_units_started == cap),
				"Fool charges only admitted replies at cap %d" % cap)
			var telemetry := ChessAiPerformanceTelemetry.from_search_profile(p)
			check(telemetry.unverified == fallback and telemetry.covered_reply_count == p.covered_reply_count
				and telemetry.selected_reason == "fool", "compact replay exports Fool coverage and status")
			print("FOOL CONTROL ", pos.current_turn, " ", pos.fool_captures, " cap ", cap, " ", thought.target,
				" ", thought.score, " ", p.selected_status, " ", p.covered_reply_count, "/", p.work_units_started)
		_close(cpu)
	var cpu := _cpu(_partial())
	for cap in [5,6,10]:
		cpu.brain.max_reply_leaves = cap
		var thought = await cpu.think()
		var p: Dictionary = thought.search_profile
		check(p.covered_reply_count == cap and p.exact_root_candidates == (2 if cap == 10 else 1)
			and not p.unverified_selection and thought.target == Vector2i(4,3 if cap == 10 else 1),
			"only a completed alternative can replace the incumbent at cap %d" % cap)
		if cap == 6:
			var rival: Dictionary = thought.candidates[1]
			check(rival.status == "incomplete" and rival.get("upper_bound",-INF) > thought.score and not rival.selected,
				"a better partial minimum remains an upper bound")
	_close(cpu)
	var quiet_pass := _retained()
	quiet_pass.pieces[1].coordinate = Vector2i(0,7)
	cpu = _cpu(quiet_pass)
	cpu.brain.max_reply_leaves = 1
	var partial = await cpu.think()
	check(partial.search_profile.unverified_selection and partial.candidates[0].has("lower_bound")
		and not partial.candidates[0].has("upper_bound"), "an unfinished retained turn is a lower bound")
	_close(cpu)


func _interruptions() -> void:
	# Expire the actual clock deterministically, without depending on sleeps.
	for phase in [&"root_preparation", &"root_reply_generation", &"reply_resolution"]:
		var cpu := _cpu(_mixed())
		var brain := cpu.brain as DupreAiBrain
		cpu.decision_trace = func(label: StringName):
			if label == phase: brain.think_budget_msec = 0
		var thought = await cpu.think()
		cpu.decision_trace = Callable()
		var p: Dictionary = thought.search_profile
		var replies := int(phase == &"reply_resolution")
		check(p.work_units_started == replies and p.covered_reply_count == replies
			and p.core_resolution_count == (3 if replies else int(phase == &"root_reply_generation")),
			"no new resolution after clock expiry during %s" % phase)
		check(p.unverified_selection and p.incomplete_root_candidates == 2 and p.exact_root_candidates == 0
			and p.invalid_root_candidates == 0, "deadline cannot prove a score during %s" % phase)
		_close(cpu)
	for reject_root in [false,true]:
		var cpu := _cpu(_mixed())
		var brain := RejectionBrain.new(cpu)
		brain.reject_root = reject_root
		brain.think_budget_msec = -1
		cpu.brain = brain
		var thought = await cpu.think()
		var p: Dictionary = thought.search_profile
		check(p.invalid_root_candidates == 1 and p.core_runtime_failure_count == 1 and p.exact_root_candidates == 1
			and thought.target == Vector2i(4,3) and thought.candidates[0].status == "invalid",
			"a rejected simulation invalidates its root and leaves the other choice available")
		check(p.work_units_started == (3 if reject_root else 5) and p.covered_reply_count == (3 if reject_root else 4),
			"rejected attempts cost work but cannot cover a reply")
		if reject_root:
			brain.reject_all = true
			check(await cpu.think() == null and brain.last_profile.invalid_root_candidates == 2,
				"all rejected roots produce no plan")
		_close(cpu)
	for phase in [&"root_resolve", &"reply_resolution"]:
		var cpu := _cpu(_mixed())
		var replacement := _mirror()
		cpu.decision_trace = func(label: StringName):
			if label == phase:
				cpu.brain.compute_slice_usec = 0
				cpu.model.call_deferred("load_position", replacement)
		var thought = await cpu.think()
		cpu.decision_trace = Callable()
		check(thought == null and cpu.get_last_thought() == null and cpu.model.current_turn == "black",
			"board replacement cancels a pending %s" % phase)
		_close(cpu)


func _openings() -> void:
	for sides in [[&"fool_king",&"classic_king"], [&"classic_king",&"fool_king"], [&"fool_king",&"fool_king"]]:
		var cpu := _cpu(ChessPositionPresets.normal_start(sides[0], sides[1]))
		var rows := _reference(cpu)
		var best := -INF
		for row in rows.values(): best = maxf(best, row.value)
		# Replay both traversals at production limits. The diagnostic list
		# is capped, so compare the selected route against the full oracle.
		for pruning in [false,true]:
			cpu.brain.alpha_beta_enabled = pruning
			cpu.brain.think_budget_msec = DupreAiBrain.DEFAULT_DUPRE_BUDGET_MSEC
			cpu.brain.max_reply_leaves = LeMayAiBrain.DEFAULT_MAX_REPLY_LEAVES
			var thought = await cpu.think()
			var p: Dictionary = thought.search_profile
			var selected: Array = thought.candidates.filter(func(c): return c.selected)
			check(selected.size() == 1 and p.invalid_root_candidates == 0 and not p.unverified_selection,
				"opening produces a verified move for %s" % [sides])
			if selected.size() == 1:
				var a: Dictionary = selected[0].action
				var key := str([a.kind, a.from, a.target, a.path])
				check(rows.has(key) and rows[key].value == best and thought.score == best, "opening matches the full reference")
			print("FOOL OPENING ", sides, " pruning ", pruning, " ", p.selected_status,
				" roots ", p.prepared_root_candidates, " covered ", p.covered_reply_count, "/", p.total_available_replies,
				" elapsed_us ", p.thinking_usec)
		_close(cpu)


func _ready() -> void:
	var positions := _positions()
	for name in positions: await _compare(name, positions[name])
	await _play_trap()
	await _work_stops()
	await _interruptions()
	await _openings()
	print("DUPRE FOOL: ", "PASS" if failures.is_empty() else "FAIL", " (", checks, " checks)")
	for label in failures: printerr(" - ", label)
	get_tree().quit(0 if failures.is_empty() else 1)
