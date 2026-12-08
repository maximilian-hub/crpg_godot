extends DupreAiBrain
## Diagnostic-only subclass; never installed in live brains or timed trials.
var ranks := []
var shortlist := []
var examined := []

func _rank_actions(actions: Array[ChessPrimaryAction], policy) -> Array[Dictionary]:
	var ranked := await super._rank_actions(actions, policy)
	for entry in ranked:
		ranks.append({"action": ActionCodec.describe(entry.action), "policy": entry.policy})
	return ranked

func _select_candidates(ranked: Array[Dictionary], policy) -> Array[Dictionary]:
	var chosen := await super._select_candidates(ranked, policy)
	for entry in chosen:
		shortlist.append(ActionCodec.describe(entry.action))
	return chosen

func _evaluate_record_reply(record: Dictionary, reply: Dictionary) -> Dictionary:
	var result := await super._evaluate_record_reply(record, reply)
	examined.append({"root": ActionCodec.describe(record.action), "reply": _describe_reply(reply),
		"complete": result.get("complete", false), "valid": result.valid, "score": result.get("score")})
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
func audit(position: ChessPosition) -> Array:
	var state: ChessCoreState = ClassicChessCore.import_position(position).state
	var side := state.current_turn
	var rows := []
	for root in ClassicChessCore.legal_actions(state, side):
		var after := ClassicCoreBackend.resolve(state, ClassicCoreBackend.describe(root))
		if after.status != ChessCoreStepResult.Status.COMPLETED:
			rows.append({"id":root.piece_id,"unsettled":true})
			continue
		var path := []
		for sq in root.path: path.append([sq.x,sq.y])
		var row := {"piece_id":root.piece_id,"kind":root.kind,"from":[root.from.x,root.from.y],
			"target":[root.target.x,root.target.y],"path":path,"win":after.state.battle_result==side,
			"loss":after.state.battle_over and after.state.battle_result not in [side,"draw"],
			"terminal":after.state.battle_over,"unsettled":0,"reply_count":0,"after":_facts(after.state,side)}
		var worst: Array = row.after.duplicate()
		for reply in ClassicChessCore.legal_actions(after.state,after.state.current_turn):
			var outcome := ClassicCoreBackend.resolve(after.state,ClassicCoreBackend.describe(reply))
			if outcome.status != ChessCoreStepResult.Status.COMPLETED:
				row.unsettled += 1
				continue
			row.reply_count += 1
			if outcome.state.battle_over and outcome.state.battle_result == reply.color: row.loss = true
			var facts := _facts(outcome.state,side)
			for j in range(facts.size()): worst[j] = mini(worst[j], facts[j])
		row["floor"] = worst
		rows.append(row)
	return rows

func _facts(s: ChessCoreState, side: String) -> Array:
	var hp := 0
	var queens := 0
	var balance := 0
	for p in s.pieces:
		if p.color == side and p.is_king(): hp = p.current_hp
		if p.color == side and p.type_id == &"queen": queens += 1
		balance += int(ClassicCoreBackend.MATERIAL_VALUES.get(p.type_id,0)) * (1 if p.color==side else -1)
	return [hp, queens, balance]
