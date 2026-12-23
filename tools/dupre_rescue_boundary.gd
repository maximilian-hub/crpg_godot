extends SceneTree
## Inject a real, already-expired time/work limit at a deterministic checkpoint
## in the Wraith 42 rendered trace. The failure control submits an invalid
## descriptor to the actual resolver. No sleeps or synthetic scores.
# SHA-256 of the 890 newline-joined phase labels from rendered gate1, run 4,
# excluding suspend/resume (machine timing) and done (window harness).
const HISTORICAL_PHASES := "27bcb0c338b67f8ad32663932614dbfd3b55836f8e6767b78e2a88672f06ac52"
class BoundaryBrain extends "res://tools/dupre_deadline_probe.gd":
	var stop_replies := 36
	var stop_nodes := -1
	var stop_kind := "clock"
	func _budget_exhausted() -> bool:
		if (int(last_profile.evaluated_reply_count) >= stop_replies
				and (stop_nodes < 0 or int(last_profile.quiescence_node_count) >= stop_nodes)):
			if stop_kind in ["clock", "both"]: think_budget_msec = 0
			if stop_kind in ["work", "both"]:
				# The in-flight reply already owns its unit at this checkpoint.
				max_reply_leaves = int(last_profile.work_units_started)
		return super._budget_exhausted()

	func _evaluate_core_record_reply(record: Dictionary, reply: Dictionary) -> Dictionary:
		if stop_kind == "invalid" and int(last_profile.evaluated_reply_count) == stop_replies:
			think_budget_msec = 0 # Failure and clock expiry must not look like a clock-only stop.
			reply = reply.duplicate()
			reply.piece_id = "missing-test-piece"
		return await super._evaluate_core_record_reply(record, reply)

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var position: ChessPosition = ChessPositionCodec.from_json(FileAccess.get_file_as_string("res://tests/fixtures/dupre_replay/wraith_collateral_frame42.json")).position
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	root.add_child(model)
	if not model.load_position(position):
		quit(1)
		return
	var cpu := ChessCpuPlayer.new()
	cpu.model = model
	root.add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL,position.current_turn)
	var revision := model.position_revision
	var failures := []
	var baseline := []
	for limits in [[36,-1,"clock"],[36,182,"clock"],[36,182,"work"],[36,182,"both"],[37,-1,"clock"],[36,-1,"invalid"]]:
		cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
		cpu.set_random_seed(90210)
		var brain := BoundaryBrain.new(cpu)
		cpu.brain = brain
		brain.decisive_detail = true
		brain.max_book_moves = 0
		brain.think_budget_msec = -1
		brain.max_reply_leaves = -1
		brain.stop_replies = limits[0]
		brain.stop_nodes = limits[1]
		brain.stop_kind = limits[2]
		var phases := []
		cpu.decision_trace = func(s): phases.append(s)
		var thought = await cpu.think()
		cpu.decision_trace = Callable()
		if thought == null:
			quit(1)
			return
		var trace := brain.export_trace()
		var p: Dictionary = thought.search_profile
		var paired_roots: Array = trace.deadline_roots.filter(func(r): return not r.collateral.is_empty())
		var interrupted: bool = limits[1] >= 0
		var clock_stop: bool = interrupted and limits[2] == "clock"
		# Include root index, full reply identity, running worst and witness,
		# but not machine-dependent timestamps. Mid-reply cuts add no entry.
		var committed: Array = trace.committed.slice(0, 36)
		for entry in committed: entry.erase("usec")
		if baseline.is_empty(): baseline = committed
		var phase_labels := phases.filter(func(s): return s not in [&"suspend",&"resume"])
		var digest := "\n".join(PackedStringArray(phase_labels)).sha256_text()
		var log_row := {"limits":limits,"action":thought.to_dictionary().selected,"roots":paired_roots,
			"work":p.work_units_started,"attempted":p.evaluated_reply_count,"covered":p.covered_reply_count,"extensions":p.quiescence_node_count,
			"phase_count":phase_labels.size(),"phase_digest":digest}
		print("BOUNDARY ", JSON.stringify(log_row))
		var failed: bool = limits[2] == "invalid"
		if model.position_revision != revision or p.invalid_root_candidates != int(failed) or not p.unverified_selection or paired_roots.size() != 2:
			failures.append(limits)
			continue
		var rescue: Dictionary = paired_roots.filter(func(r): return r.collateral[0].rescue)[0]
		var hit: Dictionary = paired_roots.filter(func(r): return not r.collateral[0].rescue)[0]
		var selected: Array = thought.candidates.filter(func(r): return r.selected)
		if (selected.size() != 1 or selected[0].get("rescue_clock_stop", false) != clock_stop
				or (clock_stop and (selected[0].exact_reply_scores != 3 or selected[0].status != "incomplete"
					or selected[0].get("avoided_collateral", {}).get("net_loss") != 9))):
			failures.append(limits)
		if (p.covered_reply_count != limits[0] or p.evaluated_reply_count != limits[0] + int(interrupted)
				or p.work_units_started != p.evaluated_reply_count + p.quiescence_node_count + int(failed)
				or rescue.status != ("invalid" if failed else ("incomplete" if interrupted else "screening"))
				or rescue.covered != (4 if limits[0] == 37 else 3) or hit.covered != 3
				or hit.collateral[0].witness.get("net_loss") != 9 or rescue.collateral[0].unsafe
				or rescue.rescue_clock_stop != clock_stop or hit.rescue_clock_stop
				or committed != baseline or trace.committed.size() != limits[0]
				or log_row.action.target != ([7,4] if failed or (interrupted and not clock_stop) else [4,6])
				or (interrupted and (p.quiescence_node_count != 182 or digest != HISTORICAL_PHASES))):
			failures.append(limits)
	if failures: printerr("Failed work boundary: ",failures)
	print("WRAITH RESCUE BOUNDARY: ", "PASS" if failures.is_empty() else "FAIL")
	quit(0 if failures.is_empty() else 1)
