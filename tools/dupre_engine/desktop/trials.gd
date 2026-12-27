extends "res://tools/dupre_native/wraith/display/clock.gd"
## Exercise the developer scene via real buttons and the real model. Keep all
## board expectations and alternative lines in the external grader.


func exercise() -> void:
	if not check(box.availability.is_empty(),box.availability): return
	if not check(box.game.black_cpu_player==box.workers.black and box.game.white_cpu_player==box.regular.white
			and not box.workers.black.balanced and box.ai_brain_options.black.get_selected_id()==Preview.EXPERIMENT,
			"unexpected default CPU"): return
	for side in Preview.SIDES:
		if not check(box.model.get_king(side).get_position_type_id()==&"classic_king","opening"): return
		var menu: OptionButton = box.ai_brain_options[side]
		if not check(menu.get_item_count()==5 and not menu.is_item_disabled(menu.get_item_index(Preview.BALANCED)),
				"missing brain"): return
	await snapshot("entry")
	options = JSON.parse_string(FileAccess.get_file_as_string(folder+"/options.json"))
	begin("idle")
	for i in 65: await process_frame
	phase = ""
	for key in options.order:
		if key.begins_with("start/"):
			await fresh(key)
		else:
			await load_board(key)
		for side in Preview.SIDES:
			if not box.ai_sides[side]: box.ai_side_buttons[side].pressed.emit()
			var balanced: bool = side in options.balanced.get(key,[])
			select_brain(side,Preview.BALANCED if balanced else Preview.EXPERIMENT)
			if not check(box.workers[side].balanced==balanced,key+" pace"): return
		box.ai_mode_buttons[Mode.MANUAL].pressed.emit()
		box._set_ai_seed(90210)
		box.mode_button.pressed.emit()
		if not check(box.mode==BoardSandbox.Mode.PLAY and box.ai_mode==Mode.MANUAL,key+" setup"): return
		box.model.primary_action_committed.connect(committed)
		for i in int(options.turns.get(key,1)):
			await measure(key,i)
			if not failures.is_empty(): return
			var row: Dictionary = results.back()
			if row.native:
				var balanced: bool = row.action.color in options.balanced.get(key,[])
				if not check(row.info.get("pace")==("balanced" if balanced else "maximum") and
						row.info.get("target")== (1500000 if balanced else 0) and row.info.get("depth_cap")==7,
						key+" attributed wrong pace"): return
		box.model.primary_action_committed.disconnect(committed)
		if key in options.images: await snapshot(key.replace("/","_"))
		await wait_for(effects_done,"effects "+key,20)
