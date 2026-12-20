extends Node

const SANDBOX := preload("res://scenes/sandbox/board_sandbox.tscn")

func _ready() -> void:
	var sandbox = SANDBOX.instantiate()
	seed(44) # Rolls Leviathan for both sides.
	add_child(sandbox)
	await get_tree().process_frame
	var model: ChessBoardModel = sandbox.model
	var view: ChessBoardView = sandbox.get_node("ChessGame/CanvasLayer/ChessBoard")
	var adapter: ChessPresentationAdapter = sandbox.get_node("ChessGame/ChessPresentationAdapter")
	var failures: Array[String] = []
	_check(not sandbox.game.play_opening_presentation and sandbox.game.opening_director == null, "sandbox skips army setup and King activation presentation", failures)
	_check(view.far_hand_rig.seat == ChessHandRig.Seat.FAR and view.far_hand_rig.hand_style.resource_path.ends_with("hood_hand_style.tres"), "sandbox explicitly previews Hood in the far seat", failures)
	_check(model != null and sandbox.editor.editor_enabled, "sandbox starts in Edit Mode", failures)
	_check(model.get_king("white") is LeviathanKing and model.get_king("black") is LeviathanKing and model.capture_position().pieces.size() == 26, "startup can roll a double-Leviathan opening", failures)
	var starting_pieces_aligned := true
	for row in model.board:
		for piece in row:
			if piece != null:
				var piece_view := adapter.get_piece_view(piece) as PieceView
				starting_pieces_aligned = starting_pieces_aligned and piece_view.position.is_equal_approx(view.get_piece_rest_position(piece_view, piece.coordinate))
	_check(starting_pieces_aligned, "sandbox starts every piece perfectly aligned to its board square", failures)
	_check(view.scale_world_with_projection, "sandbox inherits projection-scaled piece presentation", failures)
	_check(is_equal_approx(view.viewport_height_width_ratio, 1.0), "sandbox inherits fluid board height ratio", failures)
	_check(is_equal_approx(view.viewport_width_cap_ratio, 0.72), "sandbox inherits fluid board width cap", failures)
	_check(sandbox.mode_button.text == "Mode: Edit [P]", "mode button identifies Edit Mode and its shortcut", failures)
	_check(sandbox.panel.theme == null and sandbox.grip_profile_option.fit_to_longest_item, "desktop sidebar uses the default UI scale and displays full piece names", failures)
	_check(sandbox.panel.size.x <= sandbox.grip_profile_option.get_parent().get_combined_minimum_size().x + 1, "controls fit the normal desktop sidebar width", failures)
	_check(sandbox.view_side_button.text == "View: White" and view.viewing_color == "white", "sandbox starts from White perspective", failures)
	_check(sandbox.undo_button.text == "Undo [←]" and sandbox.redo_button.text == "Redo [→]" and sandbox.reset_button.text == "Reset [R]", "history controls display keyboard shortcuts", failures)
	_check(is_equal_approx(sandbox.record_panel.anchor_left, 1.0) and sandbox.record_panel.get_global_rect().position.y >= sandbox.piece_palette.get_global_rect().end.y, "desktop record/replay panel is docked on the right beneath the piece selector", failures)
	_check(is_equal_approx(sandbox.dupre_settings_panel.anchor_left, 1.0) and sandbox.dupre_settings_panel.get_global_rect().position.y >= sandbox.piece_palette.get_global_rect().end.y, "desktop Dupre time controls are docked on the right beneath the piece selector", failures)
	_check(sandbox.piece_skin_option != null and sandbox.piece_skin_option.get_item_text(0) == "Classic" and sandbox.piece_skin_option.get_item_text(1) == "Chunky", "desktop sandbox exposes the Classic and Chunky piece skins", failures)
	_check(sandbox.piece_scale_spin != null and sandbox.piece_base_x_spin != null and sandbox.piece_base_y_spin != null, "desktop sandbox exposes universal piece scale and base-anchor tuning", failures)
	_check(sandbox.ai_mode_buttons[ChessCpuPlayer.ExecutionMode.AUTO].button_pressed, "AI Auto is visibly selected at startup", failures)
	_check_manual_ai_visibility(sandbox, false, failures)
	for ai_mode in [ChessCpuPlayer.ExecutionMode.MANUAL, ChessCpuPlayer.ExecutionMode.DISABLED, ChessCpuPlayer.ExecutionMode.MANUAL, ChessCpuPlayer.ExecutionMode.AUTO]:
		sandbox.ai_mode_buttons[ai_mode].pressed.emit()
		_check_manual_ai_visibility(sandbox, ai_mode == ChessCpuPlayer.ExecutionMode.MANUAL, failures)
	_check_ai_seed_control(sandbox, failures)
	_check(not sandbox.ai_side_buttons["white"].button_pressed and sandbox.ai_side_buttons["black"].button_pressed, "AI side toggles show the default Black selection", failures)
	_check(sandbox.ai_brain_options.has("white") and sandbox.ai_brain_options.has("black"), "sandbox exposes an independent brain selector for each army", failures)
	_check(sandbox.ai_brains.white == ChessCpuPlayer.BrainKind.DUPRE and sandbox.ai_brains.black == ChessCpuPlayer.BrainKind.DUPRE, "both sandbox armies default to Dupre", failures)
	_check(DupreAiBrain.new(null).think_budget_msec == 7000 and LeMayAiBrain.new(null).think_budget_msec == 5000, "fresh Dupre has seven seconds without changing LeMay's five-second clock", failures)
	for side in ["white", "black"]:
		_check(is_equal_approx(sandbox.dupre_controls[side].slider.value, 7.0) and sandbox.dupre_controls[side].value.text == "7.0" and is_equal_approx(sandbox.dupre_settings[side].think_seconds, 7.0), "sandbox starts %s Dupre at seven seconds" % side, failures)
	sandbox.dupre_controls.black.value.text = "7.5"
	sandbox.dupre_controls.black.value.text_submitted.emit("7.5")
	_check((sandbox.game.black_cpu_player.brain as DupreAiBrain).think_budget_msec == 7500 and is_equal_approx(sandbox.dupre_controls.black.slider.value, 7.5), "typed Dupre time synchronizes the slider and active brain", failures)
	sandbox.dupre_controls.black.unlimited_time.set_pressed(true)
	sandbox.dupre_controls.black.unlimited_replies.set_pressed(true)
	_check((sandbox.game.black_cpu_player.brain as DupreAiBrain).think_budget_msec == -1 and (sandbox.game.black_cpu_player.brain as DupreAiBrain).max_reply_leaves == -1, "sandbox can independently disable Dupre's time and reply caps", failures)
	sandbox._on_brain_selected("black", ChessCpuPlayer.BrainKind.LEMAY)
	_check(sandbox.ai_brains.white == ChessCpuPlayer.BrainKind.DUPRE and sandbox.ai_brains.black == ChessCpuPlayer.BrainKind.LEMAY, "Black can select LeMay without changing White's Dupre brain", failures)
	_check(sandbox.game.white_cpu_player.brain_kind == ChessCpuPlayer.BrainKind.DUPRE and sandbox.game.black_cpu_player.brain_kind == ChessCpuPlayer.BrainKind.LEMAY, "per-army brain assignments reach the matching CPU clients", failures)
	_check(sandbox.ai_brain_options.black.is_item_disabled(1) and not sandbox.ai_brain_options.black.is_item_disabled(2), "sandbox blocks unsupported LeMay while allowing Dupre's migrated Necromancer", failures)
	sandbox._on_brain_selected("black", ChessCpuPlayer.BrainKind.DUPRE)
	_check(sandbox.ai_brains.black == ChessCpuPlayer.BrainKind.DUPRE and sandbox.game.black_cpu_player.brain_kind == ChessCpuPlayer.BrainKind.DUPRE, "Black can independently select the experimental Dupre brain", failures)
	_check((sandbox.game.black_cpu_player.brain as DupreAiBrain).think_budget_msec == -1 and (sandbox.game.black_cpu_player.brain as DupreAiBrain).max_reply_leaves == -1, "Dupre limits survive switching away from and back to the brain", failures)
	sandbox._on_brain_selected("black", ChessCpuPlayer.BrainKind.RYCK)
	_check(sandbox.speed_value_label.text == "Normal", "animation slider labels its startup state", failures)
	_check(not sandbox.cooldowns_check.button_pressed and not model.active_ability_cooldowns_disabled, "active cooldown override starts disabled", failures)
	_check(sandbox.visibility_check != null and not sandbox.visibility_check.button_pressed, "visibility viewer starts disabled", failures)
	_check(is_equal_approx(sandbox.visibility_threshold_spin.value, 0.6), "visibility viewer exposes the default 0.6 cutoff", failures)
	_check(not sandbox.grip_check.button_pressed, "Grip Anchors starts visibly unchecked", failures)
	var visibility_origin := Vector2i(4, 4)
	var visible_map := model.get_visibility_map(visibility_origin)
	var obscured_coordinate := Vector2i(-1, -1)
	for row_index in range(model.board.size()):
		for column_index in range(model.board[row_index].size()):
			var candidate := Vector2i(row_index, column_index)
			if not visible_map.has(candidate):
				obscured_coordinate = candidate
				break
		if obscured_coordinate.x >= 0:
			break
	sandbox.visibility_check.set_pressed(true)
	sandbox.interaction._on_square_entered(visibility_origin)
	sandbox._on_visibility_square_entered(visibility_origin)
	var origin_square := _find_square(view, visibility_origin)
	var obscured_square := _find_square(view, obscured_coordinate)
	var origin_highlight := origin_square.get_node("Highlight") as Polygon2D
	var obscured_highlight := obscured_square.get_node("Highlight") as Polygon2D
	_check(origin_highlight.visible and origin_highlight.color.is_equal_approx(SquareView.DEFAULT_HIGHLIGHT_COLOR), "visibility viewer colors visible squares with the usual yellow", failures)
	_check(obscured_coordinate.x >= 0 and obscured_highlight.visible and obscured_highlight.color.is_equal_approx(SquareView.OBSCURED_HIGHLIGHT_COLOR), "visibility viewer colors obscured squares red", failures)
	sandbox.visibility_threshold_spin.value = 0.0
	_check(obscured_highlight.color.is_equal_approx(SquareView.DEFAULT_HIGHLIGHT_COLOR), "changing the LOS cutoff immediately refreshes the hovered visibility map", failures)
	sandbox.visibility_threshold_spin.value = 0.6
	sandbox.interaction._on_square_exited(visibility_origin)
	sandbox._on_visibility_square_exited(visibility_origin)
	await get_tree().process_frame
	_check(not origin_highlight.visible and not obscured_highlight.visible, "leaving the board clears the visibility overlay", failures)
	sandbox.visibility_check.set_pressed(true)
	sandbox.interaction._on_square_entered(visibility_origin)
	sandbox._on_visibility_square_entered(visibility_origin)
	sandbox._set_mode(sandbox.Mode.PLAY)
	_check(sandbox.game.black_cpu_player.execution_mode == ChessCpuPlayer.ExecutionMode.AUTO and sandbox.game_controller.player_controlled_colors == ["white"], "entering Play activates the default Black AI and gives White to the player", failures)
	_check(not sandbox.visibility_check.button_pressed and sandbox.visibility_check.disabled and not origin_highlight.visible, "entering Play Mode turns off and clears the edit-only visibility viewer", failures)
	_check(not sandbox.visibility_threshold_spin.editable, "LOS cutoff control is edit-only", failures)
	sandbox._set_mode(sandbox.Mode.EDIT)
	_check(sandbox.editor.selected_tool == BoardEditorController.Tool.CURSOR and sandbox.piece_palette.cursor_item.selected_state, "Cursor starts visibly selected in the palette", failures)
	_check(sandbox.piece_palette.cursor_item.shortcut_label.text == "Esc", "Cursor tool displays its Escape shortcut", failures)
	_check(sandbox.piece_palette.delete_item != null and not sandbox.piece_palette.delete_item.selected_state, "Delete tool appears beside Cursor", failures)
	_check(ChessPieceCatalog.get_palette_type_ids(&"ordinary") == [&"pawn", &"knight", &"bishop", &"rook", &"queen"], "ordinary palette catalog order is stable", failures)
	_check(sandbox.piece_palette.piece_items.size() == 10 and sandbox.piece_palette.king_items.size() == 2, "palette exposes paired white and black sprite columns", failures)
	var palette_pawn = sandbox.piece_palette.piece_items["pawn:white"].preview
	var board_pawn = view.get_piece_node(Vector2i(6, 0))
	_check(palette_pawn.sprite.texture == board_pawn.sprite.texture, "palette previews reuse in-game PieceView artwork", failures)
	sandbox.piece_skin_option.select(1)
	sandbox._on_piece_skin_selected(1)
	_check(board_pawn.sprite.texture.resource_path == "res://assets/pieces/chunky/white_pawn.png" and board_pawn.sprite.material == null and palette_pawn.sprite.texture == board_pawn.sprite.texture, "Chunky skin uses baked White art and updates board pieces and palette previews together", failures)
	_check(is_equal_approx(board_pawn.sprite.scale.x, 1.25) and board_pawn.get_sprite_bottom_local_y() == 5.0, "Chunky art starts at its 1.25 scale and shared +5 base offset", failures)
	sandbox.piece_scale_spin.value = 1.25
	sandbox.piece_base_x_spin.value = 2.0
	sandbox.piece_base_y_spin.value = -3.0
	_check(is_equal_approx(board_pawn.sprite.scale.x, 1.25) and board_pawn.get_sprite_bottom_local_y() == -3.0 and board_pawn.sprite.position.x == 2.0, "universal Chunky scale and base anchor update board artwork live", failures)
	sandbox.piece_skin_option.select(0)
	sandbox._on_piece_skin_selected(0)
	_check(board_pawn.sprite.texture.resource_path == "res://assets/pieces/standard/black_pawn.png" and is_equal_approx(sandbox.piece_scale_spin.value, 1.0) and sandbox.piece_base_x_spin.value == 0.0, "Classic skin restores its independent tuning without rebuilding the position", failures)
	var white_back_rank_piece: PieceView = view.get_piece_node(Vector2i(7, 0))
	var black_back_rank_piece: PieceView = view.get_piece_node(Vector2i(0, 0))
	_check(white_back_rank_piece.position.y > black_back_rank_piece.position.y, "White back rank starts nearest in White view", failures)
	var position_before_flip := ChessPositionCodec.to_json(model.capture_position())
	var history_cursor_before_flip: int = sandbox.history.cursor
	var controlled_colors_before_flip: Array[String] = sandbox.game_controller.player_controlled_colors.duplicate()
	var ai_sides_before_flip: Dictionary = sandbox.ai_sides.duplicate()
	sandbox._toggle_viewing_side()
	var white_ui := sandbox.game.get_node("UI/WhitePlayerUIContainer") as MarginContainer
	var black_ui := sandbox.game.get_node("UI/BlackPlayerUIContainer") as MarginContainer
	_check(view.viewing_color == "black" and sandbox.view_side_button.text == "View: Black", "sandbox view button switches to Black perspective", failures)
	_check(black_back_rank_piece.position.y > white_back_rank_piece.position.y and black_back_rank_piece.z_index > white_back_rank_piece.z_index, "Black perspective moves and depth-sorts Black's back rank nearest", failures)
	_check(black_ui.anchor_top == 1.0 and black_ui.anchor_bottom == 1.0 and white_ui.anchor_top == 0.0 and white_ui.anchor_bottom == 0.0, "Black perspective puts Black ability UI near and White ability UI far", failures)
	_check(ChessPositionCodec.to_json(model.capture_position()) == position_before_flip and sandbox.history.cursor == history_cursor_before_flip, "view switching does not mutate position or history", failures)
	_check(sandbox.game_controller.player_controlled_colors == controlled_colors_before_flip and sandbox.ai_sides == ai_sides_before_flip, "view switching does not alter human or AI ownership", failures)
	model.action_in_progress = true
	sandbox._refresh_control_states()
	_check(sandbox.view_side_button.disabled, "view switching is disabled while an action is unresolved", failures)
	sandbox._toggle_viewing_side()
	_check(view.viewing_color == "black", "disabled view switching cannot rotate during an action", failures)
	model.action_in_progress = false
	sandbox._refresh_control_states()
	sandbox._toggle_viewing_side()
	_check(view.viewing_color == "white" and white_back_rank_piece.position.y > black_back_rank_piece.position.y, "sandbox can return to White perspective after settling", failures)
	var minotaur_index: int = sandbox.piece_palette.king_type_ids.find(&"minotaur_king")
	sandbox.piece_palette.king_selector.select(minotaur_index)
	sandbox.piece_palette._on_king_selected(minotaur_index)
	await get_tree().process_frame
	var minotaur_preview: PieceView = sandbox.piece_palette.king_items["white"].preview
	var black_minotaur_preview: PieceView = sandbox.piece_palette.king_items["black"].preview
	_check(minotaur_preview.sprite.texture.resource_path == "res://assets/pieces/kings/white_minotaur.png" and minotaur_preview.sprite.material == null, "White Minotaur palette preview uses authored White art without the palette shader", failures)
	_check(black_minotaur_preview.sprite.texture.resource_path == "res://assets/pieces/kings/black_minotaur.png" and black_minotaur_preview.sprite.material == null, "Black Minotaur palette preview uses authored Black art without a palette shader", failures)
	var normalized_size: Vector2 = Vector2(minotaur_preview.sprite.texture.get_size()) * minotaur_preview.sprite.scale.abs()
	var preview_display_size: Vector2 = normalized_size * minotaur_preview.scale.abs()
	_check(preview_display_size.x <= minotaur_preview.get_parent().size.x and preview_display_size.y <= minotaur_preview.get_parent().size.y and preview_display_size.y > 32.0, "high-resolution king preview fits from its normalized display footprint without double-shrinking", failures)
	var necromancer_index: int = sandbox.piece_palette.king_type_ids.find(&"necromancer_king")
	sandbox.piece_palette.king_selector.select(necromancer_index)
	sandbox.piece_palette._on_king_selected(necromancer_index)
	await get_tree().process_frame
	var white_necromancer_preview: PieceView = sandbox.piece_palette.king_items["white"].preview
	var black_necromancer_preview: PieceView = sandbox.piece_palette.king_items["black"].preview
	_check(white_necromancer_preview.sprite.texture.resource_path == "res://assets/pieces/kings/white_necromancer.png" and white_necromancer_preview.sprite.material == null, "White Necromancer palette preview uses authored White art without the palette shader", failures)
	_check(black_necromancer_preview.sprite.texture.resource_path == "res://assets/pieces/kings/black_necromancer.png" and black_necromancer_preview.sprite.material == null, "Black Necromancer palette preview uses authored Black art without a palette shader", failures)
	sandbox.piece_palette.king_selector.select(0)
	sandbox.piece_palette._on_king_selected(0)
	_check(sandbox.undo_button.disabled and sandbox.redo_button.disabled, "history actions start disabled", failures)
	_check(not sandbox.reset_button.disabled and not sandbox.clear_button.disabled, "Reset and Clear are available before any edit", failures)
	_check(sandbox.think_button.disabled and sandbox.step_button.disabled and sandbox.execute_button.disabled, "manual AI buttons are unclickable while AI is unavailable", failures)
	_check(sandbox.undo_button.focus_mode == Control.FOCUS_NONE and sandbox.think_button.focus_mode == Control.FOCUS_NONE, "disabled buttons cannot retain a white focus highlight", failures)
	sandbox.clear_button.grab_focus()
	_press_key(sandbox, KEY_P)
	_check(sandbox.mode == sandbox.Mode.PLAY, "focused non-text UI controls do not suppress the sandbox mode shortcut", failures)
	_press_key(sandbox, KEY_P)
	_check(sandbox.mode == sandbox.Mode.EDIT, "P remains available for returning to Edit Mode while a button owns focus", failures)
	var seed_line_edit: LineEdit = sandbox.seed_spin.get_line_edit()
	seed_line_edit.grab_focus()
	_press_key(sandbox, KEY_P)
	_check(sandbox.mode == sandbox.Mode.EDIT, "focused text fields suppress sandbox shortcuts while typing", failures)
	sandbox._release_text_focus_if_scene_clicked(null)
	_check(get_viewport().gui_get_focus_owner() == null, "clicking non-UI scene space releases text-entry focus", failures)
	seed_line_edit.grab_focus()
	_press_key(sandbox, KEY_ESCAPE)
	_check(get_viewport().gui_get_focus_owner() == null and sandbox.editor.selected_tool == BoardEditorController.Tool.CURSOR, "Escape releases focus and restores Cursor in Edit Mode", failures)
	sandbox.editor.select_delete_tool()
	_press_key(sandbox, KEY_P, true)
	_check(sandbox.mode == sandbox.Mode.EDIT, "echo key events do not trigger shortcuts", failures)
	_press_key(sandbox, KEY_P)
	_press_key(sandbox, KEY_ESCAPE)
	_check(sandbox.mode == sandbox.Mode.PLAY and sandbox.editor.selected_tool == BoardEditorController.Tool.DELETE, "Escape does nothing in Play Mode", failures)
	_press_key(sandbox, KEY_P)
	_press_key(sandbox, KEY_ESCAPE)
	_check(sandbox.mode == sandbox.Mode.EDIT and sandbox.editor.selected_tool == BoardEditorController.Tool.CURSOR, "P toggles modes and Escape restores Cursor after returning to Edit Mode", failures)
	view._on_square_selected(Vector2i(4, 4))
	_check(get_viewport().gui_get_focus_owner() == null, "board clicks release GUI focus", failures)
	var initial_count := _count(model)
	sandbox.interaction._on_square_pressed(Vector2i(4, 4))
	_check(_count(model) == initial_count, "Cursor tool does not spawn on an empty square", failures)
	sandbox.editor.select_delete_tool()
	sandbox.interaction._on_square_pressed(Vector2i(6, 0))
	await get_tree().process_frame
	_check(model.board[6][0] == null and sandbox.piece_palette.delete_item.selected_state, "Delete tool removes a clicked piece through editor mutation", failures)
	_check_king_motes_after_edit(adapter, "deleting a pawn", failures)
	var unaffected_rook := view.get_piece_node(Vector2i(7, 0)) as PieceView
	_check(unaffected_rook.position.is_equal_approx(view.grid_to_screen(7, 0)), "an editor rebuild leaves unaffected pieces aligned without a first-edit position pop", failures)
	_press_key(sandbox, KEY_LEFT)
	_check(model.board[6][0] != null, "Left Arrow performs Undo", failures)
	_press_key(sandbox, KEY_RIGHT)
	_check(model.board[6][0] == null, "Right Arrow performs Redo", failures)
	_press_key(sandbox, KEY_LEFT)
	await get_tree().process_frame
	sandbox.editor.select_cursor_tool()
	sandbox.editor.select_palette_piece(&"minotaur_king", "white")
	sandbox.interaction.begin_palette_drag(&"minotaur_king", "white")
	_check(sandbox.interaction.drag_ghost.sprite.texture.resource_path == "res://assets/pieces/kings/white_minotaur.png" and sandbox.interaction.drag_ghost.sprite.material == null, "authored White art propagates to palette drag ghosts without the palette shader", failures)
	_press_key(sandbox, KEY_ESCAPE)
	_check(sandbox.editor.selected_tool == BoardEditorController.Tool.CURSOR and sandbox.interaction.drag_source == sandbox.interaction.DragSource.NONE and sandbox.interaction.drag_ghost == null, "Escape cancels palette drag state and restores Cursor", failures)
	sandbox.editor.select_palette_piece(&"queen", "black")
	sandbox.editor.place_selected(Vector2i(4, 4))
	_press_key(sandbox, KEY_R)
	_check(model.board[4][4] == null and sandbox.history.cursor == 0, "R discards edits and starts a fresh opening history", failures)
	sandbox.editor.select_cursor_tool()
	var first_square: Node = view.get_node("Squares").get_child(0)
	sandbox.editor.clear_board()
	await get_tree().process_frame
	_check(_count(model) == 0, "sandbox Clear empties authoritative model", failures)
	_check(model.is_settled() and not model.battle_over and not model.forced_pass_in_progress, "Edit Mode rebuilds do not start gameplay forced-pass resolution", failures)
	_check(view.get_node("Pieces").get_child_count() == 0 and adapter.piece_views.is_empty(), "whole-board rebuild removes stale PieceViews", failures)
	_check(is_instance_valid(first_square) and view.get_node("Squares").get_child(0) == first_square, "position rebuild preserves square input nodes", failures)
	_check(not sandbox.undo_button.disabled and sandbox.redo_button.disabled, "history buttons reflect a committed edit", failures)
	sandbox.undo()
	await get_tree().process_frame
	_check(_count(model) == 32, "sandbox Undo restores model", failures)
	var piece_count := model.capture_position().pieces.size()
	_check(view.get_node("Pieces").get_child_count() == piece_count and adapter.piece_views.size() == piece_count, "sandbox Undo restores one view per opening piece", failures)
	_check(not sandbox.redo_button.disabled, "Redo becomes available after Undo", failures)
	var empty_square: SquareView = null
	for square in view.get_node("Squares").get_children():
		if square.coordinate == Vector2i(4, 4):
			empty_square = square
			break
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	sandbox.editor.select_palette_piece(&"pawn", "white")
	empty_square._on_input_event(null, click, 0)
	await get_tree().process_frame
	_check(model.board[4][4] != null and is_instance_valid(empty_square), "click-to-place preserves the input-emitting square", failures)
	_check_king_motes_after_edit(adapter, "placing a pawn", failures)
	sandbox.editor.select_palette_piece(&"queen", "black")
	empty_square._on_input_event(null, click, 0)
	await get_tree().process_frame
	_check(model.board[4][4] != null and model.board[4][4].type == "queen" and model.board[4][4].color == "black", "piece-tool click replaces an occupied square", failures)
	sandbox.undo()
	await get_tree().process_frame
	sandbox.undo()
	await get_tree().process_frame
	sandbox.editor.select_cursor_tool()
	sandbox.interaction._on_square_pressed(Vector2i(6, 0))
	_check(sandbox.interaction.requested_cursor_shape == Input.CURSOR_DRAG, "picking up a piece displays the drag cursor", failures)
	_check(is_instance_valid(sandbox.interaction.drag_ghost) and is_equal_approx(sandbox.interaction.drag_ghost.modulate.a, 0.55), "dragging displays a translucent piece ghost", failures)
	_check(is_instance_valid(sandbox.interaction.drag_ghost) and sandbox.interaction.drag_ghost.z_index == ChessBoardView.DRAG_GHOST_Z and sandbox.interaction.drag_ghost.z_index > ChessHandRig.ARM_FOREGROUND_Z, "drag ghost remains above the foreground arm and every row-relative grip layer", failures)
	sandbox.interaction._on_square_exited(Vector2i(6, 0))
	_check(sandbox.interaction.requested_cursor_shape == Input.CURSOR_FORBIDDEN, "dragging off-board displays the forbidden cursor", failures)
	sandbox.interaction._on_square_entered(Vector2i(4, 4))
	_check(sandbox.interaction.requested_cursor_shape == Input.CURSOR_CAN_DROP, "dragging over a destination displays the drop cursor", failures)
	var release := InputEventMouseButton.new()
	release.button_index = MOUSE_BUTTON_LEFT
	release.pressed = false
	sandbox.interaction._input(release)
	_check(sandbox.interaction.requested_cursor_shape == Input.CURSOR_ARROW, "finishing a drag restores the default cursor", failures)
	_check(sandbox.interaction.drag_ghost == null, "finishing a drag removes the piece ghost", failures)
	sandbox.undo()
	await get_tree().process_frame
	sandbox.editor.select_palette_piece(&"queen", "black")
	sandbox.interaction.begin_palette_drag(&"queen", "black")
	sandbox.interaction._on_square_entered(Vector2i(4, 4))
	sandbox.interaction._input(release)
	await get_tree().process_frame
	_check(model.board[4][4] != null and model.board[4][4].type == "queen" and model.board[4][4].color == "black", "palette drag places the requested piece", failures)
	sandbox.undo()
	await get_tree().process_frame
	var count_before_cancel := _count(model)
	sandbox.interaction.begin_palette_drag(&"rook", "white")
	sandbox.interaction._on_square_exited(Vector2i(4, 4))
	sandbox.interaction._input(release)
	_check(_count(model) == count_before_cancel, "dropping a palette piece off-board cancels without mutation", failures)
	sandbox.piece_palette.king_selector.select(1)
	sandbox.editor.select_palette_piece(&"classic_king", "white")
	sandbox.piece_palette._on_king_selected(1)
	_check(sandbox.piece_palette.king_items["white"].type_id == &"arakne_king" and sandbox.piece_palette.king_items["black"].type_id == &"arakne_king", "king selector rebuilds both color previews", failures)
	_check(sandbox.piece_palette.king_items["white"].preview.sprite.texture.resource_path == "res://assets/pieces/kings/white_arakne.png" and sandbox.piece_palette.king_items["white"].preview.sprite.material == null, "White Arakne palette preview uses authored White art without the palette shader", failures)
	_check(sandbox.piece_palette.king_items["black"].preview.sprite.texture.resource_path == "res://assets/pieces/kings/black_arakne.png" and sandbox.piece_palette.king_items["black"].preview.sprite.material == null, "Black Arakne palette preview uses authored Black art without a palette shader", failures)
	_check(sandbox.editor.selected_type_id == &"arakne_king" and sandbox.editor.selected_color == "white", "king selector updates an active king tool while preserving color", failures)
	sandbox.editor.place_selected(Vector2i(4, 4))
	var sandbox_arakne := model.board[4][4] as KingPiece
	_check(sandbox_arakne != null and not sandbox_arakne.is_active_ability_ready(), "sandbox active Kings normally retain their starting cooldown", failures)
	sandbox._on_cooldowns_toggled(true)
	_check(sandbox.cooldowns_check.button_pressed and sandbox_arakne.current_cooldown == 0 and sandbox_arakne.is_active_ability_ready(), "Disable Cooldowns immediately readies active Kings", failures)
	sandbox_arakne.schedule_cooldown()
	_check(sandbox_arakne.current_cooldown == 0 and not sandbox_arakne.cooldown_reset_pending and sandbox_arakne.is_active_ability_ready(), "sandbox cooldown override keeps a spent active ability ready", failures)
	sandbox.undo()
	await get_tree().process_frame
	sandbox.redo()
	await get_tree().process_frame
	sandbox_arakne = model.board[4][4] as KingPiece
	_check(sandbox_arakne != null and sandbox_arakne.is_active_ability_ready(), "sandbox cooldown override survives position rebuilds", failures)
	sandbox._toggle_ai_side("white")
	sandbox._set_mode(sandbox.Mode.PLAY)
	_check(not sandbox.piece_palette.palette_enabled and sandbox.piece_palette.king_selector.disabled, "Play Mode leaves the palette visible but disabled", failures)
	_check(sandbox.clear_button.disabled and sandbox.turn_option.disabled, "editor-only controls are unclickable in Play Mode", failures)
	sandbox._configure_ai(ChessCpuPlayer.ExecutionMode.MANUAL)
	_check(sandbox.ai_side_buttons["white"].button_pressed and sandbox.ai_side_buttons["black"].button_pressed, "White and Black AI sides can be selected together", failures)
	_check(sandbox.game.white_cpu_player.execution_mode == ChessCpuPlayer.ExecutionMode.MANUAL and sandbox.game.black_cpu_player.execution_mode == ChessCpuPlayer.ExecutionMode.MANUAL, "both selected sides receive Manual AI mode", failures)
	_check(not sandbox.think_button.disabled and not sandbox.step_button.disabled, "manual AI controls become clickable when the current side is available", failures)
	_check(sandbox.think_button.focus_mode == Control.FOCUS_ALL and sandbox.step_button.focus_mode == Control.FOCUS_ALL, "re-enabled controls restore normal focus behavior", failures)
	model.action_in_progress = true
	sandbox.ai_mode = ChessCpuPlayer.ExecutionMode.AUTO
	sandbox._refresh_control_states()
	_check(not sandbox.ai_mode_buttons[ChessCpuPlayer.ExecutionMode.DISABLED].disabled, "AI Off remains clickable while an automatic AI-vs-AI action is resolving", failures)
	_check(sandbox.ai_mode_buttons[ChessCpuPlayer.ExecutionMode.AUTO].disabled and sandbox.ai_mode_buttons[ChessCpuPlayer.ExecutionMode.MANUAL].disabled, "other AI mode changes remain locked until the automatic action settles", failures)
	sandbox._configure_ai(ChessCpuPlayer.ExecutionMode.DISABLED)
	_check(sandbox.game.white_cpu_player.execution_mode == ChessCpuPlayer.ExecutionMode.DISABLED and sandbox.game.black_cpu_player.execution_mode == ChessCpuPlayer.ExecutionMode.DISABLED, "AI Off immediately cancels both automatic players during an unresolved action", failures)
	model.action_in_progress = false
	sandbox._configure_ai(ChessCpuPlayer.ExecutionMode.MANUAL)
	await sandbox.think_ai()
	_check(sandbox.thought_label.text != "No prepared action" and not sandbox.execute_button.disabled, "Think displays a prepared action and enables Execute", failures)
	sandbox._on_seed_changed(9)
	_check(sandbox.thought_label.text == "No prepared action" and sandbox.execute_button.disabled, "seed changes clear prepared AI actions", failures)
	sandbox._set_speed(sandbox.PresentationPolicy.Speed.ULTRA_SLOW)
	_check(sandbox.speed_value_label.text == "Ultra Slow" and int(sandbox.speed_slider.value) == sandbox.PresentationPolicy.Speed.ULTRA_SLOW and is_equal_approx(adapter.presentation_policy.duration_scale(), adapter.presentation_policy.ultra_slow_duration_scale) and adapter.presentation_policy.duration_scale() > adapter.presentation_policy.slow_duration_scale, "animation slider exposes its configured Ultra Slow duration scale", failures)
	sandbox._set_speed(sandbox.PresentationPolicy.Speed.SLOW)
	_check(sandbox.speed_value_label.text == "Slow" and int(sandbox.speed_slider.value) == sandbox.PresentationPolicy.Speed.SLOW and adapter.presentation_policy.duration_scale() > 1.0 and is_equal_approx(adapter.presentation_policy.duration_scale(), adapter.presentation_policy.slow_duration_scale), "animation slider exposes its configured Slow duration scale", failures)
	sandbox._set_speed(sandbox.PresentationPolicy.Speed.FAST)
	_check(sandbox.speed_value_label.text == "Fast" and int(sandbox.speed_slider.value) == sandbox.PresentationPolicy.Speed.FAST, "animation slider and label synchronize", failures)
	sandbox._on_grip_toggled(true)
	_check(sandbox.grip_check.button_pressed and view.show_piece_grip_anchors, "Grip Anchors check state mirrors the board", failures)
	var grip_overlay: Node2D = view.get_node("Pieces").get_child(0).get_node("GripAnchorDebugOverlay")
	_check(grip_overlay.visible and grip_overlay.z_index > 0, "grip anchor indicators render in a foreground piece overlay", failures)
	var pawn_grip_index: int = sandbox.grip_profile_ids.find(&"pawn")
	sandbox._load_grip_profile_controls(pawn_grip_index)
	var pawn_profile: PieceArtProfile = sandbox._selected_grip_profile()
	var original_pawn_grip := pawn_profile.grip_anchor
	sandbox.grip_x_spin.value = original_pawn_grip.x + 1.0
	var tuned_pawn: PieceView = view.get_piece_node(Vector2i(6, 0))
	_check(tuned_pawn.get_grip_anchor().position == original_pawn_grip + Vector2.RIGHT and sandbox.grip_status_label.text.begins_with("Unsaved:"), "piece grip tuner updates matching board anchors live without silently saving", failures)
	sandbox.grip_x_spin.value = original_pawn_grip.x
	sandbox._configure_ai(ChessCpuPlayer.ExecutionMode.DISABLED)
	sandbox._set_speed(sandbox.PresentationPolicy.Speed.INSTANT)
	await model.submit_move(model.board[6][0], Vector2i(4, 0))
	await model.submit_move(model.board[1][0], Vector2i(3, 0))
	_check(_timers_nonnegative(model), "completed gameplay actions never create negative timers", failures)
	var gameplay_cursor: int = sandbox.history.cursor
	sandbox.undo()
	_check(sandbox.history.cursor == gameplay_cursor, "gameplay history cannot be changed from Play Mode", failures)
	sandbox._set_mode(sandbox.Mode.EDIT)
	sandbox.undo()
	await get_tree().process_frame
	_check(model.board[1][0] != null and model.board[3][0] == null and model.board[4][0] != null, "first gameplay Undo restores the intermediate model position", failures)
	_check(view.get_piece_node(Vector2i(1, 0)) != null and view.get_piece_node(Vector2i(3, 0)) == null and view.get_piece_node(Vector2i(4, 0)) != null, "first gameplay Undo visually restores the intermediate position", failures)
	sandbox.undo()
	await get_tree().process_frame
	_check(model.board[6][0] != null and model.board[4][0] == null, "second gameplay Undo restores the baseline", failures)
	var king_square := Vector2i(0, 4)
	sandbox.editor.place_piece(&"necromancer_king", "black", king_square)
	sandbox.editor.place_piece(&"knight", "white", Vector2i(2, 3))
	sandbox._set_mode(sandbox.Mode.PLAY)
	await model.submit_move(model.board[2][3], king_square)
	_check(model.board[0][4].current_hp == 1, "a knight hit leaves the Necromancer at one HP", failures)
	sandbox._set_mode(sandbox.Mode.EDIT)
	sandbox.undo()
	var bar := view.get_piece_node(king_square).get_node("HpBar")
	var full_width: float = bar.get_node("Background").scale.x
	_check(is_equal_approx(bar.get_node("Foreground").scale.x, full_width), "Undo shows a full HP bar before the hit", failures)
	sandbox.redo()
	bar = view.get_piece_node(king_square).get_node("HpBar")
	_check(is_equal_approx(bar.get_node("Foreground").scale.x, full_width * 0.5), "Redo immediately shows the Necromancer's half-full HP bar after the hit", failures)
	await _check_charge_highlights_after_redo(sandbox, failures)
	sandbox._on_preset_selected(1)
	model.forced_pass_delay_seconds = 0.0
	sandbox._set_mode(sandbox.Mode.PLAY)
	await get_tree().process_frame
	_check(model.battle_over and model.battle_result == "draw" and not model.forced_pass_in_progress, "entering Play Mode explicitly resolves an unplayable authored position", failures)
	_check(not sandbox.game.automatically_request_exit and not sandbox.game.get_node("CanvasLayer/ResultOverlay").visible, "completed sandbox battles remain on the final board without a result popup", failures)
	_check(not sandbox.mode_button.disabled and not sandbox.view_side_button.disabled, "sandbox controls remain available after battle completion", failures)
	if failures.is_empty():
		print("BOARD SANDBOX CHARACTERIZATION: PASS")
		get_tree().quit(0)
	else:
		for failure in failures: printerr(" - ", failure)
		get_tree().quit(1)

