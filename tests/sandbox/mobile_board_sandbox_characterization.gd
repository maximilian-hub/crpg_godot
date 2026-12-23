extends Node

const SANDBOX := preload("res://scenes/sandbox/board_sandbox.tscn")
const ROUTER := preload("res://scripts/launch_router.gd")


func _ready() -> void:
	# The headless display defaults to 64 x 64, too small for panel hit tests.
	get_window().size = Vector2i(960, 540)
	var failures: Array[String] = []
	var sandbox = SANDBOX.instantiate()
	sandbox.force_mobile_layout_for_testing = true
	seed(137) # The first drag fixture uses a chess pawn.
	add_child(sandbox)
	await get_tree().process_frame
	var model: ChessBoardModel = sandbox.model
	var view: ChessBoardView = sandbox.get_node("ChessGame/CanvasLayer/ChessBoard")

	_check(ROUTER.destination_path(false) == ROUTER.GAME_SCENE_PATH, "normal builds route to the game", failures)
	_check(ROUTER.destination_path(true) == ROUTER.SANDBOX_SCENE_PATH, "sandbox builds route directly to the sandbox", failures)
	_check(sandbox.mobile_root != null and not sandbox.panel.visible, "mobile layout replaces the desktop panel", failures)
	_check(sandbox.record_panel != null and sandbox.record_open_dialog == null and sandbox.record_save_dialog == null, "mobile replay uses native document exchange and omits desktop file dialogs", failures)
	var record_labels := _button_labels(sandbox.record_panel)
	_check("Save Game" in record_labels and "Open Game" in record_labels, "mobile replay exposes file-based save and open actions", failures)
	_check("Paste Game" not in record_labels and "Copy Current Position" not in record_labels and "Copy Report" not in _button_labels(sandbox.report_panel), "mobile sandbox exposes no clipboard exchange controls", failures)
	_check(sandbox.report_panel != null and sandbox.report_panel.anchor_right == 1.0 and sandbox.report_observed_edit.custom_minimum_size.y >= 80.0, "mobile issue reporting uses a full-screen touch-friendly form", failures)
	_check(sandbox.record_panel.get_child(0) is ScrollContainer, "mobile record and replay controls remain scrollable on short screens", failures)
	_check(sandbox.mobile_watch_controls != null and sandbox.mobile_watch_controls.get_child_count() == 4, "mobile replay provides a dedicated four-button watch overlay", failures)
	_check(sandbox.mobile_watch_controls.get_children().all(func(child): return child is Button and (child as Button).text.is_empty() and (child as Button).icon != null), "mobile watch controls use icons instead of text", failures)
	_check(sandbox.piece_skin_option == null and sandbox.piece_scale_spin == null and sandbox.piece_base_x_spin == null and PieceView.standard_skin == PieceView.StandardSkin.CLASSIC, "mobile sandbox omits skin, scale, and base-anchor tuning and keeps Classic artwork", failures)
	_check(sandbox.mode_button.text == "Edit" and sandbox.undo_button.text == "Back" and sandbox.redo_button.text == "Forward", "mobile toolbar uses compact labels", failures)
	_check(sandbox.ai_mode_buttons.has(ChessCpuPlayer.ExecutionMode.DISABLED) and sandbox.ai_mode_buttons.has(ChessCpuPlayer.ExecutionMode.AUTO), "mobile AI panel exposes Off and Auto", failures)
	_check(sandbox.ai_mode_buttons[ChessCpuPlayer.ExecutionMode.AUTO].button_pressed, "mobile AI mode defaults to Auto", failures)
	_check(not sandbox.ai_mode_buttons.has(ChessCpuPlayer.ExecutionMode.MANUAL), "mobile AI panel omits unusable Manual mode", failures)
	_check(sandbox.ai_brain_options.has("white") and sandbox.ai_brain_options.has("black"), "mobile AI panel exposes independent White and Black brain selectors", failures)
	_check(sandbox.ai_brain_options.white.get_item_text(0) == "Ryck" and sandbox.ai_brain_options.white.get_item_text(1) == "LeMay" and sandbox.ai_brain_options.white.get_item_text(2) == "Dupre", "mobile brain selectors expose Ryck, LeMay, and Dupre", failures)
	_check(sandbox.ai_brains.white == ChessCpuPlayer.BrainKind.DUPRE and sandbox.ai_brains.black == ChessCpuPlayer.BrainKind.DUPRE, "mobile sandbox defaults both armies to Dupre", failures)
	_check(sandbox.dupre_controls.has("white") and sandbox.dupre_controls.has("black") and sandbox.dupre_controls.white.value is LineEdit, "mobile AI panel exposes touch sliders and typed Dupre time fields for both armies", failures)
	_check(sandbox.speed_slider == null and sandbox.grip_check == null and sandbox.visibility_check == null and sandbox.visibility_threshold_spin == null and sandbox.view_side_button == null, "desktop-only tuning and view controls are omitted", failures)
	_check(sandbox.piece_palette.mobile_layout and sandbox.piece_palette.piece_items.size() == 10, "mobile tray exposes the complete ordinary piece palette", failures)
	_check(sandbox.piece_palette.king_select_button != null and sandbox.piece_palette.king_select_button.text.begins_with("Select King"), "king selection is a full tray button", failures)
	_check(sandbox.piece_palette.cursor_item.size_flags_horizontal == Control.SIZE_EXPAND_FILL, "mobile piece tiles stretch to fill available tray width", failures)
	_route_touch_button(sandbox, sandbox.mode_button, 11)
	await get_tree().process_frame
	_check(sandbox.mode == sandbox.Mode.PLAY, "native touch activates top toolbar buttons", failures)
	var mobile_toolbar := sandbox.mobile_toolbar_panel.get_child(0) as HBoxContainer
	_check(not sandbox.piece_palette.visible and not sandbox.mobile_ai_panel.visible and sandbox.mobile_ai_button.visible and sandbox.record_button.visible and mobile_toolbar.get_children().all(func(child): return child in [sandbox.mode_button, sandbox.mobile_ai_button, sandbox.record_button] or not child.visible), "Play Mode keeps Edit, AI and Record available", failures)
	_route_touch_button(sandbox, sandbox.record_button, 31)
	await get_tree().process_frame
	_route_touch_button(sandbox, sandbox.comment_button, 32)
	await get_tree().process_frame
	_check(sandbox.report_panel.visible and sandbox.editing_frame == 0, "a live mobile player can comment without switching modes", failures)
	_route_touch_button(sandbox, sandbox.report_observed_edit, 33)
	_check(sandbox.get_viewport().gui_get_focus_owner() == sandbox.report_observed_edit, "mobile touch focuses report text fields", failures)
	sandbox.report_observed_edit.text = "Opening idea"
	var form_scroll := sandbox.report_panel.get_child(0) as ScrollContainer
	await get_tree().process_frame
	_drag_mobile_panel(sandbox, sandbox.report_category_option, 34)
	_check(form_scroll.scroll_vertical > 0 and not sandbox.mobile_option_overlay.visible, "a drag in the comment form scrolls instead of selecting an option", failures)
	form_scroll.ensure_control_visible(sandbox.keep_comment_button)
	await get_tree().process_frame
	_route_touch_button(sandbox, sandbox.keep_comment_button, 35)
	await get_tree().process_frame
	_check(sandbox.mode == sandbox.Mode.PLAY and not sandbox.report_panel.visible and not sandbox.record_panel.visible and sandbox.active_record.issue_note == "Opening idea", "Keep returns to play with the comment attached", failures)
	_route_touch_button(sandbox, sandbox.mode_button, 11)
	await get_tree().process_frame
	_check(sandbox.piece_palette.visible and mobile_toolbar.get_children().all(func(child): return child.visible), "returning to Edit Mode restores the mobile editor controls", failures)
	_route_touch_button(sandbox, sandbox.piece_palette.king_select_button, 12)
	await get_tree().process_frame
	_check(sandbox.piece_palette.king_picker.visible, "Select King opens the in-scene mobile picker", failures)
	_check(sandbox.piece_palette.king_picker.get_global_rect().end.y <= sandbox.piece_palette.get_global_rect().position.y and sandbox.piece_palette.king_picker.size.y > sandbox.piece_palette.size.y, "mobile king picker expands upward above the bottom tray", failures)
	_check(sandbox.piece_palette.king_picker_scroll.vertical_scroll_mode == ScrollContainer.SCROLL_MODE_AUTO, "king picker is vertically scrollable", failures)
	_drag_king_picker(sandbox, 15)
	_check(sandbox.piece_palette.king_picker_scroll.scroll_vertical > 0, "king picker responds to a vertical touch drag", failures)
	sandbox.piece_palette.king_picker.visible = false
	sandbox.piece_palette._select_mobile_king(1)
	_check(sandbox.piece_palette.king_selector.selected == 1 and sandbox.piece_palette.king_select_button.text.contains("Arakne"), "mobile king picker changes both king tiles", failures)
	var pawn_item = sandbox.piece_palette.piece_items["pawn:white"]
	_route_touch_button(sandbox, pawn_item, 13)
	_check(sandbox.editor.selected_type_id == &"pawn" and sandbox.editor.selected_color == "white", "root touch routing selects a piece from the tray", failures)

	_route_board_tap(sandbox, view.to_global(view.projection.get_cell_center(Vector2i(4, 4))), 14)
	_check(model.board[4][4] != null and model.board[4][4].get_position_type_id() == &"pawn", "root-routed board tap places the selected palette piece", failures)
	sandbox.undo()
	sandbox.editor.select_cursor_tool()

	var source := Vector2i(6, 0)
	var destination := Vector2i(4, 0)
	var source_point := view.to_global(view.projection.get_cell_center(source))
	var destination_point := view.to_global(view.projection.get_cell_center(destination))
	var press := InputEventScreenTouch.new()
	press.index = 3
	press.position = source_point
	press.pressed = true
	sandbox._route_mobile_board_touch(press)
	var drag := InputEventScreenDrag.new()
	drag.index = 3
	drag.position = destination_point
	sandbox._route_mobile_board_touch(drag)
	var unrelated_release := InputEventScreenTouch.new()
	unrelated_release.index = 4
	unrelated_release.position = destination_point
	unrelated_release.pressed = false
	sandbox._route_mobile_board_touch(unrelated_release)
	_check(sandbox.interaction.drag_source != BoardEditorInteraction.DragSource.NONE, "an unrelated finger cannot finish a drag", failures)
	var release := InputEventScreenTouch.new()
	release.index = 3
	release.position = destination_point
	release.pressed = false
	sandbox._route_mobile_board_touch(release)
	_check(model.board[destination.x][destination.y] != null and model.board[destination.x][destination.y].get_position_type_id() == &"pawn" and model.board[source.x][source.y] == null, "touch drag moves an existing board piece", failures)
	sandbox.undo()

	sandbox.editor.select_palette_piece(&"rook", "white")
	sandbox.interaction.begin_palette_drag(&"rook", "white", 7)
	var palette_drag := InputEventScreenDrag.new()
	palette_drag.index = 7
	palette_drag.position = view.to_global(view.projection.get_cell_center(Vector2i(4, 4)))
	sandbox.interaction._input(palette_drag)
	var palette_release := InputEventScreenTouch.new()
	palette_release.index = 7
	palette_release.position = palette_drag.position
	palette_release.pressed = false
	sandbox.interaction._input(palette_release)
	_check(model.board[4][4] != null and model.board[4][4].get_position_type_id() == &"rook", "touch drag places a palette piece", failures)
	sandbox.undo()

	seed(137) # Two single-square kings for the four-piece replacement below.
	_route_touch_button(sandbox, sandbox.reset_button, 23)
	_check(model.get_king("white") is RhetoricianKing and model.get_king("black") is CannonKing and sandbox.history.entries.size() == 1, "tapping Reset rolls both kings and starts a fresh mobile game", failures)
	var opening := ChessPositionCodec.to_json(model.capture_position(), false)
	var palette: BoardPiecePalette = sandbox.piece_palette
	var fool_index: int = palette.king_type_ids.find(ChessPieceCatalog.FOOL_ARMY)
	_check(fool_index >= 0, "mobile king picker includes Fool", failures)
	if fool_index >= 0:
		palette._select_mobile_king(fool_index)
		await get_tree().process_frame
		_check(palette.king_select_button.text.contains("Fool") and palette.king_items.black.preview.model is CheckerPiece, "mobile Fool tile shows the Black checker", failures)
		press.index = 24
		press.position = palette.king_items.black.get_global_rect().get_center()
		sandbox._input(press)
		palette_drag.index = press.index
		palette_drag.position = view.to_global(view.projection.get_cell_center(Vector2i(3, 4)))
		sandbox._input(palette_drag)
		palette_release.index = press.index
		palette_release.position = palette_drag.position
		sandbox._input(palette_release)
		_check(model.fool_captures.has("black") and FoolCoreRules.remaining(model.capture_position().pieces, "black") == 12, "dragging the Black Fool from the mobile palette deploys the army", failures)
		sandbox.undo()
	palette._select_mobile_king(palette.king_type_ids.find(&"leviathan_king"))
	await get_tree().process_frame
	press.index = 6
	press.position = palette.king_items.black.get_global_rect().get_center()
	sandbox._input(press)
	palette_drag.index = press.index
	palette_drag.position = view.to_global(view.projection.get_cell_center(Vector2i(0, 3)))
	sandbox._input(palette_drag)
	palette_release.index = press.index
	palette_release.position = palette_drag.position
	sandbox._input(palette_release)
	_check(model.board[0][3] is LeviathanKing and model.board[1][4] == model.board[0][3] and model.capture_position().pieces.size() == 29, "touch drag from the king palette replaces four occupied squares", failures)
	sandbox.undo()
	_check(ChessPositionCodec.to_json(model.capture_position(), false) == opening, "one undo restores the touch drop", failures)

	sandbox.interaction.begin_palette_drag(&"bishop", "black", 8)
	var outside_release := InputEventScreenTouch.new()
	outside_release.index = 8
	outside_release.position = Vector2(-100, -100)
	outside_release.pressed = false
	sandbox.interaction._input(outside_release)
	_check(model.board[4][4] == null and sandbox.interaction.drag_source == BoardEditorInteraction.DragSource.NONE, "off-board touch release cancels palette placement", failures)

	sandbox._set_mode(sandbox.Mode.EDIT)
	sandbox._toggle_mobile_ai_panel()
	await get_tree().process_frame
	_route_touch_button(sandbox, sandbox.ai_brain_options.white, 17)
	_check(sandbox.mobile_option_overlay.visible and sandbox.mobile_option_list.get_child_count() == 3, "mobile touch opens the in-scene AI brain picker", failures)
	var first_brain_choice := sandbox.mobile_option_list.get_child(0) as Button
	_route_touch_button(sandbox, first_brain_choice, 20)
	_check(not sandbox.mobile_option_overlay.visible and sandbox.ai_brain_options.white.selected == 0, "mobile touch selects and closes in-scene dropdown options", failures)
	_route_touch_button(sandbox, sandbox.ai_brain_options.white, 21)
	var board_count_before_picker_dismiss: int = model.capture_position().pieces.size()
	_route_touch_position(sandbox, Vector2(10, 10), 22)
	_check(not sandbox.mobile_option_overlay.visible and model.capture_position().pieces.size() == board_count_before_picker_dismiss, "mobile dropdown overlay consumes outside taps instead of editing the board", failures)
	var black_slider := sandbox.dupre_controls.black.slider as HSlider
	sandbox.mobile_ai_scroll.ensure_control_visible(black_slider)
	await get_tree().process_frame
	var slider_rect := black_slider.get_global_rect()
	_route_touch_position(sandbox, slider_rect.position + Vector2(slider_rect.size.x * 0.8, slider_rect.size.y * 0.5), 25)
	_check(float(sandbox.dupre_settings.black.think_seconds) > 10.0, "mobile touch changes Dupre's time slider", failures)
	var black_time_edit := sandbox.dupre_controls.black.value as LineEdit
	sandbox.mobile_ai_scroll.ensure_control_visible(black_time_edit)
	await get_tree().process_frame
	_route_touch_button(sandbox, black_time_edit, 26)
	_check(sandbox.get_viewport().gui_get_focus_owner() == black_time_edit, "mobile touch focuses the Dupre time field", failures)
	sandbox.get_viewport().gui_release_focus()
	var unlimited_time := sandbox.dupre_controls.black.unlimited_time as CheckButton
	sandbox.mobile_ai_scroll.ensure_control_visible(unlimited_time)
	await get_tree().process_frame
	_route_touch_button(sandbox, unlimited_time, 27)
	_check(bool(sandbox.dupre_settings.black.unlimited_time) and unlimited_time.button_pressed, "mobile touch toggles Dupre limit checkboxes", failures)
	var dice := sandbox.random_seed_check as CheckBox
	sandbox.mobile_ai_scroll.ensure_control_visible(dice)
	await get_tree().process_frame
	_check(dice.button_pressed and sandbox.mobile_ai_panel.get_global_rect().encloses(dice.get_global_rect()), "mobile AI panel contains the checked dice control", failures)
	_route_touch_button(sandbox, dice, 29)
	_check(not dice.button_pressed, "mobile touch switches the seed to fixed", failures)
	var seed_edit := sandbox.seed_spin.get_line_edit() as LineEdit
	sandbox.mobile_ai_scroll.ensure_control_visible(seed_edit)
	await get_tree().process_frame
	_route_touch_button(sandbox, seed_edit, 30)
	_check(sandbox.get_viewport().gui_get_focus_owner() == seed_edit, "mobile touch focuses the AI seed field", failures)
	sandbox.get_viewport().gui_release_focus()
	sandbox.mobile_ai_scroll.ensure_control_visible(sandbox.ai_brain_options.black)
	await get_tree().process_frame
	var initial_scroll: int = sandbox.mobile_ai_scroll.scroll_vertical
	_drag_mobile_panel(sandbox, sandbox.ai_brain_options.black, 28)
	_check(sandbox.mobile_ai_scroll.scroll_vertical > initial_scroll and not sandbox.mobile_option_overlay.visible, "vertical touch drags scroll the AI panel without opening a selector", failures)
	sandbox.mobile_ai_panel.visible = false
	if failures.is_empty():
		print("MOBILE BOARD SANDBOX CHARACTERIZATION: PASS")
		get_tree().quit(0)
	else:
		printerr("MOBILE BOARD SANDBOX CHARACTERIZATION: FAIL")
		for failure in failures:
			printerr(" - ", failure)
		get_tree().quit(1)


