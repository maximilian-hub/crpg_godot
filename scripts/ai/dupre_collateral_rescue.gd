extends RefCounted
## Optional pure-core evidence for a different major left behind by a king hit.
## Never generates actions, resolves a move or supplies a minimax score.
var major := ""
var attacker := ""
var king := ""
var enemy_king := ""
var start_hp := 0
var enemy_hp := 0
var start_balance := 0
var balance: Callable
var minimum_loss: int
var friendly_majors: Array[String] = []
var rescue := false
var ready := false
var unsafe := false
var witness := {}

## Only after a full round and a demonstrated loss. Swap *slots*, not records:
## visit the matching rescue before the hit on later forcing rounds. A deadline
## between the two can no longer make it trail the hit by one solely by order.
## Neither gains extra replies; fallback still checks actual completed evidence.
static func next_round_order(records: Array[Dictionary]) -> Array[Dictionary]:
	for i in range(records.size()):
		var hit := records[i]
		if not hit.has("collateral") or hit.phase != &"screening" or hit.known_loss > 0.0: continue
		for loss in hit.collateral:
			if loss.rescue or loss.witness.is_empty(): continue
			for j in range(i + 1, records.size()):
				var alt := records[j]
				if (not alt.has("collateral") or alt.phase != &"screening" or alt.reply_scores.is_empty()
						or alt.known_loss > 0.0 or alt.fallback_risk != hit.fallback_risk
						or alt.forcing_replies_evaluated >= alt.forcing_replies_total): continue
				for save in alt.collateral:
					if save.rescue and save.ready and not save.unsafe and save.major == loss.major and save.attacker == loss.attacker:
						var order := records.duplicate()
						order[i] = alt
						order[j] = hit
						return order
	return records

static func arm(state: ChessCoreState, records: Array[Dictionary], own_king: ModelPiece, balance_of: Callable, threshold: int) -> void:
	if own_king == null: return
	var hits: Array[Dictionary] = []
	for r in records:
		if r.candidate_reason == &"king_attack" and r.action.kind == ChessPrimaryAction.Kind.MOVE:
			var target := state.occupant(r.action.target)
			if target != null and target.is_king() and target.color != own_king.color and target.current_hp >= 4:
				hits.append(r)
	if hits.is_empty(): return
	var majors: Array[String] = []
	for p in state.pieces:
		if p.color == own_king.color and p.type_id in [&"rook", &"queen"]: majors.append(p.piece_id)
	var initial: int = balance_of.call(state.pieces, own_king.color)
	for r in records:
		var a: ChessPrimaryAction = r.action
		if r.candidate_reason != &"material_obligation" or a.kind != ChessPrimaryAction.Kind.MOVE or a.piece.piece_id not in majors: continue
		var taker := state.occupant(a.target)
		if taker == null or taker.is_king() or taker.color == own_king.color: continue
		if not ClassicChessCore.directly_attacks_square(state, taker, a.piece.coordinate): continue
		for hit in hits:
			if hit.action.piece.piece_id == a.piece.piece_id: continue
			var enemy := state.occupant(hit.action.target)
			for root in [r, hit]:
				var watches: Array = root.get_or_add("collateral", [])
				if watches.any(func(e): return e.major == a.piece.piece_id and e.attacker == taker.piece_id): continue
				var e = new()
				e.major = a.piece.piece_id
				e.attacker = taker.piece_id
				e.king = own_king.piece_id
				e.start_hp = own_king.current_hp
				e.enemy_king = enemy.piece_id
				e.enemy_hp = enemy.current_hp
				e.start_balance = initial
				e.balance = balance_of
				e.minimum_loss = threshold
				e.friendly_majors = majors
				e.rescue = is_same(root, r)
				watches.append(e)

func prepare(state: ChessCoreState, replies: Array[Dictionary], target: Vector2i) -> void:
	var ours := state.piece_by_id(king)
	var enemy := state.piece_by_id(enemy_king)
	var saved := state.piece_by_id(major)
	if ours == null or ours.current_hp < start_hp or enemy == null or saved == null or state.current_turn != enemy.color: return
	if rescue:
		if saved.coordinate != target or saved.stunned or state.piece_by_id(attacker) != null: return
		# Positive evidence: the source of the witnessed capture is gone, and
		# not one legal ordinary reply targets the rescued major or our king.
		for reply in replies:
			if reply.kind != ChessCoreAction.Kind.MOVE: continue
			var victim := state.occupant(reply.target)
			if victim == ours or victim == saved: return
		for id in friendly_majors:
			if state.piece_by_id(id) == null: return
	else:
		if enemy.current_hp != enemy_hp - 1 or enemy.current_hp < 3: return
	ready = true

func watch_reply(state: ChessCoreState, reply: Dictionary) -> bool:
	if not ready or unsafe: return false
	if rescue: return true
	var saved := state.piece_by_id(major)
	return witness.is_empty() and saved != null and reply.kind == ChessCoreAction.Kind.MOVE and reply.piece_id == attacker and reply.target == saved.coordinate

func rescue_reply(state: ChessCoreState) -> void:
	var ours := state.piece_by_id(king)
	if state.battle_over or ours == null or ours.current_hp < start_hp:
		unsafe = true
		return
	for id in friendly_majors:
		if state.piece_by_id(id) == null:
			unsafe = true
			return

# Short-lived, attached only while evaluating the specific capturing reply.
# Observe the immediate result AND the tactical answers Dupre really resolves.
class ExchangeLine:
	var kingside: String
	var target_king: String
	var initial_balance: int
	var balance: Callable
	var minimum_loss: int
	var loss: int
	var compensated := false

	func observe(state: ChessCoreState) -> void:
		if compensated: return
		var enemy := state.piece_by_id(target_king)
		var remaining_loss := initial_balance - int(balance.call(state.pieces, kingside))
		if (remaining_loss < minimum_loss or enemy == null or enemy.current_hp <= 1
				or (state.battle_over and state.battle_result in [kingside,"draw"])):
			compensated = true

func exchange_line(state: ChessCoreState, reply: Dictionary) -> ExchangeLine:
	var taker := state.piece_by_id(attacker)
	var ours := state.piece_by_id(king)
	if state.battle_over or ours == null or state.current_turn != ours.color or state.piece_by_id(major) != null or taker == null or taker.coordinate != reply.target:
		return null
	var line := ExchangeLine.new()
	line.kingside = ours.color
	line.target_king = enemy_king
	line.initial_balance = start_balance
	line.balance = balance
	line.minimum_loss = minimum_loss
	line.loss = start_balance - int(balance.call(state.pieces, ours.color))
	var enemy := state.piece_by_id(enemy_king)
	line.compensated = line.loss < minimum_loss or enemy == null or enemy.current_hp <= 1
	return line
