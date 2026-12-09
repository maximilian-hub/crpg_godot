extends Resource
class_name PieceArtProfile

## Visual metadata shared by every color that uses the same piece silhouette.

@export var reference_texture: Texture2D
## Optional finished White-army artwork. When absent, PieceView renders the
## reference texture through the standard White palette shader.
@export var white_texture: Texture2D
## Optional authored palette materials. These take precedence over the shared
## White palette fallback and are duplicated per PieceView.
@export var black_material: Material
@export var white_material: Material
## Intended physical height in PieceView-local board units. Source textures are
## scaled uniformly to this height, so art resolution does not change footprint.
@export_range(1.0, 256.0, 1.0) var display_height := 64.0
## Displacement from the projected footprint anchor, in local board units.
## Positive X is screen-right and positive Y is toward the viewer.
@export var board_offset := Vector2.ZERO
## Position at which a hand should hold the piece, relative to its ground origin.
@export var grip_anchor := Vector2.ZERO
## Optional screen-space adjustments from the shared body anchor for unusual silhouettes.
@export var cooldown_anchor_offset := Vector2.ZERO
@export var selection_orb_offset := Vector2.ZERO
## Local adjustment for the legacy Charge aura, whose animation canvas is not
## centered around its bright ground ring.
@export var charge_aura_offset := Vector2.ZERO


func texture_for_color(color: String) -> Texture2D:
	if color == "white" and white_texture != null:
		return white_texture
	return reference_texture


func material_for_color(color: String) -> Material:
	return white_material if color == "white" else black_material


func texture_scale(texture: Texture2D = null) -> float:
	var selected_texture := texture if texture != null else reference_texture
	if selected_texture == null or selected_texture.get_height() <= 0:
		return 1.0
	return display_height / float(selected_texture.get_height())
