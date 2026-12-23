extends SceneTree
## Lab-only interruptions through the real CPU and authoritative board.
const Cpu := preload("res://tools/dupre_native/worker/cpu.gd")
const Ticket := Cpu.Ticket
var errors := []
var label := ""
var actions := 0
var choices := 0


func _initialize() -> void:
	call_deferred("_run")


func check(ok: bool, message: String) -> bool:
	if not ok: errors.append(label+" "+message)
	return ok


func _run() -> void:
	var config := OS.get_environment("DUPRE_WORKER_EXTENSION")
	if not config.is_empty() and GDExtensionManager.load_extension(config)!=GDExtensionManager.LOAD_STATUS_OK:
		quit(1)
		return
	var args := OS.get_cmdline_user_args()
	var rows := []
	for item in JSON.parse_string(FileAccess.get_file_as_string(args[1])):
		label = item.id
		actions = 0
		choices = 0
		var model := ChessBoardModel.new()
		model.startup_mode = ChessBoardModel.StartupMode.EMPTY
		model.diagnostic_logging_enabled = false
		model.forced_pass_delay_seconds = 0
		root.add_child(model)
		var pos := ChessPositionCodec.from_dictionary(item.position).position as ChessPosition
		if not check(model.load_position(pos),"import"): break
		var cpu := Cpu.new()
		cpu.model = model
		root.add_child(cpu)
		cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL,model.current_turn)
		cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
		cpu.set_random_seed(90210)
		cpu.brain.think_budget_msec = int(item.ms)
		model.primary_action_committed.connect(func(_a): actions += 1)
		model.authoritative_selection_committed.connect(func(_k,_o): choices += 1)
		var result := await exercise(cpu,item)
		result.merge({"id":label,"actions":actions,"choices":choices})
		rows.append(result)
		cpu.free()
		model.free()
		if not config.is_empty() and item.fault!="unload":
			check(Ticket.command("idle")=="idle","worker still active")
	for message in errors: printerr("INVALID ",message)
	if not errors.is_empty():
		quit(1)
		return
	var file := FileAccess.open(args[2],FileAccess.WRITE)
	file.store_string(JSON.stringify(rows))
	file.close()
	quit(0)


func observe(cpu: Cpu, result: Dictionary) -> void:
	result["thought"] = await cpu.think()


func submit(cpu: Cpu, result: Dictionary) -> void:
	result["accepted"] = await cpu.execute_thought()


func interrupt(cpu: Cpu, fault: String) -> Dictionary:
	var model := cpu.model
	var before := model.capture_position()
	var result := {}
	observe(cpu,result)
	var job := cpu.ticket
	var token := job.token
	var start := Time.get_ticks_usec()
	while Ticket.command("state "+token)=="pending" and Time.get_ticks_usec()-start<500000:
		await process_frame
	if not check(Ticket.command("state "+token)=="searching","no resolved child before interruption"): return {}
	check(await cpu.think()==null and job==cpu.ticket,"overlapping think")
	check(Ticket.command("start {}")=="busy","overlapping job")
	var began := Time.get_ticks_usec()
	match fault:
		"restart": check(model.load_position(before),"restart failed")
		"revision": model.position_revision += 1
		"disable": cpu.configure(false,cpu.controlled_color)
		"side": cpu.configure_mode(ChessCpuPlayer.ExecutionMode.MANUAL,model.get_other_color(cpu.controlled_color))
		"brain": cpu.set_brain(ChessCpuPlayer.BrainKind.DUPRE)
		"seed": cpu.set_random_seed(90211)
		"exit": root.remove_child(cpu)
		"cancel","replace": cpu.cancel_pending_schedule()
		_: check(false,"unknown interruption")
	var replacement := {}
	if fault=="replace":
		# Do not wait for the old thread to drain before resubmitting.
		cpu.brain.max_reply_leaves = 840
		observe(cpu,replacement)
		check(cpu.ticket!=job and not cpu.ticket.token.is_empty(),"replacement was not accepted")
		check(Ticket.command("cancel "+token)=="stale","old token cancelled replacement")
	while Time.get_ticks_usec()-began<500000 and (not result.has("thought") or Ticket.command("idle")!="idle"):
		await process_frame
	var elapsed := Time.get_ticks_usec()-began
	check(job.cancelled and result.has("thought") and result.thought==null and not cpu.is_thinking,"stale completion")
	check(Ticket.command("take "+token)=="stale","old result survived")
	check(actions==0 and choices==0,"cancelled plan submitted")
	check(ChessPositionCodec.to_dictionary(before)==ChessPositionCodec.to_dictionary(model.capture_position()),"mutation")
	if fault=="replace":
		check(replacement.get("thought")!=null and cpu.ticket.actual=="worker" and
			cpu.ticket.forecast.resolutions==840 and await cpu.execute_thought(),"failed replacement")
	else:
		check(cpu.last_thought==null and not await cpu.execute_thought(),"stale thought")
	return {"drain_us":elapsed}


