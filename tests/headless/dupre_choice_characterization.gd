extends Node

var failures: Array[String] = []
var checks := 0


func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok: failures.append(label)


func _board(units: Array, side := "white") -> ChessPosition:
	var pos := ChessPosition.new()
	pos.current_turn = side
	pos.global_turn_number = 4
	for unit in units:
		ChessPositionPresets._add(pos,unit[0],unit[1],Vector2i(unit[2],unit[3]))
		var piece: ChessPieceState = pos.pieces.back()
		piece.piece_id = "piece_%d" % pos.pieces.size()
		piece.initial_cooldown_turn_pending = false
		piece.current_cooldown = 0
		piece.has_moved = true
	for stream in [&"archer_volley",&"lunacy",&"wraith_curse_mark"]:
		pos.random_states[stream] = ClassicChessCore.seeded_random_state(42)
	return pos


func _cpu(pos: ChessPosition) -> ChessCpuPlayer:
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	add_child(model)
	check(model.load_position(pos), "load control")
	var cpu := ChessCpuPlayer.new()
	cpu.model = model
	add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL, pos.current_turn)
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	cpu.set_random_seed(90210)
	var brain := cpu.brain as DupreAiBrain
	brain.max_book_moves = 0
	brain.think_budget_msec = -1
	brain.max_reply_leaves = 48
	return cpu


func _close(cpu: ChessCpuPlayer) -> void:
	var model := cpu.model
	cpu.free()
	model.dispose_owned_state()
	check(model.owned_piece_registration_count == model.owned_piece_disposal_count, "captured and promoted nodes released")
	model.free()


func _chance_board(stream: StringName) -> ChessPosition:
	if stream == &"archer_volley":
		return _board([["archer_king","white",5,2],["classic_king","black",0,7],["knight","white",0,3]])
	if stream == &"lunacy":
		var pos := _board([["rhetorician_king","white",7,7],
			["rook","black",4,4],["classic_king","black",0,0]], "black")
		pos.pieces[0].current_hp = 1
		pos.lunacy_by_color.white = 5
		pos.socratic_turns_by_color.white = 2
		return pos
	return _board([["wraith_king","white",7,7],["classic_king","black",0,7],
		["rook","white",5,0],["bishop","black",5,4]])


func _sweep(stream: StringName, model := false, mixed := false) -> void:
	var pos := _chance_board(stream)
	if mixed:
		pos = _board([["archer_king","white",5,2],["checker","black",0,7]])
		pos.fool_captures = {"black": 0}
	var reference := []
	var hits := 0
	var trials := 2 if model or mixed else 6
	var label := "%s model=%s mixed=%s" % [stream, model, mixed]
	for seed_value in range(1, trials + 1):
		pos.random_states[stream] = ClassicChessCore.seeded_random_state(seed_value)
		var cpu := _cpu(pos)
		if model: cpu.brain.simulation_backend = DupreAiBrain.SimulationBackend.MODEL
		var live := cpu.model.capture_position()
		var before := ChessPositionCodec.to_json(live)
		var thought: ChessAiThought = await cpu.think()
		check(thought != null, label + " returns a move")
		if thought == null:
			_close(cpu)
			continue
		check(before == ChessPositionCodec.to_json(cpu.model.capture_position()), label + " preserves live state")
		var p := thought.search_profile
		var compact: Dictionary = thought.to_dictionary().performance
		var signature := [thought.action_kind, thought.piece_coordinate, thought.target, thought.path,
			thought.score, p.selected_status, p.work_units_started, thought.candidates, cpu.rng.state]
		if reference.is_empty(): reference = signature
		check(reference == signature, label + " private stream changed analysis at seed %d" % seed_value)
		check(compact.get("chance_policy") == "public_sample_v1", label + " reports planning policy")
		if stream == &"wraith_curse_mark":
			check(not compact.has("selected_assumptions") and p.selected_status == &"verified", "deterministic mark")
		else:
			check(not p.terminal_win_early_stop and p.winning_continuation_candidates == 0, label + " no sampled proof")
			check(thought.candidates.any(func(c): return c.get("assumptions", {}).get("samples", {}).has(stream)),
				label + " sample attributed to a candidate")
			if not p.unverified_selection and compact.has("selected_assumptions"):
				check(compact.conditional_verification and p.selected_status == &"sampled", label + " sampled status")
		if stream == &"archer_volley" and not mixed:
			# The real rules must still produce different outcomes with these seeds.
			var state: ChessCoreState = ClassicChessCore.import_position(live).state
			var volley := _find(state, Vector2i(5,2), Vector2i(5,2), true)
			var played := ClassicChessCore.resolve_action(state, volley)
			if played.state.battle_over: hits += 1
			check(played.state.random_states[stream] != live.random_states[stream], "play consumes its own stream")
			var replay := ClassicChessCore.resolve_action(state, volley)
			check(_json(replay.state) == _json(played.state), "replay deterministic")
		_close(cpu)
	if stream == &"archer_volley" and not mixed: check(hits == (1 if model else 4), label + " hit and miss control")
	print("SWEEP ", label, " ", trials, " seeds ", reference.slice(0,7))