func _check_charge_highlights_after_redo(sandbox: BoardSandbox, failures: Array[String]) -> void:
	sandbox._on_preset_selected(1)
	var origin := Vector2i(4, 0)
	var landing := Vector2i(4, 7)
	sandbox.editor.place_piece(&"minotaur_king", "white", origin)
	sandbox.editor.place_piece(&"classic_king", "black", Vector2i(0, 0))
	sandbox.ai_sides = {"white": true, "black": false}
	sandbox._configure_ai(ChessCpuPlayer.ExecutionMode.MANUAL)
	sandbox.model.set_active_ability_cooldowns_disabled(true)
	sandbox._set_mode(sandbox.Mode.PLAY)
	_check(await sandbox.model.submit_active_ability(sandbox.model.get_king("white"), landing), "AI Charge reaches the wall", failures)
	sandbox._set_mode(sandbox.Mode.EDIT)
	sandbox.undo()
	sandbox.redo()
	var presentation := sandbox.board_presentation
	_check(presentation.get_last_move_highlights().is_empty(), "Edit mode hides the last-move highlights after Redo", failures)
	sandbox._set_mode(sandbox.Mode.PLAY)
	_check(presentation.get_last_move_highlights() == [origin, landing], "resuming after Redo restores the Charge's actual endpoints", failures)
	sandbox._set_mode(sandbox.Mode.EDIT)


