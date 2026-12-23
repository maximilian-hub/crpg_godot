extends "res://tools/test_dupre_win_probe.gd"
## Exercise the original denial and cutoff suite on the combined ladder.
const Combined := preload("res://tools/dupre_combined_probe.gd")


func engine(order := "native") -> WinLadder:
	var e := Combined.PromotionLadder.new()
	e.depth_limit = 2
	e.terminal_distance = true
	e.order = order
	e.assumptions = Backend.Assumptions.new()
	e.verify_immediate = true
	e.charge_all_choices = true
	return e


func mixed_budget(s: ChessCoreState) -> void:
	label = "win beside a promotion"
	var n := ClassicChessCore.legal_actions(s,s.current_turn).size()
	for order in ["native","tactical"]:
		for clock in [false,true]:
			for limit in range(n,n+7):
				var e := engine(order)
				if clock:
					e.after_step = func(search,_step):
						if search.resolutions==limit: search.deadline = 0
				else: e.work_limit = limit
				var r := e.run(s)
				var completed := limit>n+4 if clock else limit>=n+4
				var certified := limit>n+5 if clock else limit>=n+5
				check(r.resolutions==mini(n+5,limit),"miscounted choices or replay")
				check((r.verification=="won")==certified,"early verification")
				check(r.depth==int(completed) and r.attempted==1,"late depth credit")
				check(r.stop==("" if certified else ("clock" if clock else "work")),"wrong cutoff")
				if completed:
					check(r.promotion_work.choices==4 and r.policy_choices==0,"missing option")
					check(r.iterations[0].resolutions==n+4 and r.value==999999,"missing first depth")


func policy_budget(s: ChessCoreState) -> void:
	label = "unresolved grant"
	var costs := []
	var e := engine()
	e.after_step = func(search,step):
		if step.status==PENDING: costs.append(search.resolutions)
	var full := e.run(s)
	check(full.depth==2 and full.verification=="none","forecast was certified")
	check(full.policy_choices==costs.size() and full.policy_choices==full.promotion_work.choices,
			"uncharged policy choice")
	if not _require(not costs.is_empty(),"missing grant"): return
	for cap in [costs[0],costs[0]+1]:
		var limited := engine()
		limited.work_limit = cap
		var r := limited.run(s)
		check(r.resolutions==cap and r.stop=="work","grant over budget")
		check(r.policy_choices==cap-costs[0] and r.verification=="none","billed unplayed grant")


func _new_cpu() -> ChessCpuPlayer:
	return Combined.PromotionCpu.new()


func fresh() -> WinLadder:
	var e := engine()
	e.depth_limit = depth
	return e


func consecutive(panel: Dictionary) -> void:
	label = "two different pawns"
	var pos := boards._board([["classic_king","white",7,7],["pawn","white",1,1],
		["pawn","white",1,4],["classic_king","black",4,2]])
	pos.pieces[3].stunned = true
	pos.pieces[3].stun_timer = 5
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	model.forced_pass_delay_seconds = 0
	root.add_child(model)
	check(model.load_position(pos),"initial position")
	depth = 1
	var cpu := _cpu(model,"white") as Combined.PromotionCpu
	var ai := cpu.brain as Challenger
	ai.engine_factory = fresh
	ai.max_book_moves = 0
	ai.max_reply_leaves = 840
	ai.think_budget_msec = -1
	var ids := []
	for i in 2:
		var old := ai.engine
		var thought = await cpu.think()
		if not _require(thought!=null and cpu.planned.get("promotion")=="queen","missing promotion"): break
		check(ai.engine!=old and ai.measurement.promotion_work.choices==(2-i)*4,"counter leaked")
		var pawn: String = cpu.planned.piece_id
		check(pawn not in ids,"reused first pawn")
		ids.append(pawn)
		check(await cpu.execute_thought(),"failed to promote")
		await process_frame
		check(cpu.intent.is_empty() and cpu.planned.is_empty() and model.is_settled(),"stale plan")
		check(ai.previous_own_actions.has(pawn) and ai.previous_own_actions.has(ids[0]),"lost action history")
	check(ids.size()==2 and model.board[0][1].type=="queen" and model.board[0][4].type=="queen",
			"expected two promoted queens")
	label = "new game after a canceled decision"
	depth = 3
	check(model.load_position(ClassicChessCore.export_position(_decode(panel.knight_white.position))),"reset")
	await cpu.think()
	check(cpu.planned.get("promotion")=="knight" and ai.measurement.verification=="none","missing knight")
	cpu.cancel_pending_schedule()
	check(not await cpu.execute_thought() and cpu.planned.is_empty(),"canceled plan executed")
	check(model.load_position(ClassicChessCore.export_position(_decode(panel.race.position))),"replace board")
	ai.think_budget_msec = 0
	await cpu.think()
	check(ai.measurement.stop=="clock" and ai.measurement.depth==0,"deadline not enforced")
	ai.engine.veto["previous"] = true
	ai.think_budget_msec = -1
	ai.max_reply_leaves = 16
	await cpu.think()
	check(ai.engine.veto.is_empty() and ai.measurement.verification=="won" and
			ai.engine.resolutions==16 and cpu.planned.is_empty(),"stale search state")
	check(await cpu.execute_thought() and model.battle_result=="white","fresh decision failed")
	cpu.free()
	active = null
	model.dispose_owned_state()
	model.free()


func _run() -> void:
	var panel: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	for side in ["white","black"]:
		boundaries(side)
		policy_budget(_decode(panel["grant_"+side].position))
	denials()
	mixed_budget(_decode(panel.race.position))
	await consecutive(panel)
	boards.free()
	for error in errors: printerr("INVALID ",error)
	print("Combined checks ",checks,", failures ",errors.size())
	quit(0 if errors.is_empty() else 1)