func _check(condition: bool, message: String, failures: Array[String]) -> void:
	if not condition:
		failures.append(message)


func _button_labels(root: Node) -> Array[String]:
	var labels: Array[String] = []
	for child in root.find_children("*", "Button", true, false):
		labels.append((child as Button).text)
	return labels


func _route_touch_button(sandbox, button: Control, pointer_index: int) -> void:
	_route_touch_position(sandbox, button.get_global_rect().get_center(), pointer_index)


func _route_touch_position(sandbox, position: Vector2, pointer_index: int) -> void:
	var press := InputEventScreenTouch.new()
	press.index = pointer_index
	press.position = position
	press.pressed = true
	sandbox._input(press)
	var release := InputEventScreenTouch.new()
	release.index = pointer_index
	release.position = position
	release.pressed = false
	sandbox._input(release)


func _route_board_tap(sandbox, position: Vector2, pointer_index: int) -> void:
	var press := InputEventScreenTouch.new()
	press.index = pointer_index
	press.position = position
	press.pressed = true
	sandbox._route_mobile_board_touch(press)
	var release := InputEventScreenTouch.new()
	release.index = pointer_index
	release.position = position
	release.pressed = false
	sandbox._route_mobile_board_touch(release)


func _drag_king_picker(sandbox, pointer_index: int) -> void:
	var picker: Control = sandbox.piece_palette.king_picker
	var start := picker.get_global_rect().get_center()
	var press := InputEventScreenTouch.new()
	press.index = pointer_index
	press.position = start
	press.pressed = true
	sandbox._input(press)
	var drag := InputEventScreenDrag.new()
	drag.index = pointer_index
	drag.position = start + Vector2.UP * 120.0
	sandbox._input(drag)
	var release := InputEventScreenTouch.new()
	release.index = pointer_index
	release.position = drag.position
	release.pressed = false
	sandbox._input(release)


func _drag_mobile_panel(sandbox, control: Control, pointer_index: int) -> void:
	var start := control.get_global_rect().get_center()
	var press := InputEventScreenTouch.new()
	press.index = pointer_index
	press.position = start
	press.pressed = true
	sandbox._input(press)
	var drag := InputEventScreenDrag.new()
	drag.index = pointer_index
	drag.position = start + Vector2.UP * 120.0
	sandbox._input(drag)
	var release := InputEventScreenTouch.new()
	release.index = pointer_index
	release.position = drag.position
	release.pressed = false
	sandbox._input(release)
