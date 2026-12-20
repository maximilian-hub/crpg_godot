#~~~~~~~~NEW FILE: piece.gd~~~~~~~~~~~~
# Attached to the piece scene.
# The View layer for each piece.

extends Area2D
class_name PieceView

const WHITE_PALETTE_SHADER := preload("res://assets/pieces/profiles/white_piece_palette.gdshader")
const MOVEMENT_GRANT_BADGES_SCRIPT := preload("res://scripts/view/movement_grant_badges.gd")
const STATUS_ICONS_SCRIPT := preload("res://scripts/view/piece_status_icons.gd")
const PIECE_ART_PROFILES := {
	&"pawn": preload("res://assets/pieces/profiles/pawn.tres"),
	&"bone_pawn": preload("res://assets/pieces/profiles/bone_pawn.tres"),
	&"rook": preload("res://assets/pieces/profiles/rook.tres"),
	&"knight": preload("res://assets/pieces/profiles/knight.tres"),
	&"bishop": preload("res://assets/pieces/profiles/bishop.tres"),
	&"queen": preload("res://assets/pieces/profiles/queen.tres"),
	&"king": preload("res://assets/pieces/profiles/king.tres"),
	&"arakne_king": preload("res://assets/pieces/profiles/arakne_king.tres"),
	&"minotaur_king": preload("res://assets/pieces/profiles/minotaur_king.tres"),
	&"necromancer_king": preload("res://assets/pieces/profiles/necromancer_king.tres"),
	&"wraith_king": preload("res://assets/pieces/profiles/wraith_king.tres"),
	&"rhetorician_king": preload("res://assets/pieces/profiles/rhetorician_king.tres"),
	&"cannon_king": preload("res://assets/pieces/profiles/cannon_king.tres"),
	&"quarterly_initiative_king": preload("res://assets/pieces/profiles/quarterly_initiative_king.tres"),
	&"archer_king": preload("res://assets/pieces/profiles/archer_king.tres"),
	&"leviathan_king": preload("res://assets/pieces/profiles/leviathan_king.tres"),
	&"slime_king": preload("res://assets/pieces/profiles/slime_king.tres"),
	&"slime_pawn": preload("res://assets/pieces/profiles/slime_pawn.tres"),
}
const CHUNKY_TEXTURES := {
	&"pawn": preload("res://assets/pieces/chunky/black_pawn.png"),
	&"rook": preload("res://assets/pieces/chunky/black_rook.png"),
	&"knight": preload("res://assets/pieces/chunky/black_knight.png"),
	&"bishop": preload("res://assets/pieces/chunky/black_bishop.png"),
	&"queen": preload("res://assets/pieces/chunky/black_queen.png"),
	&"king": preload("res://assets/pieces/chunky/black_king.png"),
}
const CHUNKY_WHITE_TEXTURES := {
	&"pawn": preload("res://assets/pieces/chunky/white_pawn.png"),
	&"rook": preload("res://assets/pieces/chunky/white_rook.png"),
	&"knight": preload("res://assets/pieces/chunky/white_knight.png"),
	&"bishop": preload("res://assets/pieces/chunky/white_bishop.png"),
	&"queen": preload("res://assets/pieces/chunky/white_queen.png"),
	&"king": preload("res://assets/pieces/chunky/white_king.png"),
}

enum StandardSkin { CLASSIC, CHUNKY }

static var standard_skin := StandardSkin.CLASSIC
static var standard_skin_scale := 1.0
static var standard_skin_base_offset := Vector2.ZERO

var coordinate: Vector2i
var model: ModelPiece
var art_profile: Resource
var show_grip_anchor_debug := false
var grip_anchor_debug_overlay: Node2D = null
var movement_grant_badges: Node2D = null
var status_icons: Node2D = null

var sprite: Sprite2D:
	get:
		return get_node("Sprite2D") as Sprite2D

