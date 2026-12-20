extends Node
class_name ChessGame

## Coordinates battle-level state without owning chess rules.
## The model reports a winning color; this node translates it into a
## player-facing win/loss/draw result for UI and future overworld flow.

signal battle_completed(player_result: String)
signal battle_exit_requested(player_result: String)
signal opening_completed()
signal white_activation_completed()
signal opening_start_requested()
signal king_fatal_impact_presented()

const OpeningDirector := preload("res://scripts/view/chess_battle_opening_director.gd")
const DEFAULT_PLAYER_PRESENTATION := preload("res://assets/player_army_presentation.tres")
const DEFAULT_OPPONENT_PRESENTATION := preload("res://assets/opponent_army_presentation.tres")
const DEFAULT_BATTLE_PRESENTATION := preload("res://assets/boards/presentations/default_battle_presentation.tres")

enum ControlMode {
	CPU_VS_CPU,
	PLAYER_VS_CPU,
	PLAYER_VS_PLAYER,
}

@onready var model: ChessBoardModel = $ChessModel
@onready var controller: ChessBoardController = $ChessController
@onready var white_cpu_player: ChessCpuPlayer = $WhiteCpuPlayer
@onready var black_cpu_player: ChessCpuPlayer = $BlackCpuPlayer
@onready var screen_shake: Node = $ScreenShake
@export_enum("white", "black") var player_color: String = "white"
@export var control_mode: ControlMode = ControlMode.CPU_VS_CPU
@export var player_hand_style: Resource
@export var opponent_hand_style: Resource
@export var player_presentation: Resource
@export var opponent_presentation: Resource
@export var battle_presentation: ChessBattlePresentationProfile
@export var play_opening_presentation := true
## Persistent scene hosts may stage the initialized battle behind a blackout,
## then explicitly release its opening on the visual reveal frame.
@export var defer_opening_start := false
## Games that skip the opening normally begin with the same small placement
## variation the hands would have produced. Editor-oriented scenes can disable it.
@export var apply_initial_piece_placement_variation := true
## Editor hosts can suppress rule progression while rebuilding authored positions.
## Normal startup and completed gameplay actions still resolve unplayable turns.
@export var resolve_unplayable_turns_after_rebuild := true
## Production battles return to their host after briefly holding on the final
## position. Developer surfaces leave this disabled so the board remains editable.
@export var automatically_request_exit := false
@export_range(0.0, 10.0, 0.1) var automatic_exit_delay := 3.0
var completed_player_result: String = ""
var opening_director: ChessBattleOpeningDirector
var _white_turn_released := false
var _black_activation_barrier_started := false
var presentation_seed := 0
var _opening_start_released := false
var _lunacy_displays: Dictionary = {}
var _quiver_displays: Dictionary = {}
var _movement_grant_panel: PanelContainer
var _promotion_panel: PanelContainer
var _performance_cycle_panel: PanelContainer
var _performance_cycle_label: Label

var opening_in_progress: bool:
	get:
		return is_instance_valid(opening_director) and opening_director.is_running

var opening_pending: bool:
	get:
		return is_instance_valid(opening_director) and opening_director.is_pending

