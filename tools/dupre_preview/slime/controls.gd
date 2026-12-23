extends "res://tools/dupre_native/slime_desktop/check.gd"
## The release runner redirects the inherited exercise to the actual packaged scene.


func mixed(side: String, kind: int, mover: bool) -> void:
	var key := "hostile."+side
	var other := "black" if side=="white" else "white"
	await setup(key,Mode.MANUAL,Preview.SIDES)
	var plain := other if mover else side
	select_brain(plain,kind)
	var regular: ChessCpuPlayer = box.regular[plain]
	if not check(regular.is_enabled and not box.workers[plain].is_enabled and
			regular.brain_kind==kind,"wrong regular player"): return
	if mover: regular.brain.think_budget_msec = 500
	var name_text := regular.get_brain_name()
	press(box.step_button)
	if not await wait_for(func(): return box.history.cursor==1 and box.model.is_settled(),
			"stalled "+plain+" "+name_text+" "+key,18): return
	var frame: Dictionary = box.history.metadata[1]
	var info: Dictionary = frame.ai.get("native_preview",{})
	check(info.is_empty() if mover else info.get("player")=="worker",key+" primary attribution")
	print("MIX ",name_text," ",frame.action," ",frame.selections)
	if not check(frame.selections.size()>=3,key+" missing reactions"): return
	for i in 3:
		var answer: Dictionary = frame.selections[i]
		check(answer.owner==side and answer.controller==("dupre_experimental" if mover else name_text) and
			answer.kind==("split" if i<2 else "engulf_release"),key+" wrong responder")
	if frame.selections.size()==4:
		var last: Dictionary = frame.selections[3]
		check(last.owner==other and last.controller==(name_text if mover else "dupre_experimental")
			and last.kind=="promotion",key+" promotion")
	results.append({"mixed":key,"regular":name_text,"mover":mover,"selections":frame.selections})


func continue_play() -> void:
	# The human takeover has settled. Give both colors back to Manual,
	# prepare a fresh decision and verify that no old ticket executes.
	if not check(box.ai_mode==Mode.DISABLED and box.model.is_settled(),"Off after takeover"): return
	press(box.ai_mode_buttons[Mode.MANUAL])
	var side := box.model.current_turn
	press(box.think_button)
	if not await wait_for(func(): return box.workers[side].last_thought!=null,"fresh Manual thought"): return
	check(box.history.cursor==1,"Manual moved before Execute")
	press(box.execute_button)
	if not await wait_for(func(): return box.history.cursor==2 and box.model.is_settled(),"manual restart"): return
	verify(2,side)
	results.back().id = "manual_after_human"


func exercise() -> void:
	if not check(box.availability.is_empty() and box.identification.has("release"),"wrong release"): return
	for cpu in box.workers.values():
		cpu.thinking_changed.connect(clock_start)
		cpu.thought_changed.connect(thought_ready)
	await human_game()
	if not failures.is_empty(): return
	for side in Preview.SIDES:
		for kind in [ChessCpuPlayer.BrainKind.DUPRE,ChessCpuPlayer.BrainKind.LEMAY,ChessCpuPlayer.BrainKind.RYCK]:
			await mixed(side,kind,false)
			if not failures.is_empty(): return
		await mixed(side,ChessCpuPlayer.BrainKind.DUPRE,true)
		if not failures.is_empty(): return
	await takeover("second")
	if not failures.is_empty(): return
	for key in ["knight_black","grant_white"]:
		await win(key)
		if not failures.is_empty(): return
	await handover(true)
	if failures.is_empty(): await handover(false)
	for i in 20: await process_frame
