extends HBoxContainer

const ArtProfile := preload("res://scripts/view/piece_art_profile.gd")
const BATTLE_STYLE := preload("res://assets/boards/presentations/default_battle_presentation.tres")

## Catalog ID of a 2×2 king with a normal starting formation.
@export var king_type: StringName = &"leviathan_king"

@onready var board: ChessBoardView = %ChessBoard
@onready var controls: VBoxContainer = %Controls
@onready var preview: SubViewport = %Preview
@onready var table: ChessEnvironmentSurface = %Table

var kings: Array[PieceView] = []
var profile_path: String
var saved: ArtProfile
var draft: ArtProfile
var height_control: SpinBox
var x_control: SpinBox
var y_control: SpinBox
var dimensions: Label
var status: Label
var save_button: Button
var revert_button: Button


func _ready() -> void:
	board.visual_style = BATTLE_STYLE.board_style
	preview.size_changed.connect(_resize_table)
	_resize_table()

	var model := ChessBoardModel.new()
	model.startup_mode = ChessBoardModel.StartupMode.EMPTY
	add_child(model)
	status = Label.new()
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	controls.add_child(status)
	if ChessPieceCatalog.footprint(king_type, Vector2i.ZERO).size() != 4:
		status.text = "Choose a 2×2 king in the lab scene's Inspector."
		return
	if not model.load_position(ChessPositionPresets.normal_start(king_type, king_type)):
		status.text = "Could not load the starting armies for %s." % king_type
		return
	var views := board.rebuild_board(model.board)
	for color in ["white", "black"]:
		kings.append(views[model.get_king(color)])
	profile_path = kings[0].art_profile.resource_path
	_build_controls()
	_reload_profile()


func _resize_table() -> void:
	table.configure(Vector2(preview.size), BATTLE_STYLE.environment_style)


func _build_controls() -> void:
	var title := Label.new()
	title.text = "2×2 King Placement"
	title.add_theme_font_size_override("font_size", 24)
	controls.add_child(title)
	var source := Label.new()
	var texture := kings[0].sprite.texture
	source.text = "%s · %d × %d px" % [ChessPieceCatalog.get_definition(king_type).name, texture.get_width(), texture.get_height()]
	controls.add_child(source)
	controls.add_child(HSeparator.new())

	height_control = _add_slider("Display height", 1, 256)
	x_control = _add_slider("Horizontal offset", -64, 64)
	y_control = _add_slider("Vertical offset", -64, 64)
	dimensions = Label.new()
	dimensions.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	controls.add_child(dimensions)
	controls.add_child(HSeparator.new())

	var footprints := CheckButton.new()
	footprints.text = "Show occupied squares"
	footprints.toggled.connect(_show_footprints)
	controls.add_child(footprints)
	var flip := Button.new()
	flip.text = "Flip board"
	flip.pressed.connect(func():
		board.set_viewing_color("black" if board.viewing_color == "white" else "white"))
	controls.add_child(flip)
	controls.add_child(HSeparator.new())
	save_button = Button.new()
	save_button.text = "Publish to Game"
	save_button.disabled = true
	save_button.pressed.connect(_save_profile)
	controls.add_child(save_button)
	revert_button = Button.new()
	revert_button.text = "Revert edits"
	revert_button.pressed.connect(_reload_profile)
	controls.add_child(revert_button)
	controls.move_child(status, -1)


func _add_slider(caption: String, low: float, high: float) -> SpinBox:
	var row := HBoxContainer.new()
	controls.add_child(row)
	var label := Label.new()
	label.text = caption
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(label)
	var field := SpinBox.new()
	field.min_value = low
	field.max_value = high
	field.step = 0.5
	row.add_child(field)
	var slider := HSlider.new()
	controls.add_child(slider)
	field.share(slider)
	field.value_changed.connect(_on_value_changed)
	return field


func _on_value_changed(_value: float) -> void:
	if draft == null:
		return
	draft.display_height = height_control.value
	draft.board_offset = Vector2(x_control.value, y_control.value)
	_refresh_preview()


func _refresh_preview() -> void:
	for king in kings:
		king.update_sprite(draft)
		king.position = board.get_piece_rest_position(king, king.coordinate)
	var texture := kings[0].sprite.texture
	var width := texture.get_width() * draft.texture_scale(texture)
	dimensions.text = "%.1f × %.1f board units" % [width, draft.display_height]
	var dirty := draft.display_height != saved.display_height or draft.board_offset != saved.board_offset
	save_button.disabled = not dirty
	revert_button.disabled = not dirty
	status.text = "Unsaved edits" if dirty else "Using saved placement"


func _show_footprints(enabled: bool) -> void:
	board.clear_highlights()
	if enabled:
		var squares: Array[Vector2i] = []
		for king in kings:
			squares.append_array(ChessPieceCatalog.footprint(king_type, king.coordinate))
		board.highlight_squares(squares)


func _reload_profile() -> void:
	var latest := ResourceLoader.load(profile_path, "", ResourceLoader.CACHE_MODE_IGNORE) as ArtProfile
	if latest == null:
		status.text = "Could not load %s" % profile_path
		return
	saved = latest
	draft = saved.duplicate() as ArtProfile
	height_control.set_value_no_signal(draft.display_height)
	x_control.set_value_no_signal(draft.board_offset.x)
	y_control.set_value_no_signal(draft.board_offset.y)
	_refresh_preview()


func _save_profile() -> void:
	# Merge these two fields into the latest profile so separately authored
	# textures, materials and grip anchors survive a tuning session.
	var latest := ResourceLoader.load(profile_path, "", ResourceLoader.CACHE_MODE_IGNORE) as ArtProfile
	if latest == null:
		status.text = "Could not load %s" % profile_path
		return
	latest.display_height = draft.display_height
	latest.board_offset = draft.board_offset
	var error := ResourceSaver.save(latest, profile_path)
	if error != OK:
		status.text = "Save failed (%s)" % error_string(error)
		return
	_reload_profile()
