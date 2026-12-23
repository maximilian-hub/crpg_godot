extends SceneTree
## Observe the main scene selected by Play Experimental Dupre.command.
## Exercise the real reset menus without writing a game to saved_matches.
var box
var failures := []
var report := {}


func _initialize() -> void:
	call_deferred("_run")


func check(ok: bool, reason: String) -> bool:
	if not ok:
		failures.append(reason)
		printerr("INVALID ",reason)
	return ok


func _run() -> void:
	for i in 8: await process_frame
	box = current_scene
	if check(box != null and OS.get_cmdline_user_args().size()==1,"Missing launcher scene or type"):
		await exercise(OS.get_cmdline_user_args()[0])
	if failures.is_empty(): print("MIRROR CHECK ",JSON.stringify(report))
	quit(0 if failures.is_empty() else 1)


func armies(king: StringName) -> bool:
	for side in ["white","black"]:
		if box.model.get_king(side).get_position_type_id()!=king: return false
	return true


func exercise(name_text: String) -> void:
	var king := StringName(name_text+"_king")
	var title: Label = box.status.get_parent().get_child(0)
	if not check(box.availability.is_empty() and title.text=="DUPRÉ TEST · "+name_text.to_upper(),
			"Preview unavailable or wrong build"): return
	if not check(box.mode==BoardSandbox.Mode.EDIT and armies(&"classic_king") and
			box.ai_mode==ChessCpuPlayer.ExecutionMode.AUTO and box.ai_sides=={"white":false,"black":true}
			and box.selected.black and box.game.black_cpu_player==box.workers.black and
			box.status.text=="Black · 5 ply · 7 s max" and box.summary.text=="Press P to play",
			"Unexpected Classic defaults"): return
	report = {"scene":box.scene_file_path,"title":title.text,"status":box.status.text,
			"defaults":"classic","kings":box.KINGS,"mirror":king,"rendered":DisplayServer.get_name()!="headless"}
	var selected := 0
	for menu: OptionButton in box.find_children("*","OptionButton",true,false):
		if not menu.is_visible_in_tree() or menu.disabled or menu.item_count==0 or menu.get_item_text(0)!="Random king":
			continue
		for i in menu.item_count:
			if menu.get_item_metadata(i)==king:
				menu.select(i)
				menu.item_selected.emit(i)
				selected += 1
				break
	if not check(selected==2 and not box.reset_button.disabled,"Army selectors"): return
	box.reset_button.pressed.emit()
	if not check(armies(king) and box.history.cursor==0 and not box.mode_button.disabled,"Reset"): return
	box.mode_button.pressed.emit()
	if not check(box.mode==BoardSandbox.Mode.PLAY and box.game_controller.is_player_controlled("white"),
			"White should be human"): return
	await box.game_controller._on_square_clicked(Vector2i(6,4))
	await box.game_controller._on_square_clicked(Vector2i(4,4))
	var end := Time.get_ticks_msec()+16000
	while Time.get_ticks_msec()<end and (box.history.cursor<2 or not box.model.is_settled()
			or box.game_controller.is_input_locked):
		await process_frame
	if not check(box.history.cursor==2 and box.model.is_settled() and box.model.current_turn=="white" and
			box.game_controller.is_player_controlled("white") and not box.game_controller.is_input_locked,
			"Missing reply or stale input lock"): return
	var reply: Dictionary = box.history.metadata[2]
	var info: Dictionary = reply.ai.get("native_preview",{})
	if not check(box.history.metadata[1].ai.is_empty() and reply.ai.brain_id=="dupre_experimental" and
			info.get("player")=="worker" and info.get("release")==box.identification.release and
			info.get("depth")==5 and info.get("elapsed_us")<=7000000 and info.get("fallback")=="" and
			reply.action.color=="black" and box.summary.text.begins_with("Black · Test · 5 ply · "),
			"Unexpected reply or player label"): return
	for i in [1,2]: box.active_record.set_frame_report(i,{},"Mirror test")
	var data := ChessGameRecordCodec.to_dictionary(box._record_from_history())
	var copy := ChessGameRecordCodec.from_dictionary(JSON.parse_string(JSON.stringify(data)))
	if not check(copy.record!=null and copy.record.flagged_frames()==[1,2] and
			copy.record.frames[1].ai.is_empty() and copy.record.frames[2].ai.native_preview==
			JSON.parse_string(JSON.stringify(info)),"Record lost flags or ownership"): return
	report.merge({"first":box.history.metadata[1].action,"reply":reply.action,"decision":info,
			"summary":box.summary.text,"flags":copy.record.flagged_frames(),"human":box.model.current_turn})
