extends "res://tools/dupre_king_net_probe.gd"
## Offline priority experiment. The selector receives no recording or choices.
## Reply descriptors and their forcing flags are never rewritten.
const SIMPLE := [&"pawn", &"bone_pawn", &"slime_pawn", &"knight", &"bishop", &"rook", &"queen"]
var order_on := true
var selective_check := false
var nominations: Array[Dictionary] = []
var first_seen := 0
var scan_usec := 0
var visits := {"forcing":0,"quiet":0,"nominated":0}
# Reserve arm only: finish the ordinary forcing screen, then allow at most
# one optional proof on a crowded one-HP king, charged to the normal clock.
var reserve := false
const DECISION_PROOF_CAP := 160
var reserve_clock_end := -1
var reserve_started := false
var reserve_token := false
var reserve_forcing_visits := -1
var reserve_screen_complete := false
var requested := {} # Optional counterfactual root, never a hint about opponent replies.
var admitted := false

func _select_candidates(ranked: Array[Dictionary], policy) -> Array[Dictionary]:
	var ordinary := await super._select_candidates(ranked, policy)
	if not requested.is_empty():
		admitted = preload("res://tools/dupre_admission_probe.gd").append_for_study(ordinary, ranked, requested)
	return ordinary

static func king(s: ChessCoreState, side: String) -> ChessCorePiece:
	for p in s.pieces:
		if p.color == side and p.is_king(): return p
	return null

## Limit to a new attack by an ordinary mover. In particular an empty
## en passant or promotion destination isn't a simple relocation.
static func priority(s: ChessCoreState, k: ChessCorePiece, reply: Dictionary) -> int:
	if reply.forcing or reply.kind != ChessCoreAction.Kind.MOVE or reply.path.size() != 1 or s.occupant(reply.target) != null:
		return -1
	var p := s.piece_by_id(reply.piece_id)
	if p == null or p.type_id not in SIMPLE or p.attack_power < k.current_hp: return -1
	if p.type_id in [&"pawn", &"bone_pawn", &"slime_pawn"] and (reply.target.x in [0,7] or reply.from.y != reply.target.y):
		return -1
	var squares := ChessPieceCatalog.footprint(k.type_id, k.coordinate)
	for sq in squares:
		if ClassicChessCore.directly_attacks_square(s, p, sq): return -1
	var occ := s.occupancy.duplicate()
	occ.erase(reply.from)
	occ[reply.target] = p
	var directly := false
	var touches := false
	for sq in squares:
		if ClassicChessCore.directly_attacks_in_occupancy(p, reply.target, sq, occ):
			directly = true
			touches = touches or (reply.target as Vector2i).distance_squared_to(sq) <= 2
	if not directly: return -1
	# Among checks, prefer those that leave fewer ordinary answers. Count a
	# plausible recapture of the checker and geometrically safe king steps.
	# Not a legality or mate test: abilities, interpositions and RPG effects
	# are intentionally left to authoritative verification.
	var recapture := false
	for q in s.pieces:
		if q != k and q.color == k.color and q.attack_power >= p.current_hp and ClassicChessCore.directly_attacks_in_occupancy(q, q.coordinate, reply.target, occ):
			recapture = true
			break
	var exits := 0
	if squares.size() == 1:
		occ.erase(k.coordinate)
		for dx in range(-1,2):
			for dy in range(-1,2):
				var dst := k.coordinate + Vector2i(dx,dy)
				if dst == k.coordinate or not Rect2i(Vector2i.ZERO, s.board_size).has_point(dst): continue
				var target: ChessCorePiece = occ.get(dst)
				if target != null and (target.color == k.color or target.is_king() or target.max_hp != 1): continue
				var attacked := false
				for q in s.pieces:
					if q.color != p.color or q == target: continue
					var origin: Vector2i = reply.target if q == p else q.coordinate
					if ClassicChessCore.directly_attacks_in_occupancy(q, origin, dst, occ):
						attacked = true
						break
				if not attacked: exits += 1
		occ[k.coordinate] = k
	var level := 50 - 10 * int(recapture) - 4 * exits
	if not touches: return level + 1
	for ally in s.pieces:
		if ally != p and ally.color == p.color and ClassicChessCore.directly_attacks_in_occupancy(ally, ally.coordinate, reply.target, occ):
			return level + 2
	return level

