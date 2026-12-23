extends DupreAiBrain
## Diagnostic-only subclass; never installed in live brains or timed trials.
var ranks := []
var shortlist := []
var examined := []
var isolated_choice := {} # Counterfactual only, matched back to an authoritative ranked action.

func _rank_actions(actions: Array[ChessPrimaryAction], policy) -> Array[Dictionary]:
	var ranked := await super._rank_actions(actions, policy)
	for entry in ranked:
		ranks.append({"action": ActionCodec.describe(entry.action), "policy": entry.policy})
	return ranked

func _select_candidates(ranked: Array[Dictionary], policy) -> Array[Dictionary]:
	var chosen := await super._select_candidates(ranked, policy)
	for entry in chosen:
		shortlist.append(ActionCodec.describe(entry.action))
	if not isolated_choice.is_empty():
		for entry in ranked:
			if same_descriptor(ActionCodec.describe(entry.action), isolated_choice):
				return [entry]
		return []
	return chosen

func _evaluate_record_reply(record: Dictionary, reply: Dictionary) -> Dictionary:
	var result := await super._evaluate_record_reply(record, reply)
	examined.append({"root": ActionCodec.describe(record.action), "reply": _describe_reply(reply),
		"complete": result.get("complete", false), "valid": result.valid, "score": result.get("score")})
	if result.has("lower_bound"):
		examined.back().merge({"lower_bound": result.lower_bound, "omitted_extensions": result.omitted_extensions})
	return result

func _describe_reply(reply: Dictionary) -> Dictionary:
	var path := []
	for square: Vector2i in reply.path:
		path.append([square.x, square.y])
	var origin: Vector2i = reply.from
	var target: Vector2i = reply.target
	return {"piece_id":reply.piece_id,"kind":reply.kind,"from":[origin.x,origin.y],
		"target":[target.x,target.y],"path":path,"forcing":reply.forcing}


## Independent of search order and policy rank. Enumerate a full immediate
## reply set, with the same secondary-choice policy and captured RNG as Dupre.
## Measures concrete losses, not a claim that the best material line is best.
func audit(position: ChessPosition, choices: Array = [], quality_witnesses := false, reply_facts := false) -> Array:
	var state: ChessCoreState = ClassicChessCore.import_position(position).state
	var side := state.current_turn
	var enemy := "black" if side == "white" else "white"
	var rows := []
	for root in ClassicChessCore.legal_actions(state, side):
		# Optional explanation pass over selected actions only. Use the entire
		# path; different Skitters can share an origin and a destination.
		var path := []
		for sq in root.path: path.append([sq.x,sq.y])
		if not choices.is_empty() and not choices.any(func(a): return _matches_choice(root,a)):
			continue
		var after := ClassicCoreBackend.resolve(state, ClassicCoreBackend.describe(root))
		if after.status != ChessCoreStepResult.Status.COMPLETED:
			rows.append({"id":root.piece_id,"unsettled":true})
			continue
		var row := {"piece_id":root.piece_id,"kind":root.kind,"from":[root.from.x,root.from.y],
			"target":[root.target.x,root.target.y],"path":path,"win":after.state.battle_result==side,
			"loss":after.state.battle_over and after.state.battle_result not in [side,"draw"],
			"terminal":after.state.battle_over,"unsettled":0,"reply_count":0,"after":_facts(after.state,side)}
		# Turn entry can consume the other side's turn. A retained continuation
		# belongs to the original player, even when a shot or pass intervened.
		row.next_actor = "" if row.terminal else after.state.current_turn
		var enemy_wins := 0
		# These minima describe all continuations, including optional bad moves.
		var worst: Array = row.after.duplicate()
		var material_reply_state: ChessCoreState
		if reply_facts:
			row.before = _facts(state, side)
			row.enemy_hp_before = _king_hp(state, enemy)
			row.reply_facts = []
		if quality_witnesses:
			row.floor_witnesses = [{}, {}, {}, {}]
			row.losing_reply = {}
		if not choices.is_empty():
			row.enemy_hp_after = _king_hp(after.state, enemy)
			row.enemy_hp_ceiling = row.enemy_hp_after
			row.material_reply = {} # No worse reply than the root, unless witnessed below.
		for reply in ClassicChessCore.legal_actions(after.state,after.state.current_turn):
			var outcome := ClassicCoreBackend.resolve(after.state,ClassicCoreBackend.describe(reply))
			if outcome.status != ChessCoreStepResult.Status.COMPLETED:
				row.unsettled += 1
				continue
			row.reply_count += 1
			if outcome.state.battle_over and outcome.state.battle_result == enemy:
				enemy_wins += 1
			var facts := _facts(outcome.state,side)
			if quality_witnesses:
				var witness := {"piece_id":reply.piece_id,"kind":reply.kind,"from":[reply.from.x,reply.from.y],
					"target":[reply.target.x,reply.target.y],"path":reply.path.map(func(sq): return [sq.x,sq.y])}
				if reply_facts:
					row.reply_facts.append({"reply":witness,"facts":facts,"enemy_hp":_king_hp(outcome.state,enemy),
						"winner":outcome.state.battle_result if outcome.state.battle_over else ""})
				if outcome.state.battle_over and outcome.state.battle_result == enemy and row.losing_reply.is_empty():
					row.losing_reply = witness
				for j in range(facts.size()):
					if facts[j] < worst[j]: row.floor_witnesses[j] = witness
			if not choices.is_empty():
				row.enemy_hp_ceiling = maxi(row.enemy_hp_ceiling, _king_hp(outcome.state, enemy))
				if facts[2] < worst[2]:
					if quality_witnesses: material_reply_state = outcome.state
					var reply_path := []
					for sq in reply.path: reply_path.append([sq.x,sq.y])
					row.material_reply = {"piece_id":reply.piece_id,"kind":reply.kind,
						"from":[reply.from.x,reply.from.y], "target":[reply.target.x,reply.target.y], "path":reply_path}
			for j in range(facts.size()): worst[j] = mini(worst[j], facts[j])
		if row.next_actor == enemy:
			row.loss = enemy_wins > 0
		elif row.next_actor == side:
			# A loss is forced here only if every option settled and lost.
			row.loss = row.unsettled == 0 and row.reply_count > 0 and enemy_wins == row.reply_count
			if quality_witnesses and not row.loss:
				row.losing_reply = {}
		row["floor"] = worst
		# One concrete exchange line, NOT another search ply for the player:
		# a one-reply floor can count a rook that can immediately be recaptured.
		if material_reply_state != null and not material_reply_state.battle_over and material_reply_state.current_turn == side:
			var best_balance := -999999
			if reply_facts:
				row.answer_unsettled = 0
				row.answer_wins = false
			for answer in ClassicChessCore.legal_actions(material_reply_state, side):
				var settled := ClassicCoreBackend.resolve(material_reply_state, ClassicCoreBackend.describe(answer))
				if settled.status != ChessCoreStepResult.Status.COMPLETED:
					if reply_facts: row.answer_unsettled += 1
					continue
				if reply_facts and settled.state.battle_over and settled.state.battle_result == side:
					row.answer_wins = true
				var balance := int(_facts(settled.state, side)[2])
				if balance <= best_balance: continue
				best_balance = balance
				row.material_answer = {"balance":balance,"piece_id":answer.piece_id,"kind":answer.kind,
					"from":[answer.from.x,answer.from.y],"target":[answer.target.x,answer.target.y],
					"path":answer.path.map(func(sq): return [sq.x,sq.y])}
		rows.append(row)
	return rows