func set_model(model_data: ModelPiece) -> void:
	if model != null and model.movement_type_granted.is_connected(_on_movement_type_granted):
		model.movement_type_granted.disconnect(_on_movement_type_granted)
	if model is CheckerPiece and model.crown_changed.is_connected(update_sprite):
		model.crown_changed.disconnect(update_sprite)
	model = model_data
	if model is CheckerPiece: model.crown_changed.connect(update_sprite)
	if model != null and not model.movement_type_granted.is_connected(_on_movement_type_granted):
		model.movement_type_granted.connect(_on_movement_type_granted)
	update_sprite()
	_sync_movement_grant_badges()
	refresh_status_icons()

func set_sprite(sprite_name: String) -> void: # "white_queen"
	var color := model.color if model != null else "white"
	var type := sprite_name
	if sprite_name.begins_with("white_"):
		color = "white"
		type = sprite_name.trim_prefix("white_")
	elif sprite_name.begins_with("black_"):
		color = "black"
		type = sprite_name.trim_prefix("black_")
	_apply_piece_art(color, type)

func update_sprite(profile_override: Resource = null) -> void:
	_apply_piece_art(model.color, model.type, profile_override)

func _apply_piece_art(color: String, requested_type: String, profile_override: Resource = null) -> void:
	if requested_type == "checker":
		art_profile = null
		sprite.material = null
		sprite.texture = CheckerDisc.texture(color, model is CheckerPiece and model.crowned)
		_update_effect_anchors()
		return
	var art_id := _get_art_id(requested_type)
	art_profile = profile_override if profile_override != null else PIECE_ART_PROFILES.get(art_id, PIECE_ART_PROFILES[&"pawn"])
	var selected_texture: Texture2D = art_profile.texture_for_color(color)
	var selected_scale: float = art_profile.texture_scale(selected_texture)
	if standard_skin == StandardSkin.CHUNKY and CHUNKY_TEXTURES.has(art_id):
		selected_texture = CHUNKY_WHITE_TEXTURES[art_id] if color == "white" else CHUNKY_TEXTURES[art_id]
		# The chunky set is authored at half the standard width. Preserve that
		# pixel scale so its tightly cropped, differently tall silhouettes retain
		# their intended relative sizes instead of all being normalized to 64 high.
		var reference_width := float(art_profile.reference_texture.get_width())
		selected_scale = art_profile.texture_scale(art_profile.reference_texture) * reference_width / float(selected_texture.get_width())
	if CHUNKY_TEXTURES.has(art_id):
		selected_scale *= standard_skin_scale
	sprite.texture = selected_texture
	sprite.scale = Vector2.ONE * selected_scale
	var authored_material: Material = art_profile.material_for_color(color)
	sprite.material = authored_material.duplicate() if authored_material != null else null
	if sprite.material == null and color == "white" and art_profile.white_texture == null and standard_skin != StandardSkin.CHUNKY:
		var white_material := ShaderMaterial.new()
		white_material.shader = WHITE_PALETTE_SHADER
		sprite.material = white_material
	align_sprite_to_ground()

func _get_art_id(requested_type: String) -> StringName:
	var definition := ChessPieceCatalog.get_definition(StringName(requested_type))
	if not definition.is_empty():
		return definition.get("art", &"pawn")
	push_warning("Unknown piece art type '%s'; using pawn art." % requested_type)
	return &"pawn"

func align_sprite_to_ground() -> void:
	if sprite == null or sprite.texture == null:
		return
	var displayed_height := float(sprite.texture.get_height()) * absf(sprite.scale.y)
	var base_offset := standard_skin_base_offset if CHUNKY_TEXTURES.has(_get_art_id(model.type)) else Vector2.ZERO
	sprite.position = Vector2(base_offset.x, -displayed_height * 0.5 + base_offset.y)
	_update_effect_anchors()

func _update_effect_anchors() -> void:
	get_ground_anchor().position = Vector2.ZERO
	get_body_anchor().position = sprite.position
	get_head_anchor().position = Vector2(0.0, get_sprite_top_local_y())
	get_grip_anchor().position = art_profile.grip_anchor if art_profile != null else get_head_anchor().position
	_sync_grip_anchor_debug_overlay()
	_position_movement_grant_badges()
	_position_status_icons()