func _ready() -> void:
	player_color = _normalize_color(player_color)
	if battle_presentation == null:
		battle_presentation = DEFAULT_BATTLE_PRESENTATION
	if player_presentation == null:
		player_presentation = DEFAULT_PLAYER_PRESENTATION
	if opponent_presentation == null:
		opponent_presentation = DEFAULT_OPPONENT_PRESENTATION
	var board_view := get_node_or_null("CanvasLayer/ChessBoard") as ChessBoardView
	var canvas_layer := get_node_or_null("CanvasLayer") as CanvasLayer
	var battle_ui := get_node_or_null("UI") as Control
	if screen_shake != null:
		screen_shake.configure([canvas_layer], [battle_ui])
	_apply_battle_presentation(board_view)
	_apply_army_presentations(board_view)
	presentation_seed = int(Time.get_ticks_usec() & 0x7fffffff) if presentation_seed == 0 else presentation_seed
	if board_view != null:
		board_view.set_piece_placement_seed(presentation_seed)
	var adapter := get_node_or_null("ChessPresentationAdapter") as ChessPresentationAdapter
	if adapter != null:
		adapter.configure_army_presentations(player_color, player_presentation, opponent_presentation)
		adapter.king_fatal_impact_presented.connect(func(): king_fatal_impact_presented.emit())
	set_viewing_color(player_color)
	if model == null:
		printerr("ChessGame has no ChessBoardModel assigned.")
		return
	_create_lunacy_displays()
	_create_quiver_displays()
	_create_performance_cycle_display()
	_layout_side_ui(player_color)
	if not get_viewport().size_changed.is_connected(_on_lunacy_viewport_resized):
		get_viewport().size_changed.connect(_on_lunacy_viewport_resized)
	call_deferred(&"_layout_lunacy_displays")
	if not model.lunacy_changed.is_connected(_on_lunacy_changed):
		model.lunacy_changed.connect(_on_lunacy_changed)
	if not model.archer_state_changed.is_connected(_on_archer_ui_state_changed):
		model.archer_state_changed.connect(_on_archer_ui_state_changed)
	if not model.turn_changed.is_connected(_on_performance_turn_changed):
		model.turn_changed.connect(_on_performance_turn_changed)
	if not model.movement_type_selection_requested.is_connected(_on_movement_type_selection_requested):
		model.movement_type_selection_requested.connect(_on_movement_type_selection_requested)
	if not model.promotion_selection_requested.is_connected(_on_promotion_selection_requested):
		model.promotion_selection_requested.connect(_on_promotion_selection_requested)
	_refresh_fool_objective()
	_refresh_lunacy_displays()
	_refresh_quiver_displays()
	_refresh_performance_cycle_display()

	if not model.battle_finished.is_connected(_on_battle_finished):
		model.battle_finished.connect(_on_battle_finished)
	if not model.board_rebuilt.is_connected(_on_board_rebuilt):
		model.board_rebuilt.connect(_on_board_rebuilt)
	if not model.settled_action_completed.is_connected(_on_settled_action_completed):
		model.settled_action_completed.connect(_on_settled_action_completed)
	_configure_participants(false)
	controller.is_input_locked = play_opening_presentation
	if play_opening_presentation and board_view != null and adapter != null:
		opening_director = OpeningDirector.new()
		opening_director.name = "BattleOpeningDirector"
		add_child(opening_director)
		opening_director.configure(model, board_view, adapter, adapter.presentation_policy, player_color, player_presentation, opponent_presentation)
		opening_director.opening_seed = presentation_seed
		if defer_opening_start and not _opening_start_released:
			await opening_start_requested
		else:
			_opening_start_released = true
		await opening_director.play()
	elif board_view != null and apply_initial_piece_placement_variation:
		board_view.ensure_all_hand_placements()
	await model.resolve_unplayable_turns()
	controller.is_input_locked = model.battle_over
	_configure_participants(true)
	_white_turn_released = true
	if not model.battle_over and adapter != null:
		adapter.present_playable_turn(model.current_turn)
	if opening_director == null or not opening_director.is_pending:
		opening_completed.emit()
	else:
		white_activation_completed.emit()


func start_opening_presentation() -> void:
	if _opening_start_released:
		return
	_opening_start_released = true
	opening_start_requested.emit()


func _configure_participants(enable_automatic_players: bool) -> void:
	match control_mode:
		ControlMode.CPU_VS_CPU:
			controller.configure_player_controlled_colors([])
			white_cpu_player.configure(enable_automatic_players, "white")
			black_cpu_player.configure(enable_automatic_players, "black")
		ControlMode.PLAYER_VS_CPU:
			var opponent_color := model.get_other_color(player_color)
			controller.configure_player_controlled_colors([player_color])
			white_cpu_player.configure(enable_automatic_players and opponent_color == "white", "white")
			black_cpu_player.configure(enable_automatic_players and opponent_color == "black", "black")
		ControlMode.PLAYER_VS_PLAYER:
			controller.configure_player_controlled_colors(["white", "black"])
			white_cpu_player.configure(false, "white")
			black_cpu_player.configure(false, "black")

func _on_battle_finished(winner_color: String) -> void:
	var player_result: String

	if winner_color == "draw":
		player_result = "draw"
	elif winner_color == player_color:
		player_result = "win"
	else:
		player_result = "loss"

	completed_player_result = player_result
	battle_completed.emit(player_result)
	if automatically_request_exit:
		_request_automatic_exit(player_result)


func _request_automatic_exit(player_result: String) -> void:
	if automatic_exit_delay > 0.0:
		await get_tree().create_timer(automatic_exit_delay).timeout
	if completed_player_result != player_result or not automatically_request_exit:
		return
	battle_exit_requested.emit(player_result)

