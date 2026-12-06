extends ModelPiece
class_name SlimePawn


func _init(p_color: String, p_coordinate: Vector2i):
	super._init(p_color, p_coordinate)
	type = "slime_pawn"
