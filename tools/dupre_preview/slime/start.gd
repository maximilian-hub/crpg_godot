extends SceneTree
## Exercise the same army selectors and reset a player uses for a fresh Slime mirror.
const Scene := preload("res://tools/dupre_preview/slime/preview.tscn")
const Preview := preload("res://tools/dupre_preview/slime/preview.gd")


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var box: Preview = Scene.instantiate()
	root.add_child(box)
	for i in 8: await process_frame
	var selected := 0
	for menu: OptionButton in box.find_children("*","OptionButton",true,false):
		if not menu.is_visible_in_tree() or menu.disabled or menu.item_count==0 or menu.get_item_text(0)!="Random king":
			continue
		for i in menu.item_count:
			if menu.get_item_metadata(i)==&"slime_king":
				menu.select(i)
				menu.item_selected.emit(i)
				selected += 1
				break
	if selected!=2 or box.reset_button.disabled or not box.availability.is_empty():
		printerr("INVALID army selectors ",selected," ",box.availability)
		quit(1)
		return
	box.reset_button.pressed.emit()
	for side in Preview.SIDES:
		if box.model.get_king(side).get_position_type_id()!=&"slime_king":
			printerr("INVALID reset ",side)
			quit(1)
			return
	box.mode_button.pressed.emit()
	await box.game_controller._on_square_clicked(Vector2i(6,4))
	await box.game_controller._on_square_clicked(Vector2i(4,4))
	var end := Time.get_ticks_msec()+14000
	while box.history.cursor<2 and Time.get_ticks_msec()<end: await process_frame
	if box.history.cursor!=2 or not box.model.is_settled() or not box.history.metadata[1].ai.is_empty():
		printerr("INVALID missing Slime reply")
		quit(1)
		return
	var reply: Dictionary = box.history.metadata[2]
	var info: Dictionary = reply.ai.get("native_preview",{})
	var ok: bool = info.get("player")=="worker" and info.get("release")==box.identification.release and \
		info.get("depth")==5 and info.get("elapsed_us")<=7000000 and info.get("fallback")=="" and \
		reply.action.color=="black" and box.model.current_turn=="white"
	print("SLIME MIRROR ",JSON.stringify({"move":reply.action,"decision":info}))
	box.queue_free()
	for i in 8: await process_frame
	quit(0 if ok else 1)