func _on_result_confirmed() -> void:
	if completed_player_result.is_empty():
		return
	battle_exit_requested.emit(completed_player_result)

func _on_board_rebuilt(_board: Array) -> void:
	if is_instance_valid(_movement_grant_panel): _movement_grant_panel.queue_free()
	if is_instance_valid(_promotion_panel): _promotion_panel.queue_free()
	_movement_grant_panel = null
	_promotion_panel = null
	_refresh_fool_objective()
	_refresh_lunacy_displays()
	_refresh_quiver_displays()
	_refresh_performance_cycle_display()
	if opening_pending:
		opening_director.cancel()
		if _white_turn_released:
			opening_completed.emit()
	if not model.battle_over:
		completed_player_result = ""
		if not opening_pending and resolve_unplayable_turns_after_rebuild:
			model.resolve_unplayable_turns()
		return
	if model.battle_result == "draw":
		completed_player_result = "draw"
	elif model.battle_result == player_color:
		completed_player_result = "win"
	else:
		completed_player_result = "loss"


func _refresh_fool_objective() -> void:
	var ui := get_node_or_null("LunacyLayer/LunacyUI") as Control
	if ui == null: return
	var label := ui.get_node_or_null("FoolObjective") as Label
	if model.fool_captures.is_empty():
		if label != null: label.hide()
		return
	if label == null:
		label = Label.new()
		label.name = "FoolObjective"
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		ui.add_child(label)
		label.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
		label.offset_left = -240
		label.offset_right = 240
		label.offset_top = 8
		label.add_theme_font_size_override("font_size", 26)
		label.add_theme_constant_override("outline_size", 4)
	var pieces := model.capture_position().pieces
	if model.fool_captures.size() == 2:
		label.text = "Red %d  ·  Black %d" % [FoolCoreRules.remaining(pieces, "white"), FoolCoreRules.remaining(pieces, "black")]
	else:
		var color := String(model.fool_captures.keys()[0])
		var goal := FoolCoreRules.GOAL
		if model.battle_over and (model.victory_reason == "six_captures" or model.fool_captures[color] > goal):
			goal = FoolCoreRules.LEGACY_GOAL
		label.text = "Fool captures %d/%d  ·  Checkers remaining %d/12" % [model.fool_captures[color], goal, FoolCoreRules.remaining(pieces, color)]
	if model.battle_over:
		var reasons := {"capture_goal": "%d captures" % FoolCoreRules.GOAL, "six_captures": "Six captures", "checkers_eliminated": "All checkers taken", "immobilized": "No legal move", "king_defeated": "King defeated"}
		label.text += "\n" + ("Draw" if model.battle_result == "draw" else "%s wins · %s" % [model.battle_result.capitalize(), reasons.get(model.victory_reason, "Match complete")])
	label.show()


func _on_settled_action_completed() -> void:
	_refresh_fool_objective()
	var adapter := get_node_or_null("ChessPresentationAdapter") as ChessPresentationAdapter
	if not opening_pending:
		if not model.battle_over and adapter != null:
			adapter.present_playable_turn(model.current_turn)
		return
	if (
		_black_activation_barrier_started
		or not _white_turn_released
		or opening_director.stage != ChessBattleOpeningDirector.Stage.AWAITING_BLACK_ACTIVATION
		or (model.current_turn != "black" and not model.battle_over)
		or not model.is_settled()
	):
		return
	_black_activation_barrier_started = true
	controller.is_input_locked = true
	_configure_participants(false)
	if model.battle_over:
		opening_director.finish_immediately()
	else:
		await opening_director.play_black_activation()
	controller.is_input_locked = model.battle_over
	if not model.battle_over:
		_configure_participants(true)
		if adapter != null:
			adapter.present_playable_turn(model.current_turn)
	opening_completed.emit()

func restart_battle() -> void:
	get_tree().reload_current_scene()


## Changes presentation perspective only. Controller ownership, CPUs, turn state,
## and the authoritative position are intentionally unaffected.
func set_viewing_color(color: String) -> void:
	var normalized := _normalize_color(color)
	var board_view := get_node_or_null("CanvasLayer/ChessBoard") as ChessBoardView
	if board_view != null:
		board_view.set_viewing_color(normalized)
		_apply_army_presentations(board_view)
	var adapter := get_node_or_null("ChessPresentationAdapter") as ChessPresentationAdapter
	if adapter != null:
		adapter.refresh_magic_controllers()
	_layout_side_ui(normalized)


