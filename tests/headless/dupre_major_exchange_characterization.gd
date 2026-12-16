extends Node

const POSITION := "res://tests/fixtures/dupre_replay/queen_hit_before_frame_20.json"
var failures: Array[String] = []
var checks := 0

# Stop at a deterministic reply boundary, like a deadline between two
# replies. A quiescence leaf cap can instead interrupt a reply mid-evaluation.
class ReplyBudgetBrain extends DupreAiBrain:
	var reply_budget := 0
	func _budget_exhausted() -> bool:
		return int(last_profile.evaluated_reply_count) >= reply_budget or super._budget_exhausted()


func _ready() -> void:
	var p := ChessPositionCodec.from_json(FileAccess.get_file_as_string(POSITION)).position as ChessPosition
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	add_child(model)
	if not model.load_position(p):
		printerr("Could not load frame-20 exchange fixture")
		get_tree().quit(1)
		return
	var cpu := ChessCpuPlayer.new()
	cpu.model = model
	add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, "black")
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	var brain := ReplyBudgetBrain.new(cpu)
	brain.quiescence_bounds_enabled = "--quiescence-bounds" in OS.get_cmdline_user_args()
	cpu.brain = brain
	brain.max_book_moves = 0
	brain.think_budget_msec = -1
	cpu.set_random_seed(1)
	var args := OS.get_cmdline_user_args()
	if "--model" in args:
		brain.simulation_backend = DupreAiBrain.SimulationBackend.MODEL
	_boundaries(brain, model, p)
	_checked_defense_boundaries(brain)
	_collateral_boundaries(brain)
	for cap in [30, 200]:
		brain.reply_budget = cap
		var thought = await cpu.think()
		if not check(thought != null, "expected a completed decision"): continue
		var hit := {}
		var chosen := {}
		for c in thought.candidates:
			if c.action.piece_id == "piece_4" and c.action.target == [7,5]: hit = c
			if c.selected: chosen = c
		var witness: Dictionary = hit.get("major_exchange", {})
		check(witness.get("attacker") == "piece_4" and witness.get("net_loss") == 9 and
			"piece_33" in String(witness.get("reply", "")), "Cannon's settled recapture costs the attacking queen")
		check(thought.search_profile.unverified_selection and thought.search_profile.exact_root_candidates == 0,
			"exercise fallback, not a completed root")
		if cap == 30:
			check(not chosen.get("exchange_rescue_preferred",false), "no override before a rescue finishes forcing coverage")
		else:
			check(chosen.get("exchange_rescue_preferred",false) and chosen.action.piece_id == "piece_4" and
				chosen.action.target in [[7,7],[6,7],[4,3],[3,2],[2,1]], "prefer a queen escape that survives every audited reply: %s" % [chosen])
	if brain.simulation_backend != DupreAiBrain.SimulationBackend.MODEL:
		await _collateral_recorded(brain, cpu, model)
	cpu.queue_free()
	model.queue_free()
	for message in failures: printerr(message)
	print("DUPRE MAJOR EXCHANGE: ", "PASS" if failures.is_empty() else "FAIL", " (",checks," checks)")
	get_tree().quit(0 if failures.is_empty() else 1)


