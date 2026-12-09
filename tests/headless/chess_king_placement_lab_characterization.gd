extends Node

const LAB := preload("res://tools/dev_chess_king_placement/chess_king_placement_lab.tscn")

var failures: Array[String] = []


func _ready() -> void:
	var lab = LAB.instantiate()
	add_child(lab)
	await get_tree().process_frame
	var board: ChessBoardView = lab.board
	var ordinary: PieceView = board.get_piece_node(Vector2i(7, 0))
	var ordinary_position := ordinary.position
	var ordinary_scale := ordinary.sprite.scale
	var original: PieceArtProfile = PieceView.PIECE_ART_PROFILES[&"leviathan_king"]
	var original_height := original.display_height
	var original_offset := original.board_offset
	_check(board.get_node("Pieces").get_child_count() == 26, "Both Leviathan armies have 13 pieces")
	_check(lab.kings[0].sprite.texture == original.white_texture and lab.kings[1].sprite.texture == original.reference_texture, "Both team sprites are visible")
	_check(lab.save_button.disabled, "Opening the lab starts with saved values")

	var target_height := 80.0 if original_height != 80.0 else 72.0
	lab.height_control.value = target_height
	lab.x_control.value = 7.0
	lab.y_control.value = -11.0
	var offset := Vector2(7, -11)
	for color in ["white", "black"]:
		board.set_viewing_color(color)
		for king: PieceView in lab.kings:
			var a := king.coordinate
			var center := (board.grid_to_screen(a.x, a.y) + board.grid_to_screen(a.x + 1, a.y + 1)) / 2.0
			_check(king.position.is_equal_approx(center + offset * board.get_world_scale()), "Offset follows the footprint at either seat")
			_check(king.sprite.scale.is_equal_approx(Vector2.ONE * target_height / king.sprite.texture.get_height()), "Sprite scales uniformly to the chosen height")
			for cell in ChessPieceCatalog.footprint(king.model.type, a):
				_check(board.get_piece_node(cell) == king, "All four occupied squares retain one view")
	board.set_viewing_color("white")
	_check(ordinary.position == ordinary_position and ordinary.sprite.scale == ordinary_scale, "Tuning only moves and scales the kings")
	_check(original.display_height == original_height and original.board_offset == original_offset, "Preview edits are isolated from runtime art")
	lab._show_footprints(true)
	var highlighted := 0
	for square in board.get_node("Squares").get_children():
		if square.get_node("Highlight").visible:
			highlighted += 1
	_check(highlighted == 8, "Both footprints are highlighted")
	lab.revert_button.pressed.emit()
	_check(lab.height_control.value == original_height and lab.draft.board_offset == original_offset, "Revert restores the published placement")

	# Exercise the real save button against a disposable copy, including an
	# unrelated grip edit that happened after the lab loaded.
	var temp_path := OS.get_temp_dir().path_join("king-placement-%d.tres" % OS.get_process_id())
	var other_edit := original.duplicate() as PieceArtProfile
	other_edit.grip_anchor += Vector2.ONE
	if ResourceSaver.save(other_edit, temp_path) == OK:
		lab.profile_path = temp_path
		lab.height_control.value = target_height
		lab.x_control.value = offset.x
		lab.y_control.value = offset.y
		lab.save_button.pressed.emit()
		var result := ResourceLoader.load(temp_path, "", ResourceLoader.CACHE_MODE_IGNORE) as PieceArtProfile
		_check(result.display_height == target_height and result.board_offset == offset, "Save persists height and offset")
		_check(result.grip_anchor == other_edit.grip_anchor and result.white_texture == original.white_texture and result.reference_texture == original.reference_texture, "Save preserves other authored fields and texture references")
		_check(lab.save_button.disabled, "Saved values become the new baseline")
		DirAccess.remove_absolute(temp_path)
	else:
		failures.append("Could not create temporary art profile")
	lab.queue_free()
	await get_tree().process_frame
	if failures.is_empty():
		print("KING PLACEMENT LAB CHARACTERIZATION: PASS")
	for failure in failures:
		printerr(failure)
	get_tree().quit(0 if failures.is_empty() else 1)


func _check(condition: bool, message: String) -> void:
	if not condition:
		failures.append(message)
