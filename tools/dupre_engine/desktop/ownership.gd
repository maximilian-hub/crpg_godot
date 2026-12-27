extends "res://tools/dupre_native/wraith/display/controls.gd"
## Keep the board alive for the entire pursuit. Exercise both directions of
## a pace switch, first with a search running, then with a held Manual result.


func exercise() -> void:
	if not check(box.availability.is_empty(),box.availability): return
	box._set_ai_seed(90210)
	for key in ["search","held","8.white.queen","8.black.queen"]:
		if key.begins_with("8."):
			await pursuit(key)
		else:
			await change(key)
		if not failures.is_empty(): return
		print("OK ",key)


func change(key: String) -> void:
	var side: String = inputs.wraith43.current_turn
	await setup("wraith43",Mode.MANUAL,[side])
	var cpu: Preview.TestCpu = box.workers[side]
	var next_id := Preview.BALANCED if key=="search" else Preview.EXPERIMENT
	var from_id := Preview.EXPERIMENT if key=="search" else Preview.BALANCED
	select_brain(side,from_id)
	press(box.think_button)
	if key=="search":
		var running := func():
			return cpu.is_thinking and cpu.ticket and not cpu.ticket.token.is_empty() and \
					cpu.Ticket.command("state "+cpu.ticket.token)=="searching"
		if not await wait_for(running,"no search",3): return
	elif not await wait_for(func(): return cpu.last_thought!=null,"no comparison"): return
	var old = cpu.ticket
	var token: String = old.token
	if not check(not box.ai_brain_options[side].disabled,"locked selector"): return
	select_brain(side,next_id)
	if not await wait_for(func(): return cpu.Ticket.command("idle")=="idle" and not cpu.is_thinking,"old worker",2): return
	if not check(old.cancelled and not await cpu.execute_thought() and cpu.last_thought==null
			and box.pending_ai.is_empty() and settled(0),key+" stale decision"): return
	if not token.is_empty(): check(cpu.Ticket.command("take "+token)=="stale","old token")
	press(box.step_button)
	if not await wait_for(func(): return settled(1),key+" new action",15): return
	check(cpu.ticket!=old and cpu.balanced==(next_id==Preview.BALANCED),key+" wrong pace")
	capture(key,1)


func pursuit(key: String) -> void:
	var side: String = inputs[key].current_turn
	await setup(key,Mode.MANUAL,[side])
	select_brain(side,Preview.EXPERIMENT if side=="white" else Preview.BALANCED)
	var row := 0 if side=="white" else 7
	begin(key)
	for round_index in 4:
		if not check(box.model.current_turn==side and not box.model.battle_over,"lost before turn"): return
		press(box.step_button)
		if not await wait_for(func(): return settled(2*round_index+1),key+" defender",15): return
		if not check(box.game_controller.is_player_controlled(box.model.current_turn),"no human reply"): return
		var file := 4 if round_index%2==0 else 3
		await box.game_controller._on_square_clicked(Vector2i(row,file))
		await box.game_controller._on_square_clicked(Vector2i(row,7-file))
		if not await wait_for(func(): return settled(2*round_index+2),key+" reply"): return
	phase = ""
	if not check(not box.model.battle_over and box.model.current_turn==side,key+" lost king"): return
	capture(key,8)
	await snapshot(key)