func _boundaries(brain: DupreAiBrain, model: ChessBoardModel, position: ChessPosition) -> void:
	# Unit-test the price separately from tactical ranking: a rook lost after
	# winning a bishop costs only two pawns; a completely free rook costs five.
	var reply := {"kind":0,"piece_id":"enemy","target":Vector2i.ZERO,"path":[Vector2i.ZERO]}
	var rook := {"exchange_start":5,"exchange_id":"rook","exchange_hit":true,"exchange_target":"king"}
	brain._observe_major_exchange(rook,reply,false,3,false,"")
	check(not rook.has("exchange_witness"), "a compensated rook loss is not flagged")
	brain._observe_major_exchange(rook,reply,false,0,true,"black")
	check(not rook.has("exchange_witness"), "a winning outcome is not flagged")
	brain._observe_major_exchange(rook,reply,false,0,false,"")
	check(rook.exchange_witness.net_loss == 5, "uncompensated rook loss is witnessed")
	var rescue := {"exchange_id":"rook","screen_status":DupreAiBrain.ScreenStatus.READY,
		"forcing_coverage_complete":true,"known_terminal_loss":false,"reply_scores":{"done":1}}
	var ordered: Array[Dictionary] = [rook,rescue]
	rescue.exchange_id = "other_rook"
	check(brain._prefer_screened_major_rescue(ordered) == rook, "another rook is not a rescue of the attacker")
	rescue.exchange_id = "rook"
	rescue.screen_status = DupreAiBrain.ScreenStatus.INCOMPLETE
	check(brain._prefer_screened_major_rescue(ordered) == rook, "unsettled rescue cannot displace the hit")
	rescue.screen_status = DupreAiBrain.ScreenStatus.READY
	for field in ["exchange_unsafe","known_terminal_loss"]:
		rescue[field] = true
		check(brain._prefer_screened_major_rescue(ordered) == rook, "do not prefer rescue with " + field)
		rescue[field] = false
	rescue.forcing_coverage_complete = false
	check(brain._prefer_screened_major_rescue(ordered) == rook, "incomplete rescue is not proof")
	rescue.forcing_coverage_complete = true
	check(brain._prefer_screened_major_rescue(ordered) == rescue, "credible same-rook rescue preferred")
	var attack: ChessPrimaryAction
	for a in model.get_legal_primary_actions("black"):
		if a.piece.piece_id == "piece_4" and a.target == Vector2i(7,5): attack = a
	var entry := {"candidate_reason":&"king_counterattack","action":attack}
	var roots: Array[Dictionary] = [entry]
	brain._watch_major_exchanges(position,roots)
	check(not entry.has("exchange_id"), "an emergency counterattack is exempt")
	entry.candidate_reason = &"king_attack"
	var near_lethal := position.copy()
	for p in near_lethal.pieces:
		if p.piece_id == "piece_33": p.current_hp = 2
	brain._watch_major_exchanges(near_lethal,roots)
	check(not entry.has("exchange_id"), "a hit that leaves one HP keeps priority")
	entry.candidate_reason = &"king_safety"
	brain._watch_major_exchanges(position,roots)
	check(not entry.has("exchange_id"), "an emergency defense is exempt")
	# A rook gets the same protection, but only after the settled child
	# confirms exactly one point of damage. Never infer it from attack_power.
	var attacker := Rook.new("black", attack.piece.coordinate)
	attacker.piece_id = attack.piece.piece_id
	entry.action = ChessPrimaryAction.new(ChessPrimaryAction.Kind.MOVE, attacker, attack.target)
	entry.candidate_reason = &"king_attack"
	brain._watch_major_exchanges(position,roots)
	check(entry.get("exchange_id") == attacker.piece_id, "ordinary rook attack is watched")
	brain._confirm_exchange_hit(entry,near_lethal)
	check(not brain._needs_exchange_balance(entry,false), "multi-HP damage is exempt")
	for p in near_lethal.pieces:
		if p.piece_id == "piece_33": p.current_hp = 3
	brain._confirm_exchange_hit(entry,near_lethal)
	check(brain._needs_exchange_balance(entry,false) and not brain._needs_exchange_balance(entry,true),
		"only a settled one-HP hit followed by removal can witness a rook sacrifice")
	attacker.free()


