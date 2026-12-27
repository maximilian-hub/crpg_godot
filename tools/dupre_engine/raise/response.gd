extends RefCounted
## Raise Dead forecast for the eight-king experiment. A shield may
## interrupt a ray immediately, including while the pawn is stunned.
const Backend := preload("res://scripts/ai/dupre_classic_core_backend.gd")
const TYPES := [&"pawn",&"bone_pawn",&"slime_pawn",&"knight",&"bishop",&"rook",&"queen",
	&"classic_king",&"quarterly_initiative_king",&"cannon_king",&"necromancer_king",
	&"arakne_king",&"wraith_king",&"slime_king",&"minotaur_king"]
# At most one of 25/36/20 points per attacking or defended piece.
# 64 * 36 plus the placement terms cannot outweigh the safety priority.
const RESCUE := 409600


static func supported(s: ChessCoreState) -> bool:
	for p in s.pieces:
		if not p.type_id in TYPES: return false
	return true


static func _threat(p: ChessCorePiece, victim: ChessCorePiece, occupancy: Dictionary) -> bool:
	if p.color==victim.color: return false
	if victim.is_king() and p.attack_power < victim.current_hp: return false
	return ClassicChessCore.geometrically_attacks_in_occupancy(p,p.coordinate,victim.coordinate,occupancy)


static func survey(s: ChessCoreState, c: ChessCoreChoice) -> Dictionary:
	var king := s.piece_by_id(c.piece_id)
	var threatened := []
	for p in s.pieces:
		if p.color!=king.color or p.type_id not in [&"necromancer_king",&"rook",&"queen"]: continue
		for attacker in s.pieces:
			if _threat(attacker,p,s.occupancy):
				threatened.append(p)
				break
	var scores := []
	var best = null
	var high := -2147483648
	for target in c.options:
		var grade := Backend._assess_summon(s,king,target,Backend.SummonUse.RAISE_DEAD)
		var value := roundi(100.0 * float(grade.score))
		if value > -10000000 and not threatened.is_empty():
			var blocker := ChessCorePiece.new()
			blocker.color = king.color
			blocker.type_id = &"bone_pawn"
			blocker.coordinate = target
			blocker.stunned = true
			var occupancy := s.occupancy.duplicate()
			occupancy[target] = blocker
			for p in threatened:
				var rescued := true
				for attacker in s.pieces:
					if _threat(attacker,p,occupancy):
						rescued = false
						break
				if rescued:
					value += RESCUE if p.is_king() else (3600 if p.type_id==&"queen" else 2000)
		scores.append(value)
		if value>high:
			high = value
			best = target
	return {"scores":scores,"best":best}


static func forecast(s: ChessCoreState, c: ChessCoreChoice):
	if c.kind!=&"raise_dead" or not supported(s): return Backend.policy_option(s,c)
	return survey(s,c).best