func _sync_movement_grant_badges(animate := false) -> void:
	if movement_grant_badges == null:
		movement_grant_badges = MOVEMENT_GRANT_BADGES_SCRIPT.new()
		movement_grant_badges.name = "MovementGrantBadges"
		movement_grant_badges.z_index = 50
		add_child(movement_grant_badges)
	_position_movement_grant_badges()
	var grants: Array[StringName] = []
	if model != null:
		grants.assign(model.granted_movement_types)
	movement_grant_badges.set_movement_types(grants, animate)

func _position_movement_grant_badges() -> void:
	if movement_grant_badges == null:
		return
	movement_grant_badges.position = get_head_anchor().position + Vector2(12.0, 7.0)

func refresh_status_icons() -> void:
	if status_icons == null:
		status_icons = STATUS_ICONS_SCRIPT.new()
		status_icons.name = "StatusIcons"
		status_icons.z_index = 51
		add_child(status_icons)
	var values: Array[StringName] = []
	if model is ArcherKing:
		var archer := model as ArcherKing
		if archer.is_suppressed(): values.append(&"suppressed")
		if archer.is_drawing(): values.append(&"drawing")
	status_icons.set_statuses(values)
	_position_status_icons()

func _position_status_icons() -> void:
	if status_icons != null:
		status_icons.position = get_head_anchor().position + Vector2(-14.0, 7.0)

func _on_movement_type_granted(_movement_type: StringName) -> void:
	_sync_movement_grant_badges(true)

func get_ground_anchor() -> Marker2D:
	return get_node("GroundAnchor") as Marker2D

func get_body_anchor() -> Marker2D:
	return get_node("BodyAnchor") as Marker2D

func get_head_anchor() -> Marker2D:
	return get_node("HeadAnchor") as Marker2D

func get_grip_anchor() -> Marker2D:
	return get_node("GripAnchor") as Marker2D

func refresh_grip_anchor_from_profile() -> void:
	_update_effect_anchors()

func set_grip_anchor_debug_visible(enabled: bool) -> void:
	show_grip_anchor_debug = enabled
	_sync_grip_anchor_debug_overlay()

func _sync_grip_anchor_debug_overlay() -> void:
	if grip_anchor_debug_overlay == null:
		grip_anchor_debug_overlay = Node2D.new()
		grip_anchor_debug_overlay.name = "GripAnchorDebugOverlay"
		grip_anchor_debug_overlay.z_index = 1000
		for points in [PackedVector2Array([Vector2(-4, 0), Vector2(4, 0)]), PackedVector2Array([Vector2(0, -4), Vector2(0, 4)])]:
			var line := Line2D.new()
			line.points = points
			line.width = 1.0
			line.default_color = Color(1.0, 0.0, 0.8, 1.0)
			line.antialiased = true
			grip_anchor_debug_overlay.add_child(line)
		add_child(grip_anchor_debug_overlay)
	grip_anchor_debug_overlay.position = get_grip_anchor().position
	grip_anchor_debug_overlay.visible = show_grip_anchor_debug

func get_anchor_position_in(target_parent: Node2D, anchor: Node2D) -> Vector2:
	return target_parent.to_local(anchor.global_position)

func get_sprite_top_local_y() -> float:
	if sprite == null or sprite.texture == null:
		return 0.0
	var displayed_height := float(sprite.texture.get_height()) * absf(sprite.scale.y)
	return sprite.position.y - displayed_height * 0.5

func get_sprite_bottom_local_y() -> float:
	if sprite == null or sprite.texture == null:
		return 0.0
	var displayed_height := float(sprite.texture.get_height()) * absf(sprite.scale.y)
	return sprite.position.y + displayed_height * 0.5

func update_hp(new_hp: int) -> void:
	if has_node("HpBar"):
		$HpBar.set_hp(new_hp, model.max_hp)