func _checked_defense_boundaries(brain: DupreAiBrain) -> void:
	var hit := DupreAiBrain.CheckedDefense.new()
	hit.checker = "knight"
	hit.king_id = "king"
	hit.king_hp = 2
	hit.majors.assign(["rook", "queen"])
	hit.initial_balance = 3
	hit.minimum_loss = 3
	var king := ChessCorePiece.new()
	king.piece_id = "king"; king.current_hp = 2
	var rook := ChessCorePiece.new()
	rook.piece_id = "rook"; rook.coordinate = Vector2i(0,0)
	var queen := ChessCorePiece.new()
	queen.piece_id = "queen"; queen.coordinate = Vector2i(1,2)
	var knight := ChessCorePiece.new()
	knight.piece_id = "knight"
	var pieces := {"king": king, "queen": queen, "rook": rook, "knight": knight}
	knight.coordinate = rook.coordinate # settled after taking the rook
	var lookup := func(id: String): return pieces.get(id)
	var reply := {"piece_id":"knight","kind":ChessPrimaryAction.Kind.MOVE,"from":Vector2i(1,2),"target":Vector2i.ZERO,"path":[Vector2i.ZERO]}
	hit.observe_child([king, queen, rook, knight])
	var lost_rook := func(): return -2
	hit.observe_reply(reply, lookup, lost_rook, false, true)
	check(hit.witness.is_empty(), "targeting a rook that survived is not a capture witness")
	pieces.erase("rook")
	hit.observe_reply(reply, lookup, func(): return 1, false, true)
	hit.observe_reply(reply, lookup, lost_rook, true, true)
	hit.observe_reply(reply, lookup, lost_rook, false, false)
	reply.piece_id = "other"
	hit.observe_reply(reply, lookup, lost_rook, false, true)
	check(hit.witness.is_empty(), "compensation, terminal results, favorable continuations or other attackers cannot trigger this exception")
	reply.piece_id = "knight"
	hit.observe_reply(reply, lookup, lost_rook, false, true)
	check(hit.witness.get("net_material_loss") == 5, "capture witness has settled material cost")
	var alt := DupreAiBrain.CheckedDefense.new()
	alt.checker = hit.checker; alt.captures_checker = true
	alt.capturer = "queen"; alt.capture_square = Vector2i(1,2)
	alt.majors = hit.majors; alt.king_id = "king"; alt.king_hp = 2
	alt.observe_child([king, queen, rook, knight])
	check(not alt.ready, "checker that survived the supposed capture does not qualify")
	queen.coordinate = Vector2i(0,3)
	alt.observe_child([king, queen, rook])
	check(not alt.ready, "checker disappearing elsewhere is not a landed capture")
	queen.coordinate = alt.capture_square
	alt.observe_child([king, queen, rook])
	var best := {"checked_defense":hit,"forcing_coverage_complete":true,"direct_defense":Vector2i.ZERO}
	var rescue := {"checked_defense":alt,"screen_status":DupreAiBrain.ScreenStatus.READY,"direct_defense":Vector2i.ZERO,
		"fallback_risk":DupreAiBrain.FallbackRisk.CLEAR,"forcing_coverage_complete":true,"known_loss":0.0,
		"reply_scores":{0:1.0},"reply_lower_bounds":{}}
	var ordered: Array[Dictionary] = [best,rescue]
	for pair in [["screen_status", DupreAiBrain.ScreenStatus.INCOMPLETE], ["forcing_coverage_complete",false],
			["fallback_risk",DupreAiBrain.FallbackRisk.UNCERTAIN], ["direct_defense",Vector2i(1,1)],
			["known_loss",8.0], ["reply_scores",{}], ["reply_lower_bounds",{1:1.0}]]:
		var saved = rescue[pair[0]]
		rescue[pair[0]] = pair[1]
		check(is_same(brain._prefer_checker_capture(best,ordered),best), "capture veto: " + str(pair[0]))
		rescue[pair[0]] = saved
	check(is_same(brain._prefer_checker_capture(best,ordered),rescue), "credible alternative among equally eligible king defenses")
	alt.observe_reply(reply, lookup, lost_rook, false, false)
	check(alt.unsafe_reply and is_same(brain._prefer_checker_capture(best,ordered),best), "losing a major after the checker capture vetoes it")
	pieces.rook = rook
	alt.unsafe_reply = false
	king.current_hp = 1
	alt.observe_reply(reply, lookup, lost_rook, false, false)
	check(alt.unsafe_reply and is_same(brain._prefer_checker_capture(best,ordered),best), "observed king damage vetoes saving material")


