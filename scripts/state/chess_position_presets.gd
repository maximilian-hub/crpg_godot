extends RefCounted
class_name ChessPositionPresets

static func empty() -> ChessPosition:
	return ChessPosition.new()

static func normal_start(white_king: StringName = &"arakne_king", black_king: StringName = &"necromancer_king") -> ChessPosition:
	var position := empty()
	var back := [&"rook", &"knight", &"bishop", &"queen", &"classic_king", &"bishop", &"knight", &"rook"]
	for side in ["black", "white"]:
		var king := white_king if side == "white" else black_king
		var row := 7 if side == "white" else 0
		var pawn_row := 6 if side == "white" else 1
		if king == ChessPieceCatalog.FOOL_ARMY:
			add_fool_army(position, side)
			continue
		for file in range(8):
			if king == &"leviathan_king" and file in [3, 4]:
				if file == 3:
					_add(position, king, side, Vector2i(mini(row, pawn_row), file))
				continue
			_add(position, king if file == 4 else back[file], side, Vector2i(row, file))
			_add(position, &"pawn", side, Vector2i(pawn_row, file))
	return position

static func checker_starting_squares(side: String) -> Array[Vector2i]:
	var squares: Array[Vector2i] = []
	for rank_index in range(3):
		var rank := 7 - rank_index if side == "white" else rank_index
		for file in range(8):
			if (rank + file) % 2 == 1:
				squares.append(Vector2i(rank, file))
	return squares

static func add_fool_army(position: ChessPosition, side: String) -> void:
	position.fool_captures[side] = 0
	for square in checker_starting_squares(side):
		_add(position, &"checker", side, square)

static func debug_layout() -> ChessPosition:
	var position := empty()
	for item in [
		[&"rook", "black", Vector2i(0, 0)], [&"knight", "black", Vector2i(0, 1)],
		[&"bishop", "black", Vector2i(0, 2)], [&"queen", "black", Vector2i(0, 3)],
		[&"bishop", "black", Vector2i(0, 5)], [&"knight", "black", Vector2i(0, 6)],
		[&"rook", "black", Vector2i(0, 7)], [&"bone_pawn", "black", Vector2i(1, 5)],
		[&"minotaur_king", "black", Vector2i(3, 3)], [&"pawn", "white", Vector2i(3, 4)],
		[&"bishop", "white", Vector2i(4, 4)], [&"bishop", "white", Vector2i(2, 2)],
		[&"rook", "white", Vector2i(7, 0)], [&"necromancer_king", "white", Vector2i(7, 4)],
		[&"rook", "white", Vector2i(7, 7)],
	]:
		_add(position, item[0], item[1], item[2])
	return position

static func _add(position: ChessPosition, type_id: StringName, color: String, coordinate: Vector2i) -> void:
	var piece := ChessPieceCatalog.create_piece(type_id, color, coordinate)
	position.pieces.append(piece.capture_piece_state())
	piece.free()
