extends "res://tools/dupre_native/wraith/readiness/scene.gd"
## Use the same Manual Step observer as the headless qualification.
## Count the interval containing commit in the decision, including the return
## to the next frame. Screenshots and record exports are outside sampling.
var commits := []
var returning := false
var stamp := 0


func committed(_action: Dictionary) -> void:
	stamp = Time.get_ticks_usec()
	returning = true


func _tick() -> void:
	super._tick()
	if returning:
		commits.append({"return_us":previous-stamp,"count":metrics[phase].size()})
		returning = false


func exercise() -> void:
	if not check(box.availability.is_empty(),box.availability): return
	options = JSON.parse_string(FileAccess.get_file_as_string(folder+"/options.json"))
	begin("idle")
	for i in 65: await process_frame
	phase = ""
	for key in options.order:
		await load_board(key)
		for side in Preview.SIDES:
			if not box.ai_sides[side]: box.ai_side_buttons[side].pressed.emit()
			if not box.selected[side]: select_brain(side,Preview.EXPERIMENT)
		box.ai_mode_buttons[Mode.MANUAL].pressed.emit()
		box._set_ai_seed(90210)
		box.mode_button.pressed.emit()
		if not check(box.mode==BoardSandbox.Mode.PLAY and box.ai_mode==Mode.MANUAL,key+" setup"): return
		box.model.primary_action_committed.connect(committed)
		for i in int(options.turns.get(key,1)):
			await measure(key,i)
			if not failures.is_empty(): return
		box.model.primary_action_committed.disconnect(committed)
		if key in options.images: await snapshot(key)
		await wait_for(effects_done,"effects "+key,20)


func measure(key: String, index: int) -> void:
	var name := key+"/"+str(index)
	var side := box.model.current_turn
	var cpu := box.game.white_cpu_player if side=="white" else box.game.black_cpu_player
	var native: bool = box.workers[side]==cpu
	var prior = cpu.ticket if native else null
	if not check(not box.step_button.disabled and box.step_button.is_visible_in_tree(),name+" Step locked"): return
	commits.clear()
	await process_frame
	begin(name)
	await observe(key,index)
	if not failures.is_empty(): return
	if returning: await process_frame
	phase = ""
	if not check(commits.size()==1 and not returning,name+" no return frame"): return
	var row: Dictionary = results.back()
	row.merge(commits.front())
	row["status"] = [box.status.text,box.summary.text]
	if native:
		var job = cpu.ticket
		if not check(job!=prior and job.thought!=null and job.token.is_empty(),name+" stale ticket"): return
		row["ticket_us"] = stamp-job.began
		row["submit_us"] = job.sent-job.began
		row["call_us"] = job.forecast.get("call_us",0)
	var who: String = row.info.player
	var visible: bool = box.status.is_visible_in_tree() and box.summary.is_visible_in_tree()
	check(visible and (box.summary.text==box.last_move if native else
			box.summary.text=="Using regular Dupré" and box.status.text=="Unsupported king"),name+" wrong status "+str(row.status))
	print("COMMIT ",name," ",who," ",row.commit_us," us, ",row.status)
