extends SceneTree
## Bound the stale-controller test by frames. If an answer is withheld, an
## independent replacement controller submits a rook so no test hangs.
const Original := preload("res://tools/dupre_native/worker/cpu.gd")
const Candidate := preload("res://tools/dupre_native/slime/cpu.gd")
var errors := []
var label := ""


func _initialize() -> void:
	call_deferred("_run")


func check(ok: bool, message: String) -> bool:
	if not ok: errors.append(label+" "+message)
	return ok


func drive(model: ChessBoardModel, forced: bool, target: Vector2i, done: Dictionary) -> void:
	if forced:
		var king := model.get_king(model.current_turn)
		if not check(await model.submit_move(king,king.coordinate + Vector2i(0,1)), "trigger release"): return
		if not check(model.has_pending_reaction(), "missing release"): return
		done.ok = await model.submit_reaction_selection(target)
	else:
		done.ok = await model.submit_active_ability(model.get_king(model.current_turn),target)


func probe(item: Dictionary) -> Dictionary:
	label = item.id
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	model.forced_pass_delay_seconds = 0
	root.add_child(model)
	if not check(model.load_position(ChessPositionCodec.from_dictionary(item.position).position), "import"): return {}
	var cpu: ChessCpuPlayer = Original.new() if item.fault=="original" else Candidate.new()
	cpu.model = model
	root.add_child(cpu)
	cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL,item.owner)
	cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
	var prompts := []
	var choices := []
	model.authoritative_selection_committed.connect(func(kind,option):
		if kind==&"promotion": choices.append(String(option)))
	var on_prompt := func(pawn,_options):
		prompts.append(pawn.color)
		match item.fault:
			"cancel": cpu.cancel_pending_schedule()
			"disable": cpu.configure(false,item.owner)
			"side": cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL,model.get_other_color(item.owner))
			"brain": cpu.set_brain(ChessCpuPlayer.BrainKind.LEMAY)
			"seed": cpu.set_random_seed(42)
	model.promotion_selection_requested.connect(on_prompt)
	var done := {}
	drive(model,item.forced,Vector2i(item.rank,4),done)
	for i in 4: await process_frame
	var withheld := not model.pending_promotion.is_empty()
	check(prompts == [item.owner], "wrong pawn")
	check(withheld == (item.fault != "normal"), "unexpected controller answer")
	if withheld:
		check(choices.is_empty() and done.is_empty(), "stale choice")
		check(model.submit_promotion_selection(&"rook"), "prompt lost")
		await process_frame
	check(choices == ["rook" if withheld else "queen"], "wrong selection")
	check(done.get("ok",false) and model.is_settled(), "unfinished action")
	cpu.free()
	model.free()
	return {"id":item.id, "withheld":withheld, "choices":choices, "owner":prompts.front() if prompts else ""}


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var rows := []
	for item in JSON.parse_string(FileAccess.get_file_as_string(args[1])):
		rows.append(await probe(item))
	for message in errors: printerr("INVALID ",message)
	if not errors.is_empty():
		quit(1)
		return
	var file := FileAccess.open(args[2],FileAccess.WRITE)
	file.store_string(JSON.stringify(rows))
	file.close()
	quit(0)