func _collateral_recorded(brain: ReplyBudgetBrain, cpu: ChessCpuPlayer, model: ChessBoardModel) -> void:
	var pos := ChessPositionCodec.from_json(FileAccess.get_file_as_string("res://tests/fixtures/dupre_replay/wraith_collateral_frame42.json")).position as ChessPosition
	if not check(model.load_position(pos), "Wraith frame 42 loads"): return
	var before := model.position_revision
	var expected_work := []
	brain.max_reply_leaves = -1
	brain.pair_collateral_screen = false # Isolate the original fallback comparison.
	for setting in [false,true]:
		brain.collateral_rescue_enabled = setting
		cpu.set_random_seed(1)
		brain.reply_budget = 90
		var thought = await cpu.think()
		if not check(thought != null, "Wraith returns a decision"): return
		var c: Dictionary = thought.candidates.filter(func(row): return row.selected)[0]
		check(thought.search_profile.unverified_selection, "a partial rescue is not promoted to exact")
		if setting:
			check(c.action.from == [2,4] and c.action.target == [4,6] and c.get("avoided_collateral",{}).get("taker") == "piece_23",
				"capture the granted pawn only with the actual queen-loss witness")
		else:
			check(c.action.from == [4,1] and c.action.target == [7,4], "reference fallback takes the nonlethal hit")
		var work := [thought.search_profile.core_resolution_count,thought.search_profile.legal_action_generation_count]
		if setting: check(work == expected_work, "equal-work choice uses no additional resolutions or legal-action passes")
		expected_work = work
	# Boundary inside round three: the reference has seen the queen taken
	# three replies deep on the hit but only two replies on the rescue.
	for paired in [false,true]:
		brain.pair_collateral_screen = paired
		cpu.set_random_seed(1)
		brain.reply_budget = 26
		var thought = await cpu.think()
		if not check(thought != null, "partial-round decision"): return
		var row: Dictionary = thought.candidates.filter(func(c): return c.selected)[0]
		check(row.action.target == ([4,6] if paired else [7,4]) and thought.search_profile.unverified_selection,
			"partial round uses actual comparable evidence; never calls the rescue verified")
		check(thought.search_profile.evaluated_reply_count == 26,"no extra reply slots for paired rescue")
	check(model.position_revision == before and model.find_piece_by_id("piece_23").coordinate == Vector2i(4,6), "no speculative move leaked to live board")