func _apply_army_presentations(board_view: ChessBoardView) -> void:
	if board_view == null:
		return
	var player_style: Resource = player_presentation.hand_style if player_presentation != null else player_hand_style
	var opponent_style: Resource = opponent_presentation.hand_style if opponent_presentation != null else opponent_hand_style
	var player_placement: Resource = player_presentation.piece_placement if player_presentation != null else null
	var opponent_placement: Resource = opponent_presentation.piece_placement if opponent_presentation != null else null
	if player_color == "white":
		board_view.set_piece_placement_profiles(player_placement, opponent_placement)
	else:
		board_view.set_piece_placement_profiles(opponent_placement, player_placement)
	if board_view.viewing_color == player_color:
		board_view.set_hand_styles(player_style, opponent_style)
	else:
		board_view.set_hand_styles(opponent_style, player_style)


func _apply_battle_presentation(board_view: ChessBoardView) -> void:
	if board_view != null and battle_presentation != null and battle_presentation.board_style != null:
		board_view.visual_style = battle_presentation.board_style


func _layout_side_ui(viewing_color: String) -> void:
	var white_container := get_node_or_null("UI/WhitePlayerUIContainer") as MarginContainer
	var black_container := get_node_or_null("UI/BlackPlayerUIContainer") as MarginContainer
	if white_container == null or black_container == null:
		return
	_place_side_ui(white_container, viewing_color == "white")
	_place_side_ui(black_container, viewing_color == "black")
	_layout_lunacy_display("white", viewing_color == "white")
	_layout_lunacy_display("black", viewing_color == "black")
	_layout_quiver_display("white", viewing_color == "white")
	_layout_quiver_display("black", viewing_color == "black")

func _create_lunacy_displays() -> void:
	var ui := get_node_or_null("LunacyLayer/LunacyUI") as Control
	if ui == null:
		return
	for color in ["white", "black"]:
		var panel := ui.get_node_or_null("%sLunacyDisplay" % color.capitalize()) as PanelContainer
		if panel == null:
			panel = PanelContainer.new()
			panel.name = "%sLunacyDisplay" % color.capitalize()
			panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
			panel.z_index = 50
			var label := Label.new()
			label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			label.custom_minimum_size = Vector2(150.0, 54.0)
			panel.add_child(label)
			ui.add_child(panel)
		_lunacy_displays[color] = panel

func _create_quiver_displays() -> void:
	var ui := get_node_or_null("LunacyLayer/LunacyUI") as Control
	if ui == null:
		return
	for color in ["white", "black"]:
		var panel := PanelContainer.new()
		panel.name = "%sQuiverDisplay" % color.capitalize()
		panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
		panel.z_index = 50
		var label := Label.new()
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		label.custom_minimum_size = Vector2(150.0, 54.0)
		panel.add_child(label)
		ui.add_child(panel)
		_quiver_displays[color] = panel

func _create_performance_cycle_display() -> void:
	var ui := get_node_or_null("LunacyLayer/LunacyUI") as Control
	if ui == null:
		return
	_performance_cycle_panel = PanelContainer.new()
	_performance_cycle_panel.name = "PerformanceCycleDisplay"
	_performance_cycle_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_performance_cycle_panel.z_index = 50
	_performance_cycle_panel.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_performance_cycle_panel.offset_left = -300.0
	_performance_cycle_panel.offset_top = -198.0
	_performance_cycle_panel.offset_right = 300.0
	_performance_cycle_panel.offset_bottom = -54.0
	var panel_style := StyleBoxFlat.new()
	panel_style.bg_color = Color(0.07, 0.055, 0.10, 0.92)
	panel_style.border_color = Color(0.66, 0.52, 0.24, 0.95)
	panel_style.set_border_width_all(3)
	panel_style.set_corner_radius_all(21)
	panel_style.shadow_color = Color(0.0, 0.0, 0.0, 0.55)
	panel_style.shadow_size = 15
	_performance_cycle_panel.add_theme_stylebox_override("panel", panel_style)
	_performance_cycle_label = Label.new()
	_performance_cycle_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_performance_cycle_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_performance_cycle_label.add_theme_font_size_override("font_size", 36)
	_performance_cycle_label.add_theme_color_override("font_shadow_color", Color(0.0, 0.0, 0.0, 0.9))
	_performance_cycle_label.add_theme_constant_override("shadow_offset_x", 3)
	_performance_cycle_label.add_theme_constant_override("shadow_offset_y", 3)
	_performance_cycle_panel.add_child(_performance_cycle_label)
	ui.add_child(_performance_cycle_panel)