func _find(state: ChessCoreState, origin: Vector2i, target: Vector2i, active: bool) -> ChessCoreAction:
	for a in ClassicChessCore.legal_actions(state, state.current_turn):
		if a.from == origin and a.target == target and (a.kind == ChessCoreAction.Kind.ACTIVE_ABILITY) == active:
			return a
	return null


func _json(state: ChessCoreState) -> String:
	return ChessPositionCodec.to_json(ClassicChessCore.export_position(state), false)


# Run the same primary action under three budgets for secondary decisions.
# Count choice resolutions, including both ordered placements of a Split.
enum Mode { POLICY, SELECTIVE, FULL }


func _walk(step: ChessCoreStepResult, mode: Mode, path: Array, table: Dictionary) -> void:
	if step.status == ChessCoreStepResult.Status.COMPLETED:
		table.rows.append({"path": path, "state": step.state})
		return
	check(step.status == ChessCoreStepResult.Status.PENDING_CHOICE, "settled or legal pending choice")
	if step.choice == null: return
	var choice := step.choice
	var owner := step.state.piece_by_id(choice.piece_id).color
	check(ClassicChessCore.resolve_choice(step.state, null, false).status == ChessCoreStepResult.Status.REJECTED,
		"%s cannot be declined" % choice.kind)
	var options := choice.options
	if mode == Mode.POLICY or (mode == Mode.SELECTIVE and choice.kind in [&"raise_dead", &"split"]):
		options = [DupreClassicCoreBackend.policy_option(step.state, choice)]
	for option in options:
		table.cost += 1
		var next := ClassicChessCore.resolve_choice(step.state, option, false)
		_walk(next, mode, path + [[owner, choice.kind, option]], table)


func _enumerate(step: ChessCoreStepResult, mode: Mode) -> Dictionary:
	var table := {"cost": 0, "rows": []}
	_walk(step, mode, [], table)
	return table


func _fixture(kind: StringName, side: String) -> Dictionary:
	var friend := "white"
	var enemy := "black"
	var pos: ChessPosition
	var origin: Vector2i
	var target := Vector2i(4,4)
	match kind:
		&"promotion", &"movement_type_grant":
			var grant := kind == &"movement_type_grant"
			pos = _board([["quarterly_initiative_king" if grant else "classic_king",friend,7,7],
				["rook" if grant else "pawn",friend,0 if grant else 1,1], ["classic_king",enemy,2,0]])
			pos.pieces[2].stunned = true
			pos.pieces[2].stun_timer = 2
			origin = Vector2i(7,7) if grant else Vector2i(1,1)
			target = Vector2i(0,1)
		&"raise_dead":
			pos = _board([["classic_king",friend,7,7],["rook",friend,4,0],
				["bishop",enemy,4,4],["necromancer_king",enemy,4,7]])
			origin = Vector2i(4,0)
		&"split":
			pos = _board([["classic_king",friend,7,7],["rook",friend,4,7],["slime_king",enemy,4,4]])
			origin = Vector2i(4,7)
		&"engulf_release":
			pos = _board([["classic_king",friend,7,0],["slime_king",enemy,1,4]])
			origin = Vector2i(7,0)
			target = Vector2i(7,1)
	if side == "black":
		pos.current_turn = side
		for piece in pos.pieces:
			piece.coordinate.x = 7 - piece.coordinate.x
			piece.color = "black" if piece.color == "white" else "white"
		origin.x = 7 - origin.x
		target.x = 7 - target.x
	if kind == &"engulf_release":
		var slime := pos.pieces[1]
		slime.custom_state = {"engulf_turns_remaining": 1, "engulfed_piece": {
			"id": "piece_9", "type": "pawn", "color": side, "coordinate": [slime.coordinate.x,4],
			"max_hp": 1, "current_hp": 1, "attack_power": 1, "custom": {}, "has_moved": true,
			"stunned": false, "stun_timer": 0, "current_cooldown": 0, "cooldown_reset_pending": false,
			"initial_cooldown_turn_pending": false, "granted_movement_types": []}}
	return {"pos": pos, "origin": origin, "target": target}