func _collateral_boundaries(brain: DupreAiBrain) -> void:
	var hit := DupreAiBrain.CollateralRescue.new()
	hit.attacker = "taker"
	hit.major = "queen"
	var capture := DupreAiBrain.CollateralRescue.new()
	capture.attacker = hit.attacker
	capture.major = hit.major
	capture.ready = true
	capture.rescue = true
	var best := {"collateral":[hit], "candidate_reason":&"king_attack","fallback_risk":DupreAiBrain.FallbackRisk.UNCERTAIN,
		"forcing_replies_evaluated":3}
	var alt := {"collateral":[capture],"screen_status":DupreAiBrain.ScreenStatus.READY,"fallback_risk":best.fallback_risk,
		"known_loss":0.0,"forcing_replies_evaluated":3,"forcing_coverage_complete":false,"reply_scores":{0:1.0}}
	var both: Array[Dictionary] = [best,alt]
	check(is_same(brain._prefer_collateral_rescue(best,both), best), "no capture witness: keep king damage")
	hit.witness = {"major":"queen"}
	for pair in [["screen_status",DupreAiBrain.ScreenStatus.INCOMPLETE],["fallback_risk",DupreAiBrain.FallbackRisk.CLEAR],
			["known_loss",1.0],["forcing_replies_evaluated",2],["reply_scores",{}]]:
		var saved = alt[pair[0]]
		alt[pair[0]] = pair[1]
		check(is_same(brain._prefer_collateral_rescue(best,both), best), "collateral veto: " + str(pair[0]))
		alt[pair[0]] = saved
	for pair in [["unsafe",true],["ready",false],["attacker","someone_else"],["major","different_rook"]]:
		var saved = capture.get(pair[0])
		capture.set(pair[0],pair[1])
		check(is_same(brain._prefer_collateral_rescue(best,both), best), "need positive evidence: " + str(pair[0]))
		capture.set(pair[0],saved)
	check(is_same(brain._prefer_collateral_rescue(best,both), alt), "equally screened capture of the actual taker can win a fallback")
	alt.screen_status = DupreAiBrain.ScreenStatus.INCOMPLETE
	alt.rescue_clock_stop = true
	check(is_same(brain._prefer_collateral_rescue(best,both), alt), "only a clock cut can reuse the earlier committed replies")
	for status in [DupreAiBrain.ScreenStatus.INVALID, DupreAiBrain.ScreenStatus.REFUTED, DupreAiBrain.ScreenStatus.PRUNED]:
		alt.screen_status = status
		check(is_same(brain._prefer_collateral_rescue(best,both), best), "failed or refuted rescue cannot borrow a clock flag")
	alt.screen_status = DupreAiBrain.ScreenStatus.INCOMPLETE
	alt.reply_scores = {}
	alt.reply_lower_bounds = {0:1.0}
	check(is_same(brain._prefer_collateral_rescue(best,both), best), "first interrupted reply or a bound alone is not prior exact evidence")
	alt.reply_scores = {0:1.0}
	var settled := ChessCoreState.new()
	var ours := ChessCorePiece.new()
	ours.piece_id = "king"
	capture.king = ours.piece_id
	capture.start_hp = 2
	capture.friendly_majors.assign(["queen"])
	var queen := ChessCorePiece.new()
	queen.piece_id = "queen"
	for danger in ["king damaged", "major lost", "king missing", "battle ended"]:
		ours.current_hp = 1 if danger == "king damaged" else 2
		settled.pieces_by_id = {"king":ours, "queen":queen}
		if danger == "major lost": settled.pieces_by_id.erase("queen")
		if danger == "king missing": settled.pieces_by_id.erase("king")
		settled.battle_over = danger == "battle ended"
		capture.unsafe = false
		capture.rescue_reply(settled)
		check(capture.unsafe and is_same(brain._prefer_collateral_rescue(best,both), best), "settled danger vetoes a clock-stopped rescue: " + danger)
	capture.unsafe = false
	best.candidate_reason = &"king_counterattack"
	check(is_same(brain._prefer_collateral_rescue(best,both), best), "never override an emergency counterattack")

	var state := ChessCoreState.new()
	var enemy := ChessCorePiece.new()
	enemy.color = "white"
	enemy.piece_id = "enemy"
	enemy.type_id = &"classic_king"
	enemy.current_hp = 3
	state.pieces_by_id[enemy.piece_id] = enemy
	var line := DupreAiBrain.CollateralRescue.ExchangeLine.new()
	line.target_king = enemy.piece_id
	line.kingside = "black"
	line.initial_balance = 0
	line.minimum_loss = 3
	line.balance = func(_pieces, _color): return -9
	line.observe(state)
	check(not line.compensated, "a settled queen loss stays on the table")
	line.balance = func(_pieces, _color): return -1
	line.observe(state)
	check(line.compensated, "a searched answer recovering material preserves the attack")
	line.compensated = false
	line.balance = func(_pieces, _color): return -9
	enemy.current_hp = 1
	line.observe(state)
	check(line.compensated, "a searched continuation into lethal range preserves the race")
	enemy.current_hp = 3
	state.battle_over = true
	state.battle_result = "black"
	line.compensated = false
	line.observe(state)
	check(line.compensated, "a winning continuation is not a blunder")


func check(ok: bool, message: String) -> bool:
	checks += 1
	if not ok: failures.append(message)
	return ok
