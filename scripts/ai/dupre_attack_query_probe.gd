extends RefCounted
## Compact direct-attacker queries, owned by one brain. No board index crosses an evaluation.
enum Mode { SCAN, FLAT, MASK }
enum Shape { WP, BP, KNIGHT, DIAGONAL, ORTHOGONAL, KING, SPECIAL }
var mode := Mode.SCAN
var measure := false
var build_usec := 0
var query_usec := 0
var batches := 0
var queries := 0
var distinct_targets := 0
var state_targets := {}
var target_masks: Array[PackedInt64Array] = []
var flat_sources: Array[PackedInt32Array] = []

func _init(selected: Mode, timed := false) -> void:
	mode = selected
	measure = timed

func snapshot() -> Dictionary:
	return {"batches":batches, "positions":state_targets.size(), "queries":queries,
		"distinct_position_targets":distinct_targets,"build_usec":build_usec,"query_usec":query_usec}

## Both tables are conservative reverse geometry on an empty 8x8 board.
## Blockers, statuses, granted moves, abilities and damage are NOT decided here.
func _tables() -> void:
	if not target_masks.is_empty(): return
	for target in range(64):
		var masks := PackedInt64Array()
		if mode == Mode.MASK: masks.resize(Shape.SPECIAL)
		var sources := PackedInt32Array()
		for origin in range(64):
			var dx := (target >> 3) - (origin >> 3)
			var dy := absi((target & 7) - (origin & 7))
			if dx == 0 and dy == 0: continue
			var flags := 0
			if dx == -1 and dy == 1: flags |= 1 << Shape.WP
			if dx == 1 and dy == 1: flags |= 1 << Shape.BP
			if absi(dx) * dy == 2: flags |= 1 << Shape.KNIGHT
			if absi(dx) == dy: flags |= 1 << Shape.DIAGONAL
			if dx == 0 or dy == 0: flags |= 1 << Shape.ORTHOGONAL
			if maxi(absi(dx),dy) == 1: flags |= 1 << Shape.KING
			if not flags: continue
			if mode == Mode.FLAT: sources.append((origin << 8) | flags)
			else:
				for shape in range(Shape.SPECIAL):
					if flags & (1 << shape): masks[shape] |= 1 << origin
		target_masks.append(masks)
		flat_sources.append(sources)

func begin(state: ChessCoreState) -> Batch:
	var start := Time.get_ticks_usec() if measure else 0
	var view := Batch.new()
	view.owner_probe = self
	view.state = state
	if mode != Mode.SCAN:
		_tables()
		view.build()
	if measure:
		batches += 1
		build_usec += Time.get_ticks_usec() - start
	return view

static func _shape_flags(piece: ChessCorePiece) -> int:
	if not piece.granted_movement_types.is_empty(): return 0
	match piece.type_id:
		&"pawn": return 1 << (Shape.WP if piece.color == "white" else Shape.BP)
		&"knight": return 1 << Shape.KNIGHT
		&"bishop": return 1 << Shape.DIAGONAL
		&"rook": return 1 << Shape.ORTHOGONAL
		&"queen": return (1 << Shape.DIAGONAL) | (1 << Shape.ORTHOGONAL)
		&"classic_king": return 1 << Shape.KING
	# New/special types need no entry here; always ask the authoritative predicate.
	return 0

class Batch:
	var owner_probe
	var state: ChessCoreState
	var cells := PackedByteArray()
	var masks := PackedInt64Array()
	var origin_bits := PackedInt64Array()
	var special := 0

	func build() -> void:
		if owner_probe.mode == Mode.FLAT: cells.resize(64)
		else: masks.resize(Shape.SPECIAL)
		for piece in state.pieces:
			var i := (piece.coordinate.x << 3) + piece.coordinate.y
			var bit := 1 << i
			var flags: int = owner_probe._shape_flags(piece)
			origin_bits.append(bit)
			if not flags: special |= bit
			elif owner_probe.mode == Mode.FLAT: cells[i] = flags
			else:
				for k in range(Shape.SPECIAL):
					if flags & (1 << k): masks[k] |= bit

	func find(target: Vector2i, color: String) -> Array[ChessCorePiece]:
		var started := Time.get_ticks_usec() if owner_probe.measure else 0
		var sq := (target.x << 3) + target.y
		var found: Array[ChessCorePiece] = []
		if owner_probe.mode == Mode.SCAN:
			found = ClassicChessCore.attackers(state, target, color)
		else:
			var possible := special
			if owner_probe.mode == Mode.FLAT:
				var sources: PackedInt32Array = owner_probe.flat_sources[sq]
				for entry in sources:
					if cells[entry >> 8] & (entry & 255): possible |= 1 << (entry >> 8)
			else:
				var shapes: PackedInt64Array = owner_probe.target_masks[sq]
				for k in range(Shape.SPECIAL): possible |= masks[k] & shapes[k]
			# Emit in original piece order, including origin bit 63 (signed).
			for i in range(origin_bits.size()):
				if not (possible & origin_bits[i]): continue
				var piece := state.pieces[i]
				if (color.is_empty() or piece.color == color) and ClassicChessCore.directly_attacks_square(state,piece,target):
					found.append(piece)
		if owner_probe.measure:
			owner_probe.query_usec += Time.get_ticks_usec() - started
			owner_probe.queries += 1
			var id := state.get_instance_id()
			var seen := int(owner_probe.state_targets.get(id,0))
			if not (seen & (1 << sq)): owner_probe.distinct_targets += 1
			owner_probe.state_targets[id] = seen | (1 << sq)
		return found
