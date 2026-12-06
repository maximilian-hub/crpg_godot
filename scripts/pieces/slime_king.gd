extends KingPiece
class_name SlimeKing

const ACTIVE_ABILITY_NAME := "Engulf"
const ACTIVE_ABILITY_ID: StringName = &"engulf"
const RELEASE_ABILITY_NAME := "Spit Out"
const RELEASE_ABILITY_ID: StringName = &"spit_out"
const PASSIVE_ABILITY_NAME := "Split"
const ACTIVE_ABILITY_COOLDOWN := 3

var engulfed_piece: Dictionary = {}
var engulf_turns_remaining := 0


func _init(color: String, coord: Vector2i):
	super._init(color, coord)
	type = "slime_king"
	max_hp = 7
	current_hp = max_hp
	base_cooldown = ACTIVE_ABILITY_COOLDOWN
	active_ability_name = ACTIVE_ABILITY_NAME
	active_ability_id = ACTIVE_ABILITY_ID
	passive_ability_name = PASSIVE_ABILITY_NAME
	reset_cooldown()


func has_active_ability() -> bool:
	return true


func get_active_ability_name() -> String:
	return RELEASE_ABILITY_NAME if not engulfed_piece.is_empty() else ACTIVE_ABILITY_NAME


func get_active_ability_id() -> StringName:
	return RELEASE_ABILITY_ID if not engulfed_piece.is_empty() else ACTIVE_ABILITY_ID


func capture_custom_state() -> Dictionary:
	return {
		"engulfed_piece": engulfed_piece.duplicate(true),
		"engulf_turns_remaining": engulf_turns_remaining,
	}


func restore_custom_state(state: Dictionary) -> void:
	var stored = state.get("engulfed_piece", {})
	engulfed_piece = stored.duplicate(true) if stored is Dictionary else {}
	engulf_turns_remaining = clampi(int(state.get("engulf_turns_remaining", 0)), 0, 2)
