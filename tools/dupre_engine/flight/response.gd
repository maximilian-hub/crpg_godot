extends RefCounted
## Experimental Split policy. Run the usual full pair comparison first.
## Only change a losing placement when a direct escape is available.
const Backend := preload("res://scripts/ai/dupre_classic_core_backend.gd")
const Split := preload("res://scripts/ai/slime_split_policy.gd")
const Supported := preload("res://tools/dupre_engine/raise/response.gd")


static func eligible(s: ChessCoreState, king: ChessCorePiece) -> bool:
	if king==null or king.type_id!=&"slime_king" or king.stunned or king.current_hp!=1: return false
	if not s.autonomous_entities.is_empty() or not s.reaction_queue.is_empty(): return false
	if not Supported.supported(s) or not Split._has_next_move(s,king): return false
	for p in s.pieces:
		if p.type_id==&"slime_king" and SlimeCoreRules.is_engulfing(p): return false
	return true


static func exits(s: ChessCoreState, king: ChessCorePiece, original: Dictionary, a: Dictionary, b: Dictionary) -> Array:
	var occupancy := original.duplicate()
	occupancy.erase(king.coordinate)
	occupancy[a.square] = a.pawn
	if not b.is_empty(): occupancy[b.square] = b.pawn
	var result := []
	for dy in range(-1,2):
		for dx in range(-1,2):
			var to := king.coordinate + Vector2i(dy,dx)
			if to==king.coordinate or to.x<0 or to.y<0 or to.x>=8 or to.y>=8 or occupancy.has(to): continue
			var safe := true
			for enemy in s.pieces:
				if enemy.color==king.color: continue
				if ClassicChessCore.directly_attacks_in_occupancy(enemy,enemy.coordinate,to,occupancy):
					safe = false
					break
			if safe: result.append(to)
	return result


static func survey(s: ChessCoreState, c: ChessCoreChoice) -> Dictionary:
	var normal = Backend.policy_option(s,c)
	var result := {"best":normal,"ordinary":normal,"pairs":[]}
	if c.kind!=&"split" or c.options.size()<2: return result
	var king := s.piece_by_id(c.piece_id)
	if not eligible(s,king): return result
	var view := s.occupancy.duplicate()
	var first := s.occupant(c.previous_split_square)
	var fixed := {}
	if first!=null and first.type_id==&"slime_pawn" and first.color==king.color:
		view.erase(first.coordinate)
		fixed = Split._option(s,king.color,first.coordinate)
	var threats: Array[ChessCorePiece] = []
	for p in s.pieces:
		if p.color!=king.color and ClassicChessCore.directly_attacks_in_occupancy(p,p.coordinate,king.coordinate,view):
			threats.append(p)
	if threats.is_empty(): return result
	var options := []
	for at in c.options:
		if s.occupant(at)!=null or at.x==Split._last_rank(king.color): continue
		options.append(Split._option(s,king.color,at))
	if options.size()<2: return result
	var pair := c.remaining_selections>1
	var highest := -INF
	var escape := -INF
	var pick = null
	var winning := false
	for i in range(options.size()):
		var a: Dictionary = options[i]
		for j in range(i+1,options.size() if pair else i+2):
			var b: Dictionary = options[j] if pair else fixed
			for p in [a,b]:
				for at in p.get("targets",[]):
					var victim: ChessCorePiece = view[at]
					if victim.is_king() and victim.current_hp<=1: winning = true
			var value := Split._score(king,threats,view,a,b,true)
			var available := exits(s,king,view,a,b)
			result.pairs.append({"at":a.square,"other":b.get("square"),"exits":available,"score":value})
			highest = maxf(highest,value)
			if not available.is_empty() and value>escape:
				pick = a.square
				escape = value
	# A remaining lethal attack costs 100. The largest nonwinning
	# tactical credit is 12. Quiet terms cannot cross the gap.
	if not winning and highest < -50.0 and pick!=null: result.best = pick
	return result


static func forecast(s: ChessCoreState, c: ChessCoreChoice):
	if c.kind!=&"split": return Backend.policy_option(s,c)
	return survey(s,c).best