func _prepare_core_candidate(record: Dictionary) -> void:
	await super._prepare_core_candidate(record)
	if not order_on or record.screen_status != ScreenStatus.READY: return
	var state: ChessCoreState = record.child_state
	var k := king(state, player.controlled_color)
	if k == null or k.current_hp != 1 or state.current_turn == k.color: return
	# Never displace immediate king hits. Promote at most one quiet reply.
	if record.replies.is_empty() or record.replies[0].reply_class >= 3: return
	var best := -1
	var level := -1
	var count := 0
	var options := []
	var started := Time.get_ticks_usec()
	for i in record.replies.size():
		if i > 0 and i % 8 == 0:
			scan_usec += Time.get_ticks_usec() - started
			await _cooperate()
			if _budget_exhausted() or not _search_is_current(): return
			started = Time.get_ticks_usec()
		var value := priority(state, k, record.replies[i])
		if value < 0: continue
		count += 1
		options.append({"action":_wire_reply(record.replies[i]),"rank":i+1,"score":value})
		if value > level:
			level = value
			best = i
	scan_usec += Time.get_ticks_usec() - started
	if best == -1: return
	var r: Dictionary = record.replies[best]
	if reserve:
		# >=50 means no geometric king exit or friendly recapture. The exit
		# estimator does not implement multi-square king moves; abstain there.
		if level >= 50 and k.type_id != &"leviathan_king":
			record["reserve_offer"] = {"slot":best,"level":level,"options":options}
		return
	record["quiet_nomination"] = r
	record.replies.push_front(record.replies.pop_at(best))
	nominations.append({"root":ActionCodec.describe(record.action),"setup":_wire_reply(r),
		"options":count,"old_rank":best+1,"level":level,"contenders":options})

func _finalize_forcing_coverage(records: Array[Dictionary]) -> void:
	super._finalize_forcing_coverage(records)
	if not reserve or _budget_exhausted(): return
	var best: Dictionary = {}
	for r in records:
		if r.screen_status != ScreenStatus.READY: continue
		if r.forcing_replies_evaluated != r.forcing_replies_total: return
		if not r.has("reserve_offer"): continue
		var i := int(r.reserve_offer.slot)
		if i < r.completion_cursor or r.reply_scores.has(i) or r.reply_lower_bounds.has(i): continue
		if best.is_empty() or r.reserve_offer.level > best.reserve_offer.level or (
				r.reserve_offer.level == best.reserve_offer.level and r.policy > best.policy):
			best = r
	reserve_screen_complete = true
	if best.is_empty(): return
	var chosen := int(best.reserve_offer.slot)
	var reply: Dictionary = best.replies[chosen]
	# Slot indices are cache keys. Swap ONLY two unvisited, quiet slots;
	# never shift any covered forcing/quiet replies or their cached bounds.
	for first in range(int(best.completion_cursor), chosen + 1):
		if best.replies[first].forcing or best.reply_scores.has(first) or best.reply_lower_bounds.has(first): continue
		var displaced: Dictionary = best.replies[first]
		best.replies[first] = reply
		best.replies[chosen] = displaced
		best["quiet_nomination"] = reply
		reserve_token = true
		nominations.append({"root":ActionCodec.describe(best.action),"setup":_wire_reply(reply),
			"old_rank":chosen+1,"level":best.reserve_offer.level,"options":best.reserve_offer.options.size(),
			"contenders":best.reserve_offer.options})
		break

func _advance_candidate_reply(record: Dictionary, forcing_only: bool, alpha: float) -> bool:
	if not reserve and forcing_only and record.screen_status == ScreenStatus.READY and record.has("quiet_nomination") and record.forcing_cursor == 0 and record.completion_cursor == 0:
		first_seen += 1
		return await super._advance_candidate_reply(record, false, -INF)
	return await super._advance_candidate_reply(record, forcing_only, alpha)

func _evaluate_core_record_reply(record: Dictionary, reply: Dictionary) -> Dictionary:
	var nominated := record.has("quiet_nomination") and is_same(record.quiet_nomination, reply)
	enabled = selective_check and nominated and (not reserve or reserve_token)
	if reserve and enabled:
		reserve_token = false
		reserve_started = true
		reserve_forcing_visits = visits.forcing
		if think_budget_msec >= 0:
			reserve_clock_end = Time.get_ticks_usec() + think_budget_msec * 150 # 15% of turn, microseconds
	visits["forcing" if reply.forcing else "quiet"] += 1
	if nominated: visits.nominated += 1
	return await super._evaluate_core_record_reply(record, reply)

func _stopped() -> bool:
	return (reserve and (steps >= DECISION_PROOF_CAP or (
		reserve_clock_end >= 0 and Time.get_ticks_usec() >= reserve_clock_end))) or super._stopped()

func report() -> Dictionary:
	var r := super.report()
	r["enabled"] = selective_check
	r.merge({"order":order_on,"selective_check":selective_check,"nominations":nominations,
		"early_slots":first_seen,"visits":visits,"scan_usec":scan_usec,
		"reserve":reserve,"decision_proof_cap":DECISION_PROOF_CAP,"reserve_started":reserve_started,
		"forcing_before_proof":reserve_forcing_visits,"forcing_screen_complete":reserve_screen_complete})
	return r