func _layout_lunacy_display(color: String, near_player: bool) -> void:
	var panel := _lunacy_displays.get(color) as PanelContainer
	if panel == null:
		return
	var board_view := get_node_or_null("CanvasLayer/ChessBoard") as ChessBoardView
	if board_view == null or board_view.projection.corners.is_empty():
		return
	var outline := board_view.projection.get_board_outline()
	var minimum := outline[0]
	var maximum := outline[0]
	for point in outline:
		minimum = minimum.min(point)
		maximum = maximum.max(point)
	var panel_size := Vector2(150.0, 54.0)
	var gap := 16.0
	var screen_edge_margin := 26.0
	var viewport_height := get_viewport().get_visible_rect().size.y
	panel.set_anchors_preset(Control.PRESET_TOP_LEFT)
	if near_player:
		panel.position = Vector2(maximum.x + gap, viewport_height - panel_size.y - screen_edge_margin)
	else:
		panel.position = Vector2(minimum.x - panel_size.x - gap, screen_edge_margin)

func _layout_quiver_display(color: String, near_player: bool) -> void:
	var panel := _quiver_displays.get(color) as PanelContainer
	if panel == null:
		return
	var board_view := get_node_or_null("CanvasLayer/ChessBoard") as ChessBoardView
	if board_view == null or board_view.projection.corners.is_empty():
		return
	var outline := board_view.projection.get_board_outline()
	var minimum := outline[0]
	var maximum := outline[0]
	for point in outline:
		minimum = minimum.min(point)
		maximum = maximum.max(point)
	var panel_size := Vector2(150.0, 54.0)
	var gap := 16.0
	var screen_edge_margin := 26.0
	var viewport_height := get_viewport().get_visible_rect().size.y
	panel.set_anchors_preset(Control.PRESET_TOP_LEFT)
	panel.position = Vector2(maximum.x + gap, viewport_height - panel_size.y - screen_edge_margin) if near_player else Vector2(minimum.x - panel_size.x - gap, screen_edge_margin)

func _layout_lunacy_displays() -> void:
	var board_view := get_node_or_null("CanvasLayer/ChessBoard") as ChessBoardView
	var viewing_color := board_view.viewing_color if board_view != null else player_color
	_layout_lunacy_display("white", viewing_color == "white")
	_layout_lunacy_display("black", viewing_color == "black")
	_layout_quiver_display("white", viewing_color == "white")
	_layout_quiver_display("black", viewing_color == "black")

func _on_lunacy_viewport_resized() -> void:
	call_deferred(&"_layout_lunacy_displays")

func _on_lunacy_changed(_color: String, _value: int, _remaining: int) -> void:
	_refresh_lunacy_displays()

func _on_archer_ui_state_changed(_king: ArcherKing, _state: StringName, _message: String) -> void:
	_refresh_quiver_displays()

func _on_performance_turn_changed(_current_turn: String) -> void:
	_refresh_performance_cycle_display()

func _on_movement_type_selection_requested(king: QuarterlyInitiativeKing, _target: ModelPiece, options: Array[StringName]) -> void:
	if not controller.is_player_controlled(king.color):
		return
	if is_instance_valid(_movement_grant_panel):
		_movement_grant_panel.queue_free()
	_movement_grant_panel = PanelContainer.new()
	_movement_grant_panel.name = "MovementGrantPanel"
	get_node("LunacyLayer/LunacyUI").add_child(_movement_grant_panel)
	_movement_grant_panel.set_anchors_preset(Control.PRESET_CENTER)
	_movement_grant_panel.offset_left = -190.0
	_movement_grant_panel.offset_top = -40.0
	_movement_grant_panel.offset_right = 190.0
	_movement_grant_panel.offset_bottom = 40.0
	_movement_grant_panel.z_index = 100
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	_movement_grant_panel.add_child(row)
	for option in options:
		var button := Button.new()
		button.text = String(option).capitalize()
		button.custom_minimum_size = Vector2(88.0, 64.0)
		button.pressed.connect(_submit_movement_type_grant.bind(option))
		row.add_child(button)

func _submit_movement_type_grant(movement_type: StringName) -> void:
	if not model.submit_movement_type_grant(movement_type):
		return
	if is_instance_valid(_movement_grant_panel):
		_movement_grant_panel.queue_free()
	_movement_grant_panel = null


