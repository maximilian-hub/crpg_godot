extends "res://tools/dupre_native/depth/proof.gd"
## Small material only. Godot owns legal moves, damage, turn order and wins.
## No pawn, castle, stun, ability or effect can make history relevant here.
var memo := {}
var hits := 0


func proves(s: ChessCoreState, left: int) -> bool:
	if s==null or s.battle_over or left==0: return super.proves(s,left)
	if not _require(s.pending_choice==null,"unexpected choice"): return false
	var key := str(left,s.current_turn)
	for p in s.pieces: key += str("/",p.piece_id,"@",p.coordinate,"#",p.current_hp)
	if memo.has(key):
		hits += 1
		return memo[key]
	var defending := s.current_turn==own
	var actions := Audit.threats_first(s)
	if not _require(not actions.is_empty(),"unsettled actor"): return false
	var result := not defending
	for a in actions:
		# In this restricted ruleset the only way to win in one is to
		# strike the king. Resolve every such hit, including nonlethal hits.
		if left==1 and not defending:
			var target := s.occupant(a.target)
			if target==null or not target.is_king(): continue
		if proves(transition(s,a),left-1)==defending:
			result = defending
			break
	memo[key] = result
	return result


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if not _require(not item.win and s.autonomous_entities.is_empty() and s.tile_effects.is_empty(),
			"unexpected proof mode or hazard"): return {}
	for p in s.pieces:
		if not _require(p.type_id in [&"classic_king",&"rook",&"bishop",&"knight",&"queen"] and
				p.has_moved and not p.stunned and p.granted_movement_types.is_empty(),"outside sparse rules"): return {}
	memo.clear()
	hits = 0
	var row := super._grade(item)
	row["states"] = memo.size()
	row["hits"] = hits
	return row
