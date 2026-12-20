extends ModelPiece
class_name CheckerPiece

signal crown_changed
var crowned := false

func _init(side: String, square: Vector2i):
	super._init(side, square)
	type = "checker"

func capture_custom_state() -> Dictionary:
	return {"crowned": true} if crowned else {}

func restore_custom_state(data: Dictionary) -> void:
	var next := bool(data.get("crowned", false))
	if next != crowned:
		crowned = next
		crown_changed.emit()
