extends KingPiece
class_name LeviathanKing


func _init(side: String, anchor: Vector2i):
	super._init(side, anchor)
	type = "leviathan_king"
	max_hp = 9
	current_hp = max_hp
	base_cooldown = LeviathanCoreRules.base_cooldown()
	active_ability_name = "Tidal Wave"
	active_ability_id = &"tidal_wave"
	passive_ability_name = "Ancient One"
	reset_cooldown()


func has_active_ability() -> bool:
	return true