# These are observations about the next real action, independent of policy
# scores. Only a legal attack that actually ends the battle counts as a win.
func _winning_options(table: Dictionary, side: String, origin: Vector2i) -> Array:
	var winners := []
	for row in table.rows:
		var state: ChessCoreState = row.state
		check(state.current_turn == side, "forced pass returned the move")
		var attack := _find(state, origin, state.piece_by_id("piece_3").coordinate, false)
		if attack == null: continue
		var step := ClassicChessCore.resolve_action(state, attack, false)
		if step.state.battle_over and step.state.battle_result == side:
			winners.append(row.path[0][2])
	return winners


func _observations(table: Dictionary, kind: StringName, side: String) -> Dictionary:
	var seen := {}
	for row in table.rows:
		var state: ChessCoreState = row.state
		if kind == &"engulf_release":
			# The opposing Slime chooses a square, the pawn owner promotes.
			var released := state.occupant(row.path[0][2])
			seen[released.type_id] = int(seen.get(released.type_id, 0)) + 1
		else:
			var king := state.piece_by_id("piece_3" if kind == &"split" else "piece_4")
			var exposed := ClassicChessCore.directly_attacks_square(state, state.piece_by_id("piece_2"), king.coordinate)
			seen[exposed] = int(seen.get(exposed, 0)) + 1
			check(king.color != side, "opponent controls shield")
	return seen


func _play_prompt(cpu: ChessCpuPlayer, action: ChessCoreAction, expected: ChessCoreState, kind: StringName) -> void:
	var brain := cpu.brain as DupreAiBrain
	var side := cpu.controlled_color
	var legal := cpu.model.get_legal_primary_actions(side)
	var only := legal.filter(func(a): return a.piece.coordinate == action.from and a.target == action.target and int(a.kind) == int(action.kind))
	var label := side + "/" + String(kind)
	brain.quiescence_enabled = false
	brain.max_reply_leaves = -1
	for backend in [DupreAiBrain.SimulationBackend.CLASSIC_CORE, DupreAiBrain.SimulationBackend.MODEL]:
		brain.simulation_backend = backend
		var plan := await brain.choose_plan(only)
		check(plan != null, label + " single-root search")
		if plan == null: continue
		var p := ChessAiPerformanceTelemetry.from_search_profile(plan.search_profile)
		check(p.conditional_verification and p.selected_assumptions.choices.has(label), label + " conditional telemetry")
		check(p.selected_status == ("winning_continuation" if kind == &"movement_type_grant" else "verified_conditional"),
			label + " evidence " + p.selected_status)
	var piece := cpu.model.find_piece_by_id(action.piece_id)
	if kind == &"movement_type_grant":
		check(await cpu.model.submit_active_ability(piece, action.target), label + " live grant")
	else:
		check(await cpu.model.submit_move(piece, action.target), label + " live promotion")
	await get_tree().process_frame
	check(_json(expected) == ChessPositionCodec.to_json(cpu.model.capture_position(), false), label + " actual CPU choice")
	if kind == &"movement_type_grant":
		brain.simulation_backend = DupreAiBrain.SimulationBackend.AUTO
		var follow: ChessAiThought = await cpu.think()
		check(follow != null and follow.piece_coordinate == action.target and follow.target == expected.piece_by_id("piece_3").coordinate, label + " knight capture")
		check(await cpu.execute_thought() and cpu.model.battle_over and cpu.model.battle_result == side, label + " play-through win")