func exercise(cpu: Cpu, item: Dictionary) -> Dictionary:
	var model := cpu.model
	var fault: String = item.fault
	if fault=="unload":
		# No CPU owns this last job. Exercise GDExtension scene shutdown.
		var token := Ticket.command("start "+JSON.stringify({"position":item.position,"ms":7000,
			"depth":5,"witness":true,"work":-1}))
		while Ticket.command("state "+token)=="pending": await process_frame
		check(Ticket.command("state "+token)=="searching","no live job at shutdown")
		var began := Time.get_ticks_usec()
		var status := GDExtensionManager.unload_extension(OS.get_environment("DUPRE_WORKER_EXTENSION"))
		check(status==GDExtensionManager.LOAD_STATUS_OK and not ClassDB.class_exists(Ticket.PROBE),"unload failed")
		return {"active":true,"unload_us":Time.get_ticks_usec()-began}
	if fault in ["restart","revision","disable","side","brain","seed","exit","cancel","replace"]:
		return await interrupt(cpu,fault)
	if fault in ["auto","auto_cancel"]:
		cpu.configure(true,cpu.controlled_color)
		for i in 350:
			await process_frame
			if actions or (fault=="auto_cancel" and cpu.is_thinking): break
		if fault=="auto_cancel":
			check(cpu.is_thinking,"did not auto-start")
			cpu.configure(false,cpu.controlled_color)
			await process_frame
			check(actions==0 and choices==0 and cpu.last_thought==null and not cpu.is_thinking,"auto disable")
		else:
			check(actions==1 and cpu.ticket.actual=="worker" and model.current_turn!=cpu.controlled_color,"auto execution")
		return {"side":cpu.controlled_color}
	var start := Time.get_ticks_usec()
	var thought: ChessAiThought
	if fault=="late":
		# Move the deadline forward *after* submission. Stall delivery until
		# the next game-loop tick. A ready result must be discarded too.
		var done := {}
		observe(cpu,done)
		var ticket := cpu.ticket
		check(not ticket.token.is_empty(),"late request not started")
		ticket.deadline = Time.get_ticks_usec()
		await process_frame
		await process_frame
		thought = done.get("thought")
	else:
		thought = await cpu.think()
	var elapsed := Time.get_ticks_usec()-start
	if not check(thought!=null,"no decision"): return {}
	var job := cpu.ticket
	var details: Dictionary = thought.search_profile.native_preview
	check(details.player==job.actual and details.fallback==job.reason,"unreported player")
	var row := {"player":job.actual,"fallback":job.reason,"depth":details.depth,"stop":details.stop,"elapsed_us":elapsed}
	if fault in ["missing","expired","unsupported","descendant","short","late"]:
		var expected: String = {"expired":"deadline","descendant":"unsupported","short":"","late":"deadline"}.get(fault,fault)
		check(job.reason==expected and job.actual==("worker" if fault=="short" else "emergency"),"wrong fallback")
		if fault=="short": check(details.stop=="clock" and details.depth>0 and details.depth<5,"no completed prefix")
		if fault=="expired": check(job.calls==0,"expired job launched")
		if fault=="descendant": check(job.calls==1 and not job.forecast.has("line"),"salvaged unsupported branch")
		check(await cpu.execute_thought() and actions==1,"legal fallback failed")
		return row
	if fault in ["cancel_prompt","disable_prompt","cancel_grant"]:
		var promotion := fault!="cancel_grant"
		if promotion: check(job.selected.promotion=="knight","expected knight")
		var disrupt := func(_piece,_options):
			if fault=="disable_prompt": cpu.configure(false,cpu.controlled_color)
			else: cpu.cancel_pending_schedule()
		if promotion: model.promotion_selection_requested.connect(disrupt,CONNECT_ONE_SHOT)
		else: model.movement_type_selection_requested.connect(func(_k,p,o): disrupt.call(p,o),CONNECT_ONE_SHOT)
		var result := {}
		submit(cpu,result)
		await process_frame
		await process_frame
		check(job.cancelled and actions==1 and choices==0 and result.is_empty(),"cancelled prompt answered")
		row["stale_answers"] = choices
		# The action had already begun. An independent test owner must resolve
		# its pending prompt, just as a human would after a controller change.
		if promotion: check(model.submit_promotion_selection(&"rook"),"prompt lost")
		else: check(model.submit_movement_type_grant(&"bishop"),"grant lost")
		await process_frame
		check(result.get("accepted",false) and choices==1,"prompt did not settle")
		return row
	match fault:
		"route":
			var bad := job.selected.duplicate(true)
			bad.path[0][0] += 0.25
			check(job.lookup(bad)==null,"rounded landing")
			job.selected.path.append([-1,-1])
		"thought": thought.path.append(Vector2i(-1,-1))
		"actor": job.selected.color = model.get_other_color(cpu.controlled_color)
		"piece": job.selected.piece_id = "missing"
		"promotion": job.selected.promotion = "king"
		"stale": check(model.load_position(model.capture_position()),"reload failed")
		"drop": cpu.cancel_pending_schedule()
		"clear": cpu.thought_changed.connect(func(_v): cpu.configure(false,cpu.controlled_color),CONNECT_ONE_SHOT)
		_: check(false,"unknown fault")
	check(not await cpu.execute_thought() and actions==0 and choices==0,"invalid plan executed")
	return row
