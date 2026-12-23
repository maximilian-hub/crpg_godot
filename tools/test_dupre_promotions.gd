extends "res://tools/dupre_promotion_probe.gd"
## Independent, deliberately unpruned search and CPU lifecycle checks.
const Census := preload("res://tools/dupre_repeat_census.gd")
var checks := 0
var transitions := 0
var minimizing_prompts := 0


func check(ok: bool, reason: String) -> void:
	checks += 1
	_require(ok,reason)


func engine(limit: int) -> PromotionLadder:
	var e := PromotionLadder.new()
	e.order = "tactical"
	e.depth_limit = limit
	e.terminal_distance = true
	e.assumptions = Backend.Assumptions.new()
	return e


func reference(s: ChessCoreState, e: PromotionLadder, ply: int, values: Dictionary) -> float:
	if ply==e.depth_limit or s.battle_over: return e.score(s,ply)
	var maximize := s.current_turn==e.perspective
	var best := -INF if maximize else INF
	for action in ClassicChessCore.legal_actions(s,s.current_turn):
		var step := ClassicChessCore.resolve_action(s,action,false)
		transitions += 1
		var options := [null]
		if step.status==PENDING:
			if not _require(step.choice.kind==&"promotion" and step.choice.piece_id==action.piece_id,
					"unexpected secondary decision"): return 0
			options.assign(step.choice.options)
			if not maximize: minimizing_prompts += 1
		for option in options:
			var end := step
			var descriptor := Desc.descriptor(action)
			if option!=null:
				end = ClassicChessCore.resolve_choice(step.state,option,false)
				transitions += 1
				descriptor["promotion"] = String(option)
			if not _require(end.status==OK_STEP,"unsettled oracle"): return 0
			var score := reference(end.state,e,ply+1,values)
			if ply==0: values[JSON.stringify(descriptor)] = score
			best = maxf(best,score) if maximize else minf(best,score)
	return best


func parity(s: ChessCoreState, limit: int) -> void:
	var snapshot := Census.state_bytes(s)
	var base := engine(limit)
	base.perspective = s.current_turn
	var values := {}
	var expected := reference(s,base,0,values)
	for reverse in [false,true]:
		for exact in [false,true]:
			var e := engine(limit)
			e.reverse_options = reverse
			e.exact_roots = exact
			var r := e.run(s)
			check(r.status=="completed" and r.depth==limit,"did not finish")
			check(r.value==expected and values.get(JSON.stringify(r.line[0]))==expected,"wrong best move")
			check(e.prompts>0 and e.choices+e.pruned==4*e.prompts,"choice work")
			for row in r.root_rows:
				var score = values.get(JSON.stringify(row.action))
				check(score!=null,"unrecognized promotion route")
				if exact: check(row.bound=="exact","root was not exact")
				if row.bound=="exact": check(score==row.value,"wrong exact root")
				else: check(row.bound=="upper" and score<=row.value,"invalid bound")
				# The best option on that route must be accounted for even if
				# an earlier root already beat the whole move.
				var primary: Dictionary = row.action.duplicate()
				if primary.erase("promotion"):
					var best := -INF
					for option in ClassicChessCore.PROMOTION_OPTIONS:
						var key := JSON.stringify(primary.merged({"promotion":String(option)}))
						best = maxf(best,values[key])
					check(best<=row.value and (row.bound!="exact" or best==row.value),"lost a better option")
			check(snapshot==Census.state_bytes(s),"mutated parent")


func interrupt(s: ChessCoreState) -> void:
	var full := engine(3)
	var cuts := []
	full.after_step = func(e,step):
		if step.status==PENDING and step.choice.kind==&"promotion":
			cuts.append(e.resolutions)
	var complete := full.run(s)
	for d in [0,1,2]:
		var first := 0 if d==0 else int(complete.iterations[d-1].resolutions)
		var last := int(complete.iterations[d].resolutions)
		var inside := cuts.filter(func(n): return n>first and n<last)
		if not _require(not inside.is_empty(),"no prompt in depth"): continue
		for cap in [inside[0],inside[0]+1]:
			for clock in [false,true]:
				var e := engine(3)
				if clock:
					e.after_step = func(search,_step):
						if search.resolutions==cap: search.deadline=0
				else: e.work_limit = cap
				var r := e.run(s)
				check(r.stop==("clock" if clock else "work") and r.resolutions==cap,"budget")
				check(r.depth==d and r.attempted==d+1,"partial depth counted")
				if d==0:
					check(r.value==null and not r.line[0].has("promotion"),"leaked unfinished option")
				else:
					check(r.line==complete.iterations[d-1].line and r.value==complete.iterations[d-1].score,
						"did not retain previous move and option")


