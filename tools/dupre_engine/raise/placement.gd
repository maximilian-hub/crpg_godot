extends RefCounted
## Evaluate the same destinations while accounting for an occupied ray.
## The raise is a barrier immediately, even when the pawn is stunned.
const Policy := preload("res://scripts/ai/dupre_classic_core_backend.gd")


static func threats(s: ChessCoreState, color: String, occupancy: Dictionary) -> Dictionary:
	var result := {}
	for piece in s.pieces:
		if piece.color!=color or piece.type_id not in [&"rook",&"queen"]: continue
		var count := 0
		for rival in s.pieces:
			if rival.color!=color and ClassicChessCore.geometrically_attacks_in_occupancy(
					rival,rival.coordinate,piece.coordinate,occupancy):
				count += 1
		result[piece.piece_id] = count
	return result


static func choices(s: ChessCoreState, c: ChessCoreChoice) -> Dictionary:
	var caller := s.piece_by_id(c.piece_id)
	var before := threats(s,caller.color,s.occupancy)
	var scores := []
	var saved := []
	var reference := []
	var best = null
	var high := -INF
	for target in c.options:
		var base := float(Policy._assess_summon(s,caller,target,Policy.SummonUse.RAISE_DEAD).score)
		reference.append(roundi(base*100.0))
		var value := base
		var rescuing := []
		if base > -100000:
			var pawn := ChessCorePiece.new()
			pawn.piece_id = "projected"
			pawn.color = caller.color
			pawn.type_id = &"bone_pawn"
			pawn.coordinate = target
			var occupancy := s.occupancy.duplicate()
			occupancy[target] = pawn
			var after := threats(s,caller.color,occupancy)
			for id in before:
				if before[id]>0 and after[id]==0:
					rescuing.append(id)
					value += 36.0 if s.piece_by_id(id).type_id==&"queen" else 20.0
		scores.append(roundi(value*100.0))
		saved.append(rescuing)
		if value>high:
			best = target
			high = value
	return {"base":reference,"scores":scores,"saved":saved,"best":best,"threats":before}