func same_descriptor(a: Dictionary, b: Dictionary) -> bool:
	if int(a.kind) != int(b.kind) or a.path.size() != b.path.size(): return false
	for field in ["from", "target"]:
		if Vector2i(int(a[field][0]), int(a[field][1])) != Vector2i(int(b[field][0]), int(b[field][1])): return false
	for i in range(a.path.size()):
		if Vector2i(int(a.path[i][0]), int(a.path[i][1])) != Vector2i(int(b.path[i][0]), int(b.path[i][1])): return false
	return true


func _matches_choice(action: ChessCoreAction, choice: Dictionary) -> bool:
	# JSON numbers are floats in Godot. Nested Array equality can reject an
	# otherwise identical integer path; normalize each square, in order.
	if int(choice.kind) != action.kind or choice.path.size() != action.path.size(): return false
	if Vector2i(int(choice.from[0]),int(choice.from[1])) != action.from: return false
	if Vector2i(int(choice.target[0]),int(choice.target[1])) != action.target: return false
	for i in range(action.path.size()):
		var sq: Array = choice.path[i]
		if Vector2i(int(sq[0]),int(sq[1])) != action.path[i]: return false
	return true


func _king_hp(state: ChessCoreState, color: String) -> int:
	for p in state.pieces:
		if p.color == color and p.is_king(): return p.current_hp
	return 0

func _facts(s: ChessCoreState, side: String) -> Array:
	var hp := 0
	var queens := 0
	var rooks := 0
	var balance := 0
	for p in s.pieces:
		if p.color == side and p.is_king(): hp = p.current_hp
		if p.color == side and p.type_id == &"queen": queens += 1
		if p.color == side and p.type_id == &"rook": rooks += 1
		balance += int(ClassicCoreBackend.MATERIAL_VALUES.get(p.type_id,0)) * (1 if p.color==side else -1)
	return [hp, queens, balance, rooks]