func capture_on_last_rank(s: ChessCoreState) -> void:
	var copy := s.copy()
	var target := Vector2i(0 if s.current_turn=="white" else 7,0)
	for piece in copy.pieces:
		if piece.is_king() and piece.color!=copy.current_turn: copy.move_piece(piece,target)
	var r := engine(2).run(copy)
	check(r.line.size()==1 and r.value==999999 and r.line[0].target==[target.x,target.y],
		"winning last-rank capture")
	check(not r.line[0].has("promotion"),"game already ended before promotion")


func lifecycle(s: ChessCoreState) -> void:
	enabled = true
	depth = 2
	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	model.diagnostic_logging_enabled = false
	model.forced_pass_delay_seconds = 0
	root.add_child(model)
	var pos := ClassicChessCore.export_position(s)
	check(model.load_position(pos),"model initialization")
	var cpu := _cpu(model,s.current_turn) as PromotionCpu
	var ai := cpu.brain as Challenger
	ai.max_book_moves = 0
	ai.max_reply_leaves = 840
	ai.think_budget_msec = -1
	for change in ["piece","path","side","revision","cancel","clear","rebuild"]:
		var old := ai.engine
		var thought = await cpu.think()
		check(ai.engine!=old,"reused previous search")
		if not _require(thought!=null and cpu.planned.get("promotion")=="knight","missing plan"): break
		match change:
			"piece": cpu.planned.piece_id = "wrong"
			"path": cpu.planned.path = [[4,4]]
			"side": thought.color = "black"
			"revision": thought.model_revision -= 1
			"cancel": cpu.cancel_pending_schedule()
			"clear": cpu.clear_thought()
			"rebuild": check(model.load_position(pos),"board replacement")
		check(not await cpu.execute_thought(),"executed stale "+change)
		check(cpu.intent.is_empty() and model.is_settled(),"leaked intent "+change)
	# The signal fires while the board is waiting. Cancel before the queued
	# response runs. The same outstanding prompt must fall back to a queen.
	var events := []
	model.promotion_selection_requested.connect(func(pawn,options):
		events.append(cpu.applicable(pawn,options))
		check(not cpu.applicable(pawn,[&"queen"]),"unavailable option")
		check(not cpu.applicable(model.board[7][7],options),"unrelated piece")
		cpu.cancel_pending_schedule(),CONNECT_ONE_SHOT)
	await cpu.think()
	check(cpu.planned.get("promotion")=="knight","wrong choice before cancellation")
	check(await cpu.execute_thought(),"canceled pending option")
	await process_frame
	check(events==[true] and cpu.intent.is_empty() and model.board[0][1].type=="queen",
		"stale queued option reached the board")
	for mode in ["unrelated","ryck","lemay","dupre"]:
		check(model.load_position(pos),"reset "+mode)
		if mode=="unrelated":
			await cpu.think()
			check(cpu.planned.get("promotion")=="knight","unrelated action requires an active plan")
		else: cpu.set_brain({"ryck":ChessCpuPlayer.BrainKind.RYCK,"lemay":ChessCpuPlayer.BrainKind.LEMAY,
				"dupre":ChessCpuPlayer.BrainKind.DUPRE}[mode])
		var pawn: ModelPiece = model.board[1][1]
		check(await model.submit_move(pawn,Vector2i(0,1)),"unplanned move")
		# The awaiting move resumes inside the CPU's deferred submission.
		await process_frame
		check(model.board[0][1].type=="queen","unplanned promotion "+mode)
	cpu.free()
	model.dispose_owned_state()
	model.free()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var panel: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	for name in ["knight_white","knight_black","queen_white","queen_black","escape_white","escape_black","promotion"]:
		label = name
		var s := _decode(panel[name].position)
		parity(s,4 if name=="promotion" else 3)
		if name.begins_with("knight"):
			interrupt(s)
			capture_on_last_rank(s)
		if name=="knight_white": await lifecycle(s)
	check(minimizing_prompts>0,"no opponent promotions")
	for error in errors: printerr("INVALID ",error)
	print("Promotion controls ",checks,", exhaustive transitions ",transitions,
			", opponent prompts ",minimizing_prompts,", failures ",errors.size())
	quit(0 if errors.is_empty() else 1)