func _case(kind: StringName, side: String) -> void:
	var data := _fixture(kind, side)
	var cpu := _cpu(data.pos)
	var brain := cpu.brain as DupreAiBrain
	var label := side + "/" + String(kind)
	var pos := cpu.model.capture_position()
	var state: ChessCoreState = ClassicChessCore.import_position(pos).state
	var action := _find(state, data.origin, data.target, kind == &"movement_type_grant")
	check(action != null, label + " legal primary")
	if action == null:
		_close(cpu)
		return
	var start := ClassicChessCore.resolve_action(state, action, false)
	check(start.choice != null and start.choice.kind == kind, label + " expected choice")
	if start.choice == null:
		_close(cpu)
		return
	var policy := _enumerate(start, Mode.POLICY)
	var selective := _enumerate(start, Mode.SELECTIVE)
	var full := _enumerate(start, Mode.FULL)
	print("CASE ", label, " policy ", policy.rows[0].path, " leaves ", full.rows.size(),
		" edges ", [policy.cost, selective.cost, full.cost])
	var costs := {&"promotion": [1,4,4,4], &"movement_type_grant": [1,4,4,4],
		&"raise_dead": [1,1,8,8], &"split": [2,2,64,56], &"engulf_release": [1,20,20,17]}
	check([policy.cost, selective.cost, full.cost, full.rows.size()] == costs[kind], label + " branch cost and leaves")
	if kind in [&"promotion", &"movement_type_grant"]:
		check(_winning_options(full, side, action.target) == [&"knight"], label + " only Knight wins")
		check(_winning_options(selective, side, action.target) == [&"knight"], label + " selective preserves win")
		check(_winning_options(policy, side, action.target) == ([] if kind == &"promotion" else [&"knight"]), label + " policy result")
	else:
		var observations := _observations(full, kind, side)
		var partial := _observations(selective, kind, side)
		print("COST ", label, " outcomes ", observations, " selective ", partial)
		if kind == &"engulf_release":
			check(observations == {&"pawn": 5, &"queen": 3, &"rook": 3, &"bishop": 3, &"knight": 3}, label + " release distribution")
			check(partial == observations, label + " selective preserves release choices")
		else:
			var counts := {true: 7, false: 1} if kind == &"raise_dead" else {true: 42, false: 14}
			check(observations == counts and partial == {false: 1}, label + " policy shields, alternatives omitted")
	var owner := side if kind in [&"promotion", &"movement_type_grant"] else ("black" if side == "white" else "white")
	for row in full.rows:
		check(row.path[0][0] == owner, label + " decision owner")
		if row.path.size() == 2:
			check(row.path[1][0] == (side if kind == &"engulf_release" else owner), label + " nested owner")
	var d := DupreClassicCoreBackend.describe(action)
	var evidence := DupreClassicCoreBackend.Assumptions.new()
	var result := DupreClassicCoreBackend.resolve(state, d, null, evidence)
	check(evidence.choices.get(owner + "/" + String(kind)) == (2 if kind == &"split" else 1), label + " policy trace")
	check(_json(policy.rows[0].state) == _json(result.state), label + " adapter follows policy")
	check(full.rows.any(func(row): return row.path == policy.rows[0].path), label + " legal policy path")
	brain._begin_profile(1)
	brain._begin_book_profile()
	brain._assumptions = DupreClassicCoreBackend.Assumptions.new()
	var simulation := await brain._make_model(pos)
	var executed := await brain._execute_dupre_descriptor(simulation, d)
	check(executed.status == DupreAiBrain.ExecutionStatus.COMPLETED, label + " model settled")
	check(_json(result.state) == ChessPositionCodec.to_json(simulation.capture_position(), false), label + " model/core parity")
	check(evidence.summary() == brain._assumptions.summary(), label + " model/core trace parity")
	brain._free_model(simulation)
	check(brain.last_profile.simulation_piece_registration_count == brain.last_profile.simulation_piece_disposal_count,
		"temporary board releases every piece")
	if kind in [&"promotion", &"movement_type_grant"]:
		await _play_prompt(cpu, action, result.state, kind)
	_close(cpu)


func _last_defense() -> void:
	var path := "res://tests/fixtures/dupre_replay/minotaur_last_defense_frame48.json"
	var pos: ChessPosition = ChessPositionCodec.from_json(FileAccess.get_file_as_string(path)).position
	var root: ChessCoreState = ClassicChessCore.import_position(pos).state
	var charge := ClassicChessCore.legal_actions(root, "black").filter(
		func(a): return a.kind == ChessCoreAction.Kind.ACTIVE_ABILITY and a.target == Vector2i(0,1))
	check(charge.size() == 1, "saved Minotaur Charge")
	var next := ClassicChessCore.resolve_action(root, charge[0], false)
	check(next.status == ChessCoreStepResult.Status.COMPLETED and next.state.current_turn == "white", "enemy replies")
	var moves := ClassicChessCore.legal_actions(next.state, "white")
	var leaves := 0
	var grants := 0
	var lost := 0
	for move in moves:
		var response := ClassicChessCore.resolve_action(next.state, move, false)
		var full := _enumerate(response, Mode.FULL)
		if response.choice != null:
			check(response.choice.kind == &"movement_type_grant" and full.rows.size() == 4, "all grant types")
			grants += 1
		for row in full.rows:
			leaves += 1
			if row.state.battle_over and row.state.battle_result == "white": lost += 1
	print("COST Minotaur ", moves.size(), " replies, ", grants, " grants, ", leaves, " leaves, ", lost, " losses")
	check(moves.size() == 66 and grants == 10 and leaves == 96 and lost == 0, "Charge survives all grants")


