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
	cpu.brain = brain
	brain.max_book_moves = 0
	brain.think_budget_msec = -1
	cpu.set_random_seed(1)
	var args := OS.get_cmdline_user_args()
	if "--model" in args:
		brain.simulation_backend = DupreAiBrain.SimulationBackend.MODEL
	_boundaries(brain, model, p)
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


func check(ok: bool, message: String) -> bool:
	checks += 1
	if not ok: failures.append(message)
	return ok