func _check_manual_ai_visibility(sandbox: BoardSandbox, expected: bool, failures: Array[String]) -> void:
	for control in [sandbox.think_button, sandbox.execute_button, sandbox.step_button, sandbox.thought_label]:
		_check(control.is_visible_in_tree() == expected, "%s visibility follows AI Mode %s" % [control.text, sandbox.ai_mode_buttons[sandbox.ai_mode].text], failures)


func _check_ai_seed_control(sandbox: BoardSandbox, failures: Array[String]) -> void:
	var dice := sandbox.random_seed_check
	var field := sandbox.seed_spin
	var initial := sandbox.seed_value
	_check(dice.button_pressed and dice.icon != null and initial == int(field.value) and initial == sandbox.history.metadata[0].context.seed, "sandbox starts with a visible, recorded random AI seed", failures)
	_check(sandbox.panel.get_global_rect().encloses(dice.get_global_rect()) and field.get_global_rect().end.x <= dice.get_global_rect().position.x, "dice checkbox fits inside the panel beside the seed field", failures)
	_check(sandbox.game.white_cpu_player.rng.seed == initial and sandbox.game.black_cpu_player.rng.seed == initial, "both CPUs receive the displayed seed at startup", failures)
	sandbox.editor.clear_board()
	sandbox.undo()
	sandbox.redo()
	_check(sandbox.seed_value == initial, "editing and browsing history preserve the random seed", failures)
	seed(137) # Rolls Rhetorician and Cannon.
	sandbox.reset_button.pressed.emit()
	_check(sandbox.model.get_king("white") is RhetoricianKing and sandbox.model.get_king("black") is CannonKing, "Reset button rolls both armies again", failures)
	_check(sandbox.seed_value != initial and sandbox.seed_value == sandbox.history.metadata[0].context.seed, "reset rolls and records a new random seed", failures)
	field.get_line_edit().text = "20261215"
	field.apply()
	seed(44)
	_press_key(sandbox, KEY_R)
	_check(sandbox.model.board[6][3] is LeviathanKing and sandbox.model.board[7][4] == sandbox.model.board[6][3] and sandbox.model.board[0][3] is LeviathanKing and sandbox.model.board[1][4] == sandbox.model.board[0][3], "R immediately rerolls both armies with their correct footprints", failures)
	_check(sandbox.history.entries.size() == 1 and sandbox.history.entries[0].pieces.size() == 26 and sandbox.seed_value == 20261215, "reroll creates a fresh double-Leviathan baseline and preserves a fixed AI seed", failures)
	_check(not sandbox.model.get_king("white").initial_cooldown_turn_pending and sandbox.model.get_king("black").initial_cooldown_turn_pending, "reset starts White on its first playable turn", failures)
	sandbox._on_preset_selected(0)
	_check(not dice.button_pressed and sandbox.seed_value == 20261215 and sandbox.game.black_cpu_player.rng.seed == 20261215, "typing a seed switches to fixed mode and preserves it on a fresh preset", failures)
	dice.button_pressed = true
	_check(sandbox.seed_value != 20261215 and sandbox.seed_value == int(field.value), "enabling the dice rolls a seed into the field", failures)