func _forced_release() -> void:
	# Only e8 is open. The Slime makes no decision and the released pawn's
	# owner has all four options. This also exercises the deferred prompt.
	var pos := _board([["classic_king","white",7,0],["slime_king","black",1,4],
		["knight","black",0,3],["knight","black",0,5],["knight","black",1,3],
		["knight","black",1,5],["knight","black",2,3],["knight","black",2,4],["knight","black",2,5]])
	pos.pieces[1].custom_state = _fixture(&"engulf_release", "white").pos.pieces[1].custom_state
	pos.pieces[1].custom_state.engulfed_piece.id = "piece_10"
	var cpu := _cpu(pos)
	var brain := cpu.brain as DupreAiBrain
	var live := cpu.model.capture_position()
	var state: ChessCoreState = ClassicChessCore.import_position(live).state
	var action := _find(state, Vector2i(7,0), Vector2i(7,1), false)
	var d := DupreClassicCoreBackend.describe(action)
	var evidence := DupreClassicCoreBackend.Assumptions.new()
	var settled := DupreClassicCoreBackend.resolve(state, d, null, evidence)
	check(evidence.choices == {"white/promotion": 1}, "singleton release has only a promotion decision")
	brain._begin_profile(1)
	brain._begin_book_profile()
	brain._assumptions = DupreClassicCoreBackend.Assumptions.new()
	var simulation := await brain._make_model(live)
	var execution := await brain._execute_dupre_descriptor(simulation, d)
	check(execution.status == DupreAiBrain.ExecutionStatus.COMPLETED, "nested release promotion settled")
	check(brain._assumptions.summary() == evidence.summary(), "nested prompt owner parity")
	check(_json(settled.state) == ChessPositionCodec.to_json(simulation.capture_position(), false), "nested promotion parity")
	brain._free_model(simulation)
	check(brain.last_profile.simulation_piece_registration_count == brain.last_profile.simulation_piece_disposal_count,
		"temporary board releases every piece")
	_close(cpu)


func _sampled_win() -> void:
	var pos := _chance_board(&"archer_volley")
	# Exercise a hit even if the fixed turn-four scenario misses.
	for turn in range(1, 12):
		pos.global_turn_number = turn
		var cpu := _cpu(pos)
		var brain := cpu.brain as DupreAiBrain
		var state: ChessCoreState = ClassicChessCore.import_position(brain._search_position()).state
		var volley := _find(state, Vector2i(5,2), Vector2i(5,2), true)
		if not ClassicChessCore.resolve_action(state, volley, false).state.battle_over:
			_close(cpu)
			continue
		var thought: ChessAiThought = await cpu.think()
		var p := thought.search_profile
		check(p.selected_status == &"sampled" and thought.score >= 1000000, "sampled terminal labeled")
		check(not p.terminal_win_early_stop and p.prepared_root_candidates > 1 and p.work_units_started > 0,
			"a lucky terminal hit still permits alternatives")
		_close(cpu)
		return
	check(false, "no hit in public Volley scenarios")


func _ready() -> void:
	_last_defense()
	await _forced_release()
	await _sampled_win()
	for side in ["white", "black"]:
		for kind in [&"promotion", &"movement_type_grant", &"raise_dead", &"split", &"engulf_release"]:
			await _case(kind, side)
	for stream in [&"archer_volley", &"lunacy", &"wraith_curse_mark"]:
		await _sweep(stream)
	await _sweep(&"archer_volley", true)
	await _sweep(&"archer_volley", false, true)
	print("DUPRE CHOICES: ", "PASS" if failures.is_empty() else "FAIL", " (",checks," checks)")
	for label in failures: printerr(" - ", label)
	get_tree().quit(0 if failures.is_empty() else 1)