func _on_promotion_selection_requested(pawn: ModelPiece, options: Array[StringName]) -> void:
	if not controller.is_player_controlled(pawn.color):
		return
	if is_instance_valid(_promotion_panel):
		_promotion_panel.queue_free()
	_promotion_panel = PanelContainer.new()
	_promotion_panel.name = "PromotionPanel"
	get_node("LunacyLayer/LunacyUI").add_child(_promotion_panel)
	_promotion_panel.set_anchors_preset(Control.PRESET_CENTER)
	_promotion_panel.offset_left = -110.0
	_promotion_panel.offset_top = -75.0
	_promotion_panel.offset_right = 110.0
	_promotion_panel.offset_bottom = 75.0
	_promotion_panel.z_index = 100
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 8)
	_promotion_panel.add_child(grid)
	for option in options:
		var button := Button.new()
		button.text = String(option).capitalize()
		button.custom_minimum_size = Vector2(96.0, 64.0)
		button.pressed.connect(_submit_promotion_selection.bind(option))
		grid.add_child(button)


func _submit_promotion_selection(piece_type: StringName) -> void:
	if not model.submit_promotion_selection(piece_type):
		return
	if is_instance_valid(_promotion_panel):
		_promotion_panel.queue_free()
	_promotion_panel = null

func _refresh_lunacy_displays() -> void:
	if model == null:
		return
	for color in ["white", "black"]:
		var panel := _lunacy_displays.get(color) as PanelContainer
		if panel == null:
			continue
		var king := model.get_king(color)
		panel.visible = king is RhetoricianKing
		if not panel.visible:
			continue
		var value := int(model.lunacy_by_color.get(color, 0))
		var remaining := int(model.socratic_turns_by_color.get(color, 0))
		var label := panel.get_child(0) as Label
		label.text = "Socratic Lunacy: %d turn%s" % [remaining, "" if remaining == 1 else "s"] if remaining > 0 else "Lunacy: %d / 5" % value

func _refresh_quiver_displays() -> void:
	if model == null:
		return
	for color in ["white", "black"]:
		var panel := _quiver_displays.get(color) as PanelContainer
		if panel == null:
			continue
		var king := model.get_king(color)
		panel.visible = king is ArcherKing and (king as ArcherKing).uses_quiver()
		if panel.visible:
			(panel.get_child(0) as Label).text = "Quiver: %d / 2" % (king as ArcherKing).arrows

func _refresh_performance_cycle_display() -> void:
	if model == null or _performance_cycle_panel == null or _performance_cycle_label == null:
		return
	var quarterly_in_play := model.get_king("white") is QuarterlyInitiativeKing or model.get_king("black") is QuarterlyInitiativeKing
	_performance_cycle_panel.visible = quarterly_in_play
	if not quarterly_in_play:
		return
	var upcoming_turn := model.global_turn_number
	var turns_until_cycle := posmod(4 - posmod(upcoming_turn, 4), 4)
	if turns_until_cycle == 0:
		_performance_cycle_label.text = "TURN %d\nPERFORMANCE CYCLE" % upcoming_turn
		_performance_cycle_label.add_theme_color_override("font_color", Color(1.0, 0.80, 0.32))
	else:
		_performance_cycle_label.text = "TURN %d  •  CYCLE IN %d" % [upcoming_turn, turns_until_cycle]
		_performance_cycle_label.add_theme_color_override("font_color", Color(0.92, 0.87, 0.74))


func _place_side_ui(container: MarginContainer, near_player: bool) -> void:
	container.set_anchors_preset(Control.PRESET_BOTTOM_WIDE if near_player else Control.PRESET_TOP_WIDE)
	container.offset_left = 0.0
	container.offset_right = 0.0
	container.offset_top = -125.0 if near_player else 0.0
	container.offset_bottom = 0.0 if near_player else 125.0
	for margin_name in ["margin_left", "margin_top", "margin_right", "margin_bottom"]:
		container.add_theme_constant_override(margin_name, 0)
	container.add_theme_constant_override("margin_left" if near_player else "margin_right", 50)
	container.add_theme_constant_override("margin_bottom" if near_player else "margin_top", 50)
	var button := container.get_child(0) as Control if container.get_child_count() > 0 else null
	if button != null:
		button.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN if near_player else Control.SIZE_SHRINK_END
		button.size_flags_vertical = Control.SIZE_SHRINK_END if near_player else Control.SIZE_SHRINK_BEGIN


func _normalize_color(color: String) -> String:
	return "black" if color == "black" else "white"