func _check_king_motes_after_edit(adapter: ChessPresentationAdapter, edit: String, failures: Array[String]) -> void:
	for color in ["white", "black"]:
		var magic := adapter.get_king_magic_controller(color)
		var cooldown := magic.cooldown_presentation
		var king := magic.king.model as KingPiece
		_check(cooldown.motes.size() == king.current_cooldown and cooldown.motes.all(func(mote): return mote.visible and mote.motion_state == ChessCooldownMote2D.MotionState.ORBITING), "%s's cooldown motes are in orbit after %s" % [color, edit], failures)
		_check(cooldown.next_release_player == 0, "%s's mote release sound stays silent after %s" % [color, edit], failures)

func _count(model: ChessBoardModel) -> int:
	var count := 0
	for row in model.board:
		for piece in row:
			if piece != null: count += 1
	return count

func _find_square(view: ChessBoardView, coordinate: Vector2i) -> SquareView:
	for square in view.get_node("Squares").get_children():
		if square.coordinate == coordinate:
			return square as SquareView
	return null

func _timers_nonnegative(model: ChessBoardModel) -> bool:
	for row in model.board:
		for piece in row:
			if piece != null:
				if piece.stun_timer < 0:
					return false
				if piece is KingPiece and (piece as KingPiece).current_cooldown < 0:
					return false
	return true

func _check(condition: bool, message: String, failures: Array[String]) -> void:
	if not condition: failures.append(message)

func _press_key(sandbox, keycode: Key, echo := false) -> void:
	var event := InputEventKey.new()
	event.keycode = keycode
	event.pressed = true
	event.echo = echo
	sandbox._unhandled_key_input(event)
