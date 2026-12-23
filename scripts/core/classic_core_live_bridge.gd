extends RefCounted
class_name ClassicCoreLiveBridge

## Owns the pure-core state for a live ChessBoardModel. Submits commands to
## ClassicChessCore and projects resolved events onto live pieces at their
## presentation cues. Callers submit actions through ChessBoardModel.

const PieceArrivalContext := preload("res://scripts/core/chess_piece_arrival_context.gd")
const TargetedAbilityContext := preload("res://scripts/core/chess_targeted_ability_presentation_context.gd")

var model: ChessBoardModel
var state: ChessCoreState
var active := false
var fallback_reason := ""
var resolution_count := 0
var rejected_transition_count := 0
var projection_mismatch_count := 0
var last_rejection_context := ""
var last_projection_mismatch_context := ""
var pending_completion_events: Array[ChessCoreEvent] = []
var presented_reaction_sequences: Dictionary = {}
# Individual animation impacts and the remaining event pass share these hits.
var projected_hits: Dictionary = {}


func _init(owner: ChessBoardModel) -> void:
	model = owner


func synchronize_from_projection() -> bool:
	var imported := ClassicChessCore.import_position(model._capture_projected_position())
	if not imported.ok:
		active = false
		state = null
		fallback_reason = String(imported.get("error", "Unsupported Classic position."))
		return false
	state = imported.state
	model._next_state_id = state.next_state_id
	active = true
	fallback_reason = ""
	return true


func deactivate(reason := "") -> void:
	active = false
	state = null
	fallback_reason = reason


func capture_position() -> ChessPosition:
	return ClassicChessCore.export_position(state) if active and state != null else null


func legal_actions(color: String) -> Array[ChessPrimaryAction]:
	if not active or state == null or state.current_turn != color:
		return []
	return analysis_actions(color)


func analysis_actions(color: String) -> Array[ChessPrimaryAction]:
	var result: Array[ChessPrimaryAction] = []
	if not active or state == null: return result
	for core_action in ClassicChessCore.analysis_actions(state, color):
		var piece := model.find_piece_by_id(core_action.piece_id)
		if piece != null:
			result.append(ChessPrimaryAction.new(core_action.kind as ChessPrimaryAction.Kind, piece, core_action.target, core_action.path))
	return result


func legal_moves(piece: ModelPiece) -> Array:
	var result := []
	if piece == null or not active or state == null: return result
	for action in ClassicChessCore.analysis_actions(state, piece.color):
		if action.kind == ChessCoreAction.Kind.MOVE and action.piece_id == piece.piece_id and action.path.size() == 1 and action.target not in result: result.append(action.target)
	return result


func legal_move_paths(piece: ModelPiece) -> Array:
	var result: Array = []
	if piece == null or not active or state == null: return result
	for action in ClassicChessCore.analysis_actions(state, piece.color):
		if action.kind == ChessCoreAction.Kind.MOVE and action.piece_id == piece.piece_id and action.path not in result:
			result.append(action.path.duplicate())
	return result


func active_ability_targets(piece: KingPiece) -> Array:
	var result: Array = []
	if piece == null or not active or state == null: return result
	for action in ClassicChessCore.analysis_actions(state, piece.color):
		if action.kind == ChessCoreAction.Kind.ACTIVE_ABILITY and action.piece_id == piece.piece_id and action.target not in result:
			result.append(action.target)
	return result


func is_archer_suppressed(piece: ArcherKing) -> bool:
	if piece == null or not active or state == null: return false
	var core_piece := state.piece_by_id(piece.piece_id)
	return ArcherCoreRules.is_suppressed(state, core_piece) if core_piece != null else false


func submit_move(piece: ModelPiece, target: Vector2i) -> bool:
	return await _submit_matching_action(piece, ChessCoreAction.Kind.MOVE, target, [target])


func submit_move_path(piece: ModelPiece, path: Array[Vector2i]) -> bool:
	return await _submit_matching_action(piece, ChessCoreAction.Kind.MOVE, path.back() if not path.is_empty() else Vector2i(-1, -1), path)


func submit_active_ability(piece: KingPiece, target: Vector2i) -> bool:
	return await _submit_matching_action(piece, ChessCoreAction.Kind.ACTIVE_ABILITY, target, [])


func set_cooldowns_disabled(disabled: bool) -> void:
	if state != null:
		state.active_ability_cooldowns_disabled = disabled
		if disabled:
			for piece in state.pieces:
				if piece.is_king():
					piece.current_cooldown = 0
					piece.cooldown_reset_pending = false


func _submit_matching_action(piece: ModelPiece, kind: ChessCoreAction.Kind, target: Vector2i, path: Array[Vector2i]) -> bool:
	if not active or state == null or piece == null: return false
	var action: ChessCoreAction
	for candidate in ClassicChessCore.legal_actions(state, state.current_turn):
		if candidate.kind == kind and candidate.piece_id == piece.piece_id and candidate.target == target and candidate.path == path:
			action = candidate
			break
	if action == null:
		_record_rejection("matching live action was not legal")
		return false
	var before := state
	var result := ClassicChessCore.resolve_action(before, action)
	if result.status not in [ChessCoreStepResult.Status.COMPLETED, ChessCoreStepResult.Status.PENDING_CHOICE]:
		_record_rejection("pure action resolution did not complete or request a choice")
		return false
	resolution_count += 1
	state = result.state
	if not model.begin_action(piece.color):
		state = before
		_record_rejection("live model refused to begin the projected action")
		return false
	model.primary_piece_acting.emit(piece)
	presented_reaction_sequences.clear()
	projected_hits.clear()
	var quarterly_context = null
	var rhetorician_context = null
	if action.kind == ChessCoreAction.Kind.ACTIVE_ABILITY and piece is ArcherKing:
		await _present_archer_volley(piece as ArcherKing, result.events)
	elif action.kind == ChessCoreAction.Kind.ACTIVE_ABILITY and piece is QuarterlyInitiativeKing:
		quarterly_context = await _present_quarterly_ability_started(before, result.state, action, piece as QuarterlyInitiativeKing, result.events)
	elif action.kind == ChessCoreAction.Kind.ACTIVE_ABILITY and piece is RhetoricianKing:
		rhetorician_context = await _present_rhetorician_ability_started(before, result.state, action, piece as RhetoricianKing, result.events)
	elif action.kind == ChessCoreAction.Kind.ACTIVE_ABILITY and (piece is CannonKing or piece is LeviathanKing):
		await _present_delayed_ability(before, result.state, action, piece as KingPiece, result.events)
	elif action.kind == ChessCoreAction.Kind.ACTIVE_ABILITY and piece is WraithKing:
		await _present_wraith_ability(before, result.state, action, piece as WraithKing, result.events)
	elif action.kind == ChessCoreAction.Kind.ACTIVE_ABILITY and piece is SlimeKing:
		await _present_slime_ability(before, result.state, action, piece as SlimeKing, result.events)
	elif action.kind == ChessCoreAction.Kind.ACTIVE_ABILITY:
		await _present_active_ability(before, result.state, action, piece as KingPiece, result.events)
	else:
		await _present_primary_transition(before, result.state, action, piece, result.events)
	await _present_tile_effect_additions(result.events, result.state)
	_present_archer_state_events(result.events)
	await _present_consequences(result.events)
	var completion_events: Array[ChessCoreEvent] = result.events.duplicate()
	if result.status == ChessCoreStepResult.Status.PENDING_CHOICE:
		if result.choice.kind == &"movement_type_grant":
			var target_core := state.piece_by_id(result.choice.target_piece_id)
			var grant_target := model.find_piece_by_id(result.choice.target_piece_id)
			var selected := await model.request_movement_type_grant(piece as QuarterlyInitiativeKing, grant_target)
			var choice_result := ClassicChessCore.resolve_choice(state, selected)
			if choice_result.status not in [ChessCoreStepResult.Status.COMPLETED, ChessCoreStepResult.Status.PENDING_CHOICE]:
				state = before; model.cancel_action(); _record_rejection("movement grant choice failed to resolve"); return false
			resolution_count += 1
			state = choice_result.state
			completion_events.append_array(choice_result.events)
			if grant_target != null and target_core != null:
				grant_target.grant_movement_type(StringName(selected))
			result = choice_result
			await _present_consequences(choice_result.events)
			if quarterly_context != null:
				quarterly_context.report_effect()
				await quarterly_context.wait_for_aftermath()
		var was_promotion := result.choice != null and result.choice.kind == &"promotion"
		result = await _present_promotions(result, completion_events)
		if result.status == ChessCoreStepResult.Status.REJECTED:
			state = before
			model.cancel_action()
			return false
		if was_promotion and rhetorician_context != null:
			rhetorician_context.report_effect()
			await rhetorician_context.wait_for_aftermath()
		if result.status == ChessCoreStepResult.Status.PENDING_CHOICE:
			pending_completion_events.assign(completion_events)
			await _present_reaction_events(completion_events, false)
			return true
	await _complete_action_from_events(completion_events)
	return true


func _present_rhetorician_ability_started(before: ChessCoreState, after: ChessCoreState, action: ChessCoreAction, king: RhetoricianKing, events: Array[ChessCoreEvent]):
	var target_core := before.occupant(action.target)
	var target := model.find_piece_by_id(target_core.piece_id) if target_core != null else null
	var context = TargetedAbilityContext.new(king, RhetoricianKing.ACTIVE_ABILITY_ID, RhetoricianKing.ACTIVE_ABILITY_NAME, action.target, target)
	model.targeted_ability_committed.emit(context)
	context.close_claims()
	await context.wait_for_impact()
	if target != null:
		var delta := king.coordinate - target.coordinate
		var destination := target.coordinate + Vector2i(signi(delta.x), signi(delta.y))
		var occupant := model.board[destination.x][destination.y] as ModelPiece
		if occupant == null:
			await _present_move(target, target.coordinate, destination, true)
		else:
			await _present_capture(target, occupant, target.coordinate, destination, destination, events, true)
	# Promotion occurs inside the compelled movement before the ability returns;
	# later reaction choices occur after the ability effect has completed.
	if after.pending_choice == null or after.pending_choice.kind != &"promotion":
		context.report_effect()
		await context.wait_for_aftermath()
	return context


func _present_quarterly_ability_started(before: ChessCoreState, after: ChessCoreState, action: ChessCoreAction, king: QuarterlyInitiativeKing, events: Array[ChessCoreEvent]):
	var target_core := before.occupant(action.target)
	var target := model.find_piece_by_id(target_core.piece_id) if target_core != null else null
	var context = TargetedAbilityContext.new(king, king.get_active_ability_id(), king.get_active_ability_name(), action.target, target)
	model.targeted_ability_committed.emit(context)
	context.close_claims()
	await context.wait_for_impact()
	var damage_event := _first_damage_event(events, king.piece_id)
	if damage_event != null:
		_project_damage(king, damage_event, events)
		if king.current_hp <= 0:
			model.destroy_piece(king, true)
	if after.pending_choice == null:
		context.report_effect()
		await context.wait_for_aftermath()
	return context


func _present_active_ability(before: ChessCoreState, after: ChessCoreState, action: ChessCoreAction, king: KingPiece, events: Array[ChessCoreEvent]) -> void:
	var target_core := before.occupant(action.target)
	var target := model.find_piece_by_id(target_core.piece_id) if target_core != null else null
	var ability_id: StringName = king.get_active_ability_id()
	var ability_name := king.get_active_ability_name()
	var context = TargetedAbilityContext.new(king, ability_id, ability_name, action.target, target)
	model.targeted_ability_committed.emit(context)
	context.close_claims()
	await context.wait_for_impact()
	if king is NecromancerKing:
		for event in events:
			if event.kind == &"piece_summoned":
				await _present_summoned_piece(event)
				break
	elif king is MinotaurKing:
		await _present_charge_effect(before, after, action, king, target, events)
	else:
		var damage_event := _first_damage_event(events, target.piece_id)
		if damage_event != null:
			_project_damage(target, damage_event, events)
			if target.current_hp <= 0:
				model.destroy_piece(target, true)
	var final_king := after.piece_by_id(king.piece_id)
	if final_king != null:
		king.current_cooldown = final_king.current_cooldown
		king.cooldown_reset_pending = final_king.cooldown_reset_pending
		king.initial_cooldown_turn_pending = final_king.initial_cooldown_turn_pending
		if king.cooldown_reset_pending:
			king.cooldown_scheduled.emit(king)
		else:
			king.cooldown_ready.emit(king)
	context.report_effect()
	await context.wait_for_aftermath()


func _present_archer_volley(archer: ArcherKing, events: Array[ChessCoreEvent]) -> void:
	var targets: Array[Vector2i] = []
	var hits: Array[ChessCoreEvent] = []
	for event in events:
		if event.kind == &"archer_volley_committed":
			targets.assign(event.data.targets)
		elif event.kind in [&"cooldown_scheduled", &"cooldown_ready"]:
			break
		elif event.kind == &"piece_damaged":
			hits.append(event)

	var gate := ChessBoardModel.VolleyGate.new()
	var remaining_hits := hits.duplicate()
	gate.arrow_hit.connect(func(piece: ModelPiece):
		for hit in remaining_hits:
			if hit.data.piece_id == piece.piece_id:
				remaining_hits.erase(hit)
				_project_damage(piece, hit, events)
				break
	)
	model.archer_volley_committed.emit(archer, targets, gate)
	gate.close()
	await gate.wait_until_released()
	# Instant presentation has no flying arrows. Apply any unreported hits in core order.
	for hit in remaining_hits:
		var target := model.find_piece_by_id(hit.data.piece_id)
		if target != null:
			_project_damage(target, hit, events)
	for hit in hits:
		if hit.data.current_hp <= 0:
			var target := model.find_piece_by_id(hit.data.piece_id)
			if target != null: model.destroy_piece(target, true)
	_sync_piece_from_core(archer, state.piece_by_id(archer.piece_id))


func _present_delayed_ability(_before: ChessCoreState, after: ChessCoreState, action: ChessCoreAction, king: KingPiece, events: Array[ChessCoreEvent]) -> void:
	var context = TargetedAbilityContext.new(king, king.active_ability_id, king.active_ability_name, action.target, null)
	model.targeted_ability_committed.emit(context)
	context.close_claims()
	await context.wait_for_impact()
	var added_event: ChessCoreEvent
	for event in events:
		if event.kind == &"autonomous_entity_added": added_event = event; break
	if added_event != null:
		var core_entity: ChessCoreAutonomousEntity = after.entities_by_id.get(String(added_event.data.get("entity_id", "")))
		if core_entity != null:
			var entity: ChessAutonomousEntityState = core_entity.to_entity_state()
			model.autonomous_entities.append(entity)
			model._reserve_state_id(entity.entity_id)
			var gate := CompletionGate.new()
			model.autonomous_entity_added.emit(entity, gate)
			gate.close()
			await gate.wait_until_released()
	var final_king := after.piece_by_id(king.piece_id)
	_sync_piece_from_core(king, final_king)
	if king is CannonKing:
		king.scheduled_arc_cooldown = int(final_king.custom_state.get("scheduled_arc_cooldown", king.base_cooldown)) if final_king != null else king.base_cooldown
	context.report_effect()
	await context.wait_for_aftermath()


func _present_wraith_ability(before: ChessCoreState, after: ChessCoreState, action: ChessCoreAction, king: WraithKing, events: Array[ChessCoreEvent]) -> void:
	var target_core := before.occupant(action.target)
	var target := model.find_piece_by_id(target_core.piece_id) if target_core != null else null
	var context = TargetedAbilityContext.new(king, WraithKing.ACTIVE_ABILITY_ID, WraithKing.ACTIVE_ABILITY_NAME, action.target, target)
	model.targeted_ability_committed.emit(context)
	context.close_claims()
	await context.wait_for_impact()
	for event in events:
		if event.kind == &"autonomous_entity_removed" and StringName(event.data.get("reason", &"")) == &"replaced":
			await _present_entity_removed(event)
		elif event.kind == &"autonomous_entity_added" and StringName(event.data.get("type_id", &"")) == &"wraith":
			var core_entity: ChessCoreAutonomousEntity = after.entities_by_id.get(String(event.data.get("entity_id", "")))
			if core_entity != null:
				var entity := core_entity.to_entity_state()
				model.autonomous_entities.append(entity)
				model._reserve_state_id(entity.entity_id)
				var gate := CompletionGate.new()
				model.autonomous_entity_added.emit(entity, gate)
				gate.close()
				await gate.wait_until_released()
	_sync_piece_from_core(king, after.piece_by_id(king.piece_id))
	context.report_effect()
	await context.wait_for_aftermath()


func _present_slime_ability(before: ChessCoreState, after: ChessCoreState, action: ChessCoreAction, king: SlimeKing, events: Array[ChessCoreEvent]) -> void:
	var before_king := before.piece_by_id(king.piece_id)
	var is_release := SlimeCoreRules.is_engulfing(before_king)
	var target_core := before.occupant(action.target)
	var target := model.find_piece_by_id(target_core.piece_id) if target_core != null else null
	var ability_id := SlimeKing.RELEASE_ABILITY_ID if is_release else SlimeKing.ACTIVE_ABILITY_ID
	var ability_name := SlimeKing.RELEASE_ABILITY_NAME if is_release else SlimeKing.ACTIVE_ABILITY_NAME
	var context = TargetedAbilityContext.new(king, ability_id, ability_name, action.target, target)
	model.targeted_ability_committed.emit(context)
	context.close_claims()
	await context.wait_for_impact()
	if is_release:
		for event in events:
			if event.kind == &"piece_released":
				await _present_released_piece(event)
				break
	elif target != null:
		var origin := king.coordinate
		model.board[origin.x][origin.y] = null
		if model.board[action.target.x][action.target.y] == target:
			model.board[action.target.x][action.target.y] = null
		var gate := CompletionGate.new()
		model.piece_engulfed.emit(king, target, gate)
		gate.close()
		await gate.wait_until_released()
		model.unregister_piece(target)
		await _present_move(king, origin, action.target, true)
	_sync_piece_from_core(king, after.piece_by_id(king.piece_id))
	context.report_effect()
	await context.wait_for_aftermath()
	if target != null and is_instance_valid(target):
		target.free()


func submit_reaction_selection(coord: Vector2i) -> bool:
	if not active or state == null or state.pending_choice == null or state.pending_choice.kind not in [&"raise_dead", &"split", &"engulf_release"] or coord not in state.pending_choice.options:
		return false
	var choice_kind: StringName = state.pending_choice.kind
	var choice_sequence := state.pending_choice.sequence
	model.pending_reaction.clear()
	var result := ClassicChessCore.resolve_choice(state, coord)
	if result.status not in [ChessCoreStepResult.Status.COMPLETED, ChessCoreStepResult.Status.PENDING_CHOICE]:
		_record_rejection("reaction choice failed to resolve")
		return false
	state = result.state
	model.authoritative_selection_committed.emit(choice_kind, coord)
	resolution_count += 1
	pending_completion_events.append_array(result.events)
	# Finish the selected reaction before presenting any hits it causes on turn entry.
	var choice_end := result.events.size()
	for index in range(result.events.size()):
		var event := result.events[index]
		if event.kind == &"reaction_finished" and event.data.sequence == choice_sequence:
			choice_end = index + 1
			break
	await _present_reaction_events(result.events.slice(0, choice_end), true)
	var consequences := result.events.slice(choice_end)
	await _present_consequences(consequences)
	await _present_reaction_events(consequences, false)
	result = await _present_promotions(result, pending_completion_events)
	if result.status == ChessCoreStepResult.Status.REJECTED: return false
	if result.status == ChessCoreStepResult.Status.PENDING_CHOICE: return true
	var completed := pending_completion_events.duplicate()
	pending_completion_events.clear()
	await _complete_action_from_events(completed)
	return true


func _present_promotions(result: ChessCoreStepResult, events: Array[ChessCoreEvent]) -> ChessCoreStepResult:
	while result.status == ChessCoreStepResult.Status.PENDING_CHOICE and result.choice.kind == &"promotion":
		var pawn := model.find_piece_by_id(result.choice.piece_id)
		var selected := await model.request_promotion_selection(pawn)
		var before := state
		result = ClassicChessCore.resolve_choice(state, selected)
		if result.status == ChessCoreStepResult.Status.REJECTED:
			_record_rejection("promotion choice failed to resolve")
			return result
		state = result.state
		resolution_count += 1
		events.append_array(result.events)
		await _present_promotion(before, state, pawn)
		await _present_consequences(result.events)
	return result


func resolve_unplayable_turns() -> bool:
	if not active or state == null or state.battle_over or not ClassicChessCore.legal_actions(state, state.current_turn).is_empty():
		return false
	var result := ClassicChessCore.resolve_forced_passes(state)
	if result.status not in [ChessCoreStepResult.Status.COMPLETED, ChessCoreStepResult.Status.PENDING_CHOICE]:
		_record_rejection("forced-pass resolution failed")
		return false
	state = result.state
	resolution_count += 1
	presented_reaction_sequences.clear()
	projected_hits.clear()
	await _present_consequences(result.events)
	var events := result.events.duplicate()
	result = await _present_promotions(result, events)
	if result.status == ChessCoreStepResult.Status.REJECTED: return false
	if result.status == ChessCoreStepResult.Status.PENDING_CHOICE:
		pending_completion_events.assign(events)
		await _present_reaction_events(result.events, false)
		return true
	await _apply_turn_events(events)
	model.position_revision += 1
	_validate_projection("forced-pass completion")
	if state.battle_over: model.battle_finished.emit(state.battle_result)
	model.settled_action_completed.emit()
	return true


func _present_primary_transition(before: ChessCoreState, after: ChessCoreState, action: ChessCoreAction, piece: ModelPiece, events: Array[ChessCoreEvent]) -> void:
	var origin := action.from
	var defender := model.board[action.target.x][action.target.y] as ModelPiece
	var captured_at := action.target
	if piece.type == "pawn" and defender == null and origin.y != action.target.y:
		captured_at = Vector2i(origin.x, action.target.y)
		defender = model.board[captured_at.x][captured_at.y] as ModelPiece
	var castle := _castling_event(piece, events)
	if castle != null:
		await _present_castle(piece as KingPiece, castle)
	elif piece is CheckerPiece:
		await _present_checker_steps(piece, events)
	elif piece is LeviathanKing:
		for event in events:
			if event.kind != &"leviathan_step": continue
			if event.data.victims.is_empty():
				await _present_move(piece, origin, action.target)
			else:
				await _present_leviathan_contact(piece, action.target, event, events)
			break
	elif action.path.size() == 2 and piece is ArakneKing:
		await _present_skitter(piece, origin, action.path[0], action.target, events)
	elif piece is ArcherKing and defender != null:
		var attack_committed := events.any(func(event: ChessCoreEvent):
			return event.kind == &"archer_attack_committed" and String(event.data.get("attacker_id", "")) == piece.piece_id
		)
		if attack_committed:
			var damage_event := _first_damage_event(events, defender.piece_id)
			var presentation := PieceArrivalContext.new([piece], true, true)
			model.archer_attack_committed.emit(piece, defender, origin, action.target, presentation)
			presentation.close_claims()
			await presentation.wait_for_impact()
			if damage_event != null:
				_project_damage(defender, damage_event, events)
				if defender.current_hp <= 0: model.destroy_piece(defender, true)
			elif after.piece_by_id(defender.piece_id) == null:
				model.destroy_piece(defender, true)
			await presentation.wait_for_aftermath()
	elif defender != null and defender.current_hp > piece.attack_power:
		await _present_damage(piece, defender, events, action.target)
	elif defender != null and after.piece_by_id(defender.piece_id) == null:
		await _present_capture(piece, defender, origin, action.target, captured_at, events)
	else:
		await _present_move(piece, origin, action.target)
	model.last_move = {"from": origin, "to": action.target, "piece": piece}
	if not _has_automatic_reaction(events) and not events.any(func(event): return event.kind == &"wave_started"):
		_sync_piece_from_core(piece, state.piece_by_id(piece.piece_id))


func _present_reaction_events(events: Array[ChessCoreEvent], include_piece_events: bool) -> void:
	var selected_reaction_active := false
	for event in events:
		var piece_id := String(event.data.get("piece_id", ""))
		var caller := model.find_piece_by_id(piece_id)
		var action_type := String(event.data.get("action_type", ""))
		match event.kind:
			&"reaction_selection_preparing":
				if caller != null:
					# An earlier choice can open a square that was blocked at impact.
					if action_type == "raise_dead":
						model.raise_dead_targets_available.emit(event.data.event_coordinate, event.data.sequence)
					var gate := CompletionGate.new()
					model.reaction_selection_preparing.emit(caller, action_type, event.data.get("targets", []).duplicate(), gate)
					gate.close()
					await gate.wait_until_released()
			&"reaction_selection_requested":
				if caller != null:
					var targets: Array = event.data.get("targets", []).duplicate()
					model.pending_reaction = {
						"calling_piece": caller, "action_type": action_type,
						"event_data": state.pending_choice.event_coordinate if state.pending_choice != null else Vector2i(-1, -1),
						"sequence": int(event.data.get("sequence", 0)), "targets": targets,
					}
					model.reaction_selection_requested.emit(caller, action_type, targets)
			&"reaction_selection_committed":
				selected_reaction_active = true
				if caller != null: model.reaction_selection_committed.emit(caller, action_type, event.data.get("target"))
			&"tile_effect_removed":
				if include_piece_events and selected_reaction_active: _present_tile_effect_removed(event)
			&"tile_effect_added":
				if include_piece_events and selected_reaction_active: _present_tile_effect_added(event, state)
			&"piece_moved":
				if include_piece_events and selected_reaction_active and caller != null:
					await _present_move(caller, event.data.get("from", caller.coordinate), event.data.get("to", caller.coordinate))
			&"piece_captured":
				if include_piece_events and selected_reaction_active:
					var attacker := model.find_piece_by_id(String(event.data.get("attacker_id", "")))
					var defender := model.find_piece_by_id(String(event.data.get("defender_id", "")))
					if attacker != null and defender != null:
						await _present_capture(attacker, defender, event.data.get("from", attacker.coordinate), event.data.get("to", defender.coordinate), event.data.get("captured_at", defender.coordinate), events)
			&"piece_damaged":
				if include_piece_events and selected_reaction_active:
					var damaged := model.find_piece_by_id(piece_id)
					if damaged != null:
						_project_damage(damaged, event, events)
			&"piece_summoned":
				if include_piece_events: await _present_summoned_piece(event)
			&"piece_released":
				if include_piece_events: await _present_released_piece(event)
			&"piece_destroyed":
				if include_piece_events:
					var destroyed := model.find_piece_by_id(piece_id)
					if destroyed != null: model.destroy_piece(destroyed, true)
			&"reaction_selection_resolved":
				if caller != null: model.reaction_selection_resolved.emit(caller, action_type, event.data.get("target"))
				selected_reaction_active = false
			&"reaction_finished":
				if include_piece_events:
					_present_reaction_finished(event)


func _present_one_socratic_action(selected: ChessCoreEvent, consequence_events: Array[ChessCoreEvent]) -> void:
	var piece := model.find_piece_by_id(String(selected.data.get("piece_id", "")))
	if piece == null:
		return
	model.primary_piece_acting.emit(piece)
	var origin: Vector2i = selected.data.get("from", piece.coordinate)
	var target: Vector2i = selected.data.get("target", Vector2i(-1, -1))
	var path: Array[Vector2i] = []
	path.assign(selected.data.get("path", []))
	var defender := model.board[target.x][target.y] as ModelPiece
	var captured_at := target
	if piece.type == "pawn" and defender == null and origin.y != target.y:
		captured_at = Vector2i(origin.x, target.y)
		defender = model.board[captured_at.x][captured_at.y] as ModelPiece
	var castle := _castling_event(piece, consequence_events)
	if castle != null:
		await _present_castle(piece as KingPiece, castle)
	elif piece is CheckerPiece:
		await _present_checker_steps(piece, consequence_events)
	elif path.size() == 2 and piece is ArakneKing:
		await _present_skitter(piece, origin, path[0], target, consequence_events)
	elif defender != null:
		var damage_event := _first_damage_event(consequence_events, defender.piece_id)
		if damage_event != null and int(damage_event.data.get("current_hp", defender.current_hp)) > 0:
			await _present_damage(piece, defender, consequence_events)
		else:
			await _present_capture(piece, defender, origin, target, captured_at, consequence_events)
	else:
		await _present_move(piece, origin, target)
	model.last_move = {"from": origin, "to": target, "piece": piece}

func _present_summoned_piece(event: ChessCoreEvent) -> void:
	var coordinate: Vector2i = event.data.get("coordinate", Vector2i(-1, -1))
	var piece := ChessPieceCatalog.create_piece(StringName(event.data.get("piece_type", &"bone_pawn")), String(event.data.get("color", "")), coordinate)
	if piece == null: return
	piece.piece_id = String(event.data.get("piece_id", ""))
	model._reserve_state_id(piece.piece_id)
	if not model.add_piece(piece, coordinate):
		piece.free()
		return
	await model.announce_piece_summoned(piece)


func _present_released_piece(event: ChessCoreEvent) -> void:
	var coordinate: Vector2i = event.data.get("coordinate", Vector2i(-1, -1))
	var piece_id := String(event.data.get("piece_id", ""))
	var core_piece := SlimeCoreRules.restore_snapshot(event.data.snapshot, coordinate)
	if core_piece == null:
		return
	var piece := ChessPieceCatalog.create_piece(core_piece.type_id, core_piece.color, coordinate)
	if piece == null:
		return
	piece.piece_id = piece_id
	_sync_piece_from_core(piece, core_piece)
	model._reserve_state_id(piece.piece_id)
	if not model.add_piece(piece, coordinate):
		piece.free()
		return
	var source := model.find_piece_by_id(String(event.data.get("source_piece_id", ""))) as SlimeKing
	var gate := CompletionGate.new()
	model.piece_released.emit(source, piece, gate)
	gate.close()
	await gate.wait_until_released()


func _present_checker_steps(piece: CheckerPiece, events: Array[ChessCoreEvent]) -> void:
	for event in events:
		if event.kind == &"action_finished": break
		if event.kind != &"checker_step" or event.data.piece_id != piece.piece_id: continue
		var data := event.data
		var victim := model.find_piece_by_id(data.victim) if data.victim != "" else null
		if victim != null and data.captured:
			await _present_capture(piece, victim, data.from, data.to, victim.coordinate, events, true)
		else:
			var arrival := Callable()
			if victim != null:
				var damage := _first_damage_event(events, victim.piece_id)
				arrival = func(): _project_damage(victim, damage, events)
			await _present_move(piece, data.from, data.to, true, 0, arrival)
		if data.crowned: piece.restore_custom_state({"crowned": true})


func _present_skitter(piece: ArakneKing, origin: Vector2i, intermediate: Vector2i, target: Vector2i, events: Array[ChessCoreEvent]) -> void:
	await _present_move(piece, origin, intermediate)
	# A wraith can hit on the first landing and end the skitter there.
	var landed_at := -1
	for index in range(events.size()):
		var event := events[index]
		if event.kind == &"piece_landed" and event.data.piece_id == piece.piece_id and event.data.to == intermediate:
			landed_at = index
		elif event.kind == &"skitter_step_started" and event.data.piece_id == piece.piece_id and landed_at >= 0:
			if index > landed_at + 1:
				await _present_consequences(events.slice(landed_at + 1, index))
			model.skitter_step_started.emit(piece, intermediate, target)
			await _present_move(piece, intermediate, target)
			return


func _present_move(piece: ModelPiece, origin: Vector2i, target: Vector2i, self_propelled := false, arrival_stun_duration := 0, on_arrival := Callable()) -> void:
	model.clear_live_piece(piece)
	piece.coordinate = target
	model.index_live_piece(piece)
	piece.has_moved = true
	var presentation := PieceArrivalContext.new([piece], false, self_propelled)
	model.piece_move_committed.emit(piece, origin, target, presentation)
	presentation.close_claims()
	await presentation.wait_for_arrival(piece)
	if on_arrival.is_valid(): on_arrival.call()
	if arrival_stun_duration > 0:
		piece.stunned = true
		piece.stun_timer = arrival_stun_duration
		model.piece_stunned.emit(piece, arrival_stun_duration)
	await model._announce_piece_landed(piece, origin, target)
	await presentation.wait_for_aftermath()


func _present_leviathan_contact(king: LeviathanKing, anchor: Vector2i, step: ChessCoreEvent, events: Array[ChessCoreEvent]) -> void:
	var origin := king.coordinate
	var hits := {}
	var defeated: Array[ModelPiece] = []
	for id in step.data.victims:
		var victim := model.find_piece_by_id(id)
		var hit := _first_damage_event(events, id)
		if victim == null or hit == null: continue
		hits[victim] = hit
		if hit.data.current_hp <= 0: defeated.append(victim)

	var presentation := PieceArrivalContext.new([king], true)
	model.leviathan_contact.emit(king, anchor, defeated, step.data.advance, presentation)
	presentation.close_claims()
	await presentation.wait_for_impact()
	for victim: ModelPiece in hits:
		var hit: ChessCoreEvent = hits[victim]
		_project_damage(victim, hit, events)
		if victim in defeated:
			model.destroy_piece(victim, true)
	await presentation.wait_for_arrival(king)
	if step.data.advance:
		model.clear_live_piece(king)
		king.coordinate = anchor
		king.has_moved = true
		model.index_live_piece(king)
		await model._announce_piece_landed(king, origin, anchor)
	await presentation.wait_for_aftermath()


func _present_capture(attacker: ModelPiece, defender: ModelPiece, origin: Vector2i, target: Vector2i, captured_at: Vector2i, events: Array[ChessCoreEvent], self_propelled := false) -> void:
	model.board[origin.x][origin.y] = null
	model.clear_live_piece(defender)
	model.board[target.x][target.y] = attacker
	attacker.coordinate = target
	attacker.has_moved = true
	var presentation := PieceArrivalContext.new([attacker], true, self_propelled)
	model.piece_capture_committed.emit(attacker, defender, origin, target, captured_at, presentation)
	presentation.close_claims()
	await presentation.wait_for_impact()
	# Pure Core resolves the complete action before presentation begins, but a
	# capture reaction should still announce itself at physical contact. This is
	# the hand rig's defender-pickup/clack beat, before its placement and retreat.
	_present_capture_reactions_at_impact(events, defender.piece_id)
	model.destroy_piece(defender, false)
	await presentation.wait_for_arrival(attacker)
	await model._announce_piece_landed(attacker, origin, target)
	await presentation.wait_for_aftermath()


func _present_capture_reactions_at_impact(events: Array[ChessCoreEvent], victim_id: String) -> void:
	for event in events:
		if (
			event.kind == &"reaction_queued"
			and StringName(event.data.get("action_type", &"")) == &"raise_dead"
			and event.data.get("victim_id") == victim_id
		):
			_present_reaction_queued_event(event)


func _present_reaction_queued_event(event: ChessCoreEvent) -> void:
	var sequence := int(event.data.get("sequence", 0))
	if presented_reaction_sequences.has(sequence):
		return
	var caller := model.find_piece_by_id(String(event.data.get("piece_id", "")))
	if caller == null:
		return
	presented_reaction_sequences[sequence] = true
	if event.data.action_type == &"raise_dead" and _raise_dead_has_targets(sequence):
		model.raise_dead_targets_available.emit(event.data.event_coordinate, sequence)
	model.reaction_queued.emit(
		caller,
		String(event.data.get("action_type", "")),
		event.data.get("event_coordinate"),
		sequence
	)


func _raise_dead_has_targets(sequence: int) -> bool:
	var choice := state.pending_choice
	if choice != null and choice.kind == &"raise_dead" and choice.sequence == sequence:
		return not choice.options.is_empty()
	for reaction in state.reaction_queue:
		if reaction.sequence == sequence:
			return not ClassicChessCore.raise_dead_targets(state, reaction.event_coordinate).is_empty()
	return false


func _present_reaction_finished(event: ChessCoreEvent) -> void:
	model.reaction_finished.emit(model.find_piece_by_id(event.data.piece_id), event.data.action_type, event.data.event_coordinate, event.data.sequence, event.data.resolved)


func _project_damage(piece: ModelPiece, hit: ChessCoreEvent, events: Array[ChessCoreEvent]) -> void:
	if projected_hits.has(hit):
		return
	projected_hits[hit] = true
	piece.current_hp = int(hit.data.current_hp)
	model.piece_damaged.emit(piece, int(hit.data.amount), piece.current_hp, piece.max_hp)
	# The core emits the reactions caused by this hit directly after piece_damaged.
	# Stop at the next event so later hits in the same action keep their own cues.
	var index := events.find(hit) + 1
	while index < events.size() and events[index].kind == &"reaction_queued":
		_present_reaction_queued_event(events[index])
		index += 1


func _present_damage(attacker: ModelPiece, defender: ModelPiece, events: Array[ChessCoreEvent], contact := Vector2i(-1, -1)) -> void:
	var gate := CompletionGate.new()
	model.piece_attack_committed.emit(attacker, defender, attacker.coordinate, defender.coordinate if contact.x < 0 else contact, gate)
	gate.close()
	var damage_event := _first_damage_event(events, defender.piece_id)
	if damage_event != null:
		_project_damage(defender, damage_event, events)
	await gate.wait_until_released()


func _present_charge_effect(before: ChessCoreState, after: ChessCoreState, action: ChessCoreAction, minotaur: MinotaurKing, target: ModelPiece, events: Array[ChessCoreEvent]) -> void:
	var target_core := before.occupant(action.target)
	if target_core == null:
		var stun_duration := 0
		for event in events:
			if event.kind == &"piece_stunned" and event.data.piece_id == minotaur.piece_id:
				stun_duration = int(event.data.duration)
				break
		await _present_move(minotaur, action.from, action.target, false, stun_duration)
		return
	if target_core.max_hp <= 1:
		await _present_capture(minotaur, target, action.from, action.target, action.target, events)
		return
	var final_minotaur := after.piece_by_id(minotaur.piece_id)
	# Rage may subsequently destroy the charging Minotaur; its Charge landing is
	# still the square immediately before the durable target.
	var direction := Vector2i(signi(action.target.x - action.from.x), signi(action.target.y - action.from.y))
	var landing := action.target - direction
	if final_minotaur != null and final_minotaur.coordinate != landing:
		landing = final_minotaur.coordinate
	var damage_event := _first_damage_event(events, target.piece_id)
	await _present_move(minotaur, action.from, landing, false, 0, func():
		if damage_event != null:
			_project_damage(target, damage_event, events)
			if target.current_hp <= 0:
				model.destroy_piece(target, true)
	)


func _first_damage_event(events: Array[ChessCoreEvent], piece_id: String) -> ChessCoreEvent:
	for event in events:
		if event.kind == &"automatic_reaction_started":
			break
		if event.kind == &"piece_damaged" and String(event.data.get("piece_id", "")) == piece_id:
			return event
	return null


func _has_automatic_reaction(events: Array[ChessCoreEvent]) -> bool:
	for event in events:
		if event.kind == &"automatic_reaction_started": return true
	return false


func _castling_event(piece: ModelPiece, events: Array[ChessCoreEvent]) -> ChessCoreEvent:
	if not piece is KingPiece: return null
	for event in events:
		# A forced move later in this turn has its own presentation.
		if event.kind == &"socratic_action_selected": break
		if event.kind == &"pieces_castled" and event.data.king_id == piece.piece_id:
			return event
	return null


func _present_castle(king: KingPiece, event: ChessCoreEvent) -> void:
	var origin: Vector2i = event.data.king_from
	var target: Vector2i = event.data.king_to
	var rook_from: Vector2i = event.data.rook_from
	var rook_to: Vector2i = event.data.rook_to
	var rook := model.board[rook_from.x][rook_from.y] as ModelPiece
	model.clear_live_piece(king)
	model.clear_live_piece(rook)
	king.coordinate = target; king.has_moved = true
	rook.coordinate = rook_to; rook.has_moved = true
	model.index_live_piece(king)
	model.index_live_piece(rook)
	var presentation := PieceArrivalContext.new([rook, king])
	model.piece_castling_committed.emit(king, rook, origin, target, rook_from, rook_to, presentation)
	presentation.close_claims()
	await presentation.wait_for_arrival(rook)
	await model._announce_piece_landed(rook, rook_from, rook_to)
	await presentation.wait_for_arrival(king)
	await model._announce_piece_landed(king, origin, target)
	await presentation.wait_for_aftermath()


func _present_promotion(_before: ChessCoreState, after: ChessCoreState, pawn: ModelPiece) -> void:
	var promoted_core := after.occupant(pawn.coordinate)
	if promoted_core == null or promoted_core.type_id == &"pawn": return
	var promoted := ChessPieceCatalog.create_piece(promoted_core.type_id, promoted_core.color, promoted_core.coordinate)
	promoted.piece_id = promoted_core.piece_id
	model._reserve_state_id(promoted.piece_id)
	_sync_piece_from_core(promoted, promoted_core)
	model.retire_piece(pawn)
	model.inject_dependencies(promoted)
	model.board[pawn.coordinate.x][pawn.coordinate.y] = promoted
	# Publish the authoritative target before promotion listeners run.
	for entity in after.autonomous_entities:
		if entity.type_id == &"wraith" and entity.target_piece_id == promoted.piece_id:
			var projected := _model_entity(entity.entity_id)
			if projected != null: projected.target_piece_id = promoted.piece_id
	var completion := CompletionGate.new()
	model.piece_promotion_committed.emit(pawn, promoted, completion)
	completion.close()
	await completion.wait_until_released()
	model.piece_transformed.emit(pawn, promoted)


func _complete_action_from_events(events: Array[ChessCoreEvent]) -> void:
	model.pending_reaction.clear()
	model.action_in_progress = false
	model.action_owner_color = ""
	await _apply_turn_events(events)
	model.position_revision += 1
	# Validate the facade before completion signals allow listeners to begin the
	# next lifecycle operation or otherwise alter the newly settled projection.
	_validate_projection("action completion")
	if state.battle_over:
		model.battle_finished.emit(state.battle_result)
	else:
		model.action_finished.emit()
	model.settled_action_completed.emit()


func _record_rejection(context: String) -> void:
	rejected_transition_count += 1
	last_rejection_context = context


func _record_projection_mismatch(context: String) -> void:
	projection_mismatch_count += 1
	last_projection_mismatch_context = context


func _apply_turn_events(events: Array[ChessCoreEvent]) -> void:
	var forced_sequence_started := false
	model.current_turn = state.current_turn
	model.global_turn_number = state.global_turn_number
	model.consecutive_forced_passes = state.consecutive_forced_passes
	model.defeated_king_colors.assign(state.defeated_king_colors)
	model.battle_over = state.battle_over
	model.battle_result = state.battle_result
	model.last_move.clear()
	if not state.last_move.is_empty():
		var moved_piece := model.find_piece_by_id(String(state.last_move.get("piece_id", "")))
		var move_target: Vector2i = state.last_move.get("to", Vector2i.ZERO)
		if moved_piece == null:
			var occupant := model.board[move_target.x][move_target.y] as ModelPiece if model.is_in_bounds(move_target.x, move_target.y) else null
			if occupant != null and occupant.color == String(state.last_move.get("piece_color", "")):
				moved_piece = occupant
		model.last_move = {
			"from": state.last_move.get("from", Vector2i.ZERO),
			"to": move_target,
			"piece": moved_piece,
			"piece_type": state.last_move.get("piece_type", moved_piece.get_position_type_id() if moved_piece != null else &""),
			"piece_color": state.last_move.get("piece_color", moved_piece.color if moved_piece != null else ""),
		}
	model._projected_random_states = state.random_states.duplicate(true)
	model._next_state_id = state.next_state_id
	for event in events:
		if event.kind in [&"cooldown_scheduled", &"cooldown_changed", &"cooldown_ready"]:
			_present_cooldown_event(event)
		elif event.kind == &"piece_stunned" and StringName(event.data.get("reason", &"")) == &"summoning_sickness":
			var stunned_piece := model.find_piece_by_id(String(event.data.get("piece_id", "")))
			if stunned_piece != null:
				stunned_piece.stunned = true
				stunned_piece.stun_timer = int(event.data.get("duration", stunned_piece.stun_timer))
				model.piece_stunned.emit(stunned_piece, stunned_piece.stun_timer)
		elif event.kind == &"piece_recovered":
			var recovered_piece := model.find_piece_by_id(String(event.data.get("piece_id", "")))
			if recovered_piece != null:
				recovered_piece.stunned = false
				recovered_piece.stun_timer = 0
				model.piece_recovered.emit(recovered_piece)
		elif event.kind == &"turn_changed":
			model.current_turn = String(event.data.get("color", model.current_turn))
			model.global_turn_number = int(event.data.get("global_turn_number", model.global_turn_number))
			model.turn_changed.emit(model.current_turn)
		elif event.kind == &"turn_passed":
			if not forced_sequence_started:
				forced_sequence_started = true
				model.forced_pass_in_progress = true
				model.forced_pass_sequence_started.emit()
			model.turn_passed.emit(String(event.data.get("color", "")), int(event.data.get("count", 0)))
			if model.forced_pass_delay_seconds > 0.0 and model.is_inside_tree():
				await model.get_tree().create_timer(model.forced_pass_delay_seconds).timeout
		elif event.kind == &"lunacy_changed":
			var color := String(event.data.get("color", ""))
			if color in ["white", "black"]:
				model.lunacy_by_color[color] = int(event.data.get("value", 0))
				model.socratic_turns_by_color[color] = int(event.data.get("socratic_turns_remaining", 0))
			model.lunacy_changed.emit(
				color,
				int(event.data.get("value", 0)),
				int(event.data.get("socratic_turns_remaining", 0))
			)
	model.current_turn = state.current_turn
	model.fool_captures = state.fool_captures.duplicate()
	model.victory_reason = state.victory_reason
	model.lunacy_by_color = state.lunacy_by_color.duplicate(true)
	model.socratic_turns_by_color = state.socratic_turns_by_color.duplicate(true)
	_sync_all_piece_state()
	if forced_sequence_started:
		model.forced_pass_in_progress = false
		model.forced_pass_sequence_finished.emit()


func _present_cooldown_event(event: ChessCoreEvent) -> void:
	var piece := model.find_piece_by_id(String(event.data.get("piece_id", ""))) as KingPiece
	if piece == null:
		return
	match event.kind:
		&"cooldown_scheduled":
			if piece.cooldown_reset_pending and piece.current_cooldown == 0:
				return
			piece.current_cooldown = 0
			piece.cooldown_reset_pending = true
			piece.cooldown_scheduled.emit(piece)
		&"cooldown_changed":
			piece.current_cooldown = int(event.data.get("value", 0))
			piece.cooldown_reset_pending = false
			piece.cooldown_changed.emit(piece, piece.current_cooldown)
		&"cooldown_ready":
			if not piece.cooldown_reset_pending and piece.current_cooldown == 0:
				return
			piece.current_cooldown = 0
			piece.cooldown_reset_pending = false
			piece.cooldown_ready.emit(piece)


func _sync_all_piece_state() -> void:
	var projected_by_id := {}
	for row in model.board:
		for piece in row:
			if piece is ModelPiece:
				projected_by_id[piece.piece_id] = piece
	for raw_piece in model._owned_pieces.values():
		if is_instance_valid(raw_piece) and not projected_by_id.has(raw_piece.piece_id):
			projected_by_id[raw_piece.piece_id] = raw_piece
	for row in model.board:
		row.fill(null)
	for core_piece in state.pieces:
		var piece: ModelPiece = projected_by_id.get(core_piece.piece_id)
		if piece == null:
			piece = ChessPieceCatalog.create_piece(core_piece.type_id, core_piece.color, core_piece.coordinate)
			if piece == null: continue
			piece.piece_id = core_piece.piece_id
			model.inject_dependencies(piece)
			model.piece_added.emit(piece)
		_sync_piece_from_core(piece, core_piece)
		model.index_live_piece(piece)


func _sync_piece_from_core(piece: ModelPiece, core_piece: ChessCorePiece) -> void:
	if piece == null or core_piece == null: return
	piece.coordinate = core_piece.coordinate
	piece.max_hp = core_piece.max_hp
	piece.current_hp = core_piece.current_hp
	piece.attack_power = core_piece.attack_power
	piece.has_moved = core_piece.has_moved
	piece.stunned = core_piece.stunned
	piece.stun_timer = core_piece.stun_timer
	piece.granted_movement_types.assign(core_piece.granted_movement_types)
	if piece is CheckerPiece: piece.restore_custom_state(core_piece.custom_state)
	if piece is KingPiece:
		var king := piece as KingPiece
		king.current_cooldown = core_piece.current_cooldown
		king.cooldown_reset_pending = core_piece.cooldown_reset_pending
		king.initial_cooldown_turn_pending = core_piece.initial_cooldown_turn_pending
		if king is CannonKing:
			(king as CannonKing).scheduled_arc_cooldown = int(core_piece.custom_state.get("scheduled_arc_cooldown", king.base_cooldown))
		if king is ArcherKing:
			(king as ArcherKing).restore_custom_state(core_piece.custom_state)
		if king is SlimeKing:
			var slime := king as SlimeKing
			var was_engulfing := not slime.engulfed_piece.is_empty()
			slime.restore_custom_state(core_piece.custom_state)
			if was_engulfing != not slime.engulfed_piece.is_empty():
				if slime.cooldown_reset_pending:
					slime.cooldown_scheduled.emit(slime)
				elif slime.current_cooldown > 0:
					slime.cooldown_changed.emit(slime, slime.current_cooldown)
				else:
					slime.cooldown_ready.emit(slime)


func _present_consequences(events: Array[ChessCoreEvent]) -> void:
	var wave_id := ""
	var wave_direction := 0
	var archer_presentation: PieceArrivalContext
	var archer_defender_id := ""
	var turn_changed := false
	for index in range(events.size()):
		var event := events[index]
		if event.kind == &"reaction_queued":
			_present_reaction_queued_event(event)
		elif event.kind == &"automatic_reaction_started":
			var caller := model.find_piece_by_id(event.data.piece_id) as MinotaurKing
			if caller != null:
				await model.announce_ability_started(caller, MinotaurKing.PASSIVE_ABILITY_NAME)
		elif event.kind == &"automatic_reaction_resolved":
			var caller := model.find_piece_by_id(event.data.piece_id) as MinotaurKing
			if caller != null:
				model.ability_effect_resolved.emit(caller, MinotaurKing.PASSIVE_ABILITY_NAME, event.data.affected_coordinates.duplicate())
		elif event.kind == &"reaction_finished":
			_present_reaction_finished(event)
		elif event.kind == &"socratic_action_selected":
			var end := index + 1
			while end < events.size() and events[end].kind != &"socratic_action_selected":
				end += 1
			await _present_one_socratic_action(event, events.slice(index + 1, end))
		elif event.kind == &"turn_changed":
			turn_changed = true
		elif event.kind == &"tile_effect_removed":
			_present_tile_effect_removed(event)
		elif event.kind == &"tile_effect_refreshed" and StringName(event.data.get("type_id", &"")) == &"cursed_mark":
			_present_tile_effect_refreshed(event, state)
		elif event.kind == &"tile_effect_added" and (event.data.type_id == &"archer_arrow" or StringName(event.data.get("spawn_reason", &"")) == &"wraith_projectile_capture"):
			_present_tile_effect_added(event, state)
		elif event.kind == &"archer_arrow_dropped":
			for effect in model.tile_effects:
				if effect.effect_id == event.data.effect_id:
					model.archer_arrow_dropped.emit(effect)
					break
		elif event.kind == &"archer_arrow_collected":
			var collector := model.find_piece_by_id(event.data.collector_id)
			var archer := model.find_piece_by_id(event.data.piece_id) as ArcherKing
			if collector != null and archer != null: model.archer_arrow_collected.emit(collector, archer)
		elif turn_changed and event.kind == &"archer_attack_committed":
			var attacker := model.find_piece_by_id(String(event.data.get("attacker_id", ""))) as ArcherKing
			var defender := model.find_piece_by_id(String(event.data.get("defender_id", "")))
			if attacker != null and defender != null:
				archer_defender_id = defender.piece_id
				archer_presentation = PieceArrivalContext.new([attacker], true, true)
				model.archer_attack_committed.emit(attacker, defender, event.data.get("from", attacker.coordinate), event.data.get("to", defender.coordinate), archer_presentation)
				archer_presentation.close_claims()
				await archer_presentation.wait_for_impact()
		elif event.kind == &"piece_damaged":
			var damaged := model.find_piece_by_id(event.data.piece_id)
			if damaged != null:
				_project_damage(damaged, event, events)
				if archer_presentation != null and damaged.piece_id == archer_defender_id and damaged.current_hp > 0:
					await archer_presentation.wait_for_aftermath()
					archer_presentation = null
				elif not wave_id.is_empty() and damaged.current_hp <= 0 and not damaged.is_king:
					var gate := CompletionGate.new()
					model.wave_knockoff.emit(damaged, wave_direction, gate)
					gate.close()
					await gate.wait_until_released()
		elif event.kind == &"piece_destroyed":
			var destroyed := model.find_piece_by_id(event.data.piece_id)
			if destroyed != null:
				model.destroy_piece(destroyed, true)
			if archer_presentation != null and event.data.piece_id == archer_defender_id:
				await archer_presentation.wait_for_aftermath()
				archer_presentation = null
		elif event.kind == &"wave_started":
			wave_id = event.data.entity_id
			var wave := _model_entity(wave_id)
			wave_direction = -1 if wave != null and wave.owner_color == "white" else 1
		elif event.kind == &"wave_rank":
			var gate := CompletionGate.new()
			model.wave_rank.emit(event.data.row, event.data.file, gate)
			gate.close()
			await gate.wait_until_released()
		elif event.kind == &"wave_pushed":
			var pushed := model.find_piece_by_id(event.data.piece_id)
			if pushed != null: await _present_move(pushed, event.data.from, event.data.to, true)
		elif event.kind == &"arc_mortar_impact":
			var entity := _model_entity(event.data.entity_id)
			if entity != null:
				var gate := CompletionGate.new()
				model.arc_mortar_impact.emit(entity, event.data.get("affected_coordinates", []).duplicate(), gate)
				gate.close()
				await gate.wait_until_released()
		elif event.kind == &"autonomous_entity_moved":
			var entity := _model_entity(String(event.data.get("entity_id", "")))
			if entity != null:
				var from: Vector2i = event.data.get("from", entity.coordinate)
				var to: Vector2i = event.data.get("to", entity.coordinate)
				entity.coordinate = to
				var gate := CompletionGate.new()
				model.autonomous_entity_moved.emit(entity, from, to, gate)
				gate.close()
				await gate.wait_until_released()
		elif event.kind == &"autonomous_entity_removed":
			if event.data.entity_id == wave_id:
				wave_id = ""
			var removed_entity := _model_entity(event.data.entity_id)
			if removed_entity != null:
				await _present_entity_removed(event)


func _model_entity(entity_id: String) -> ChessAutonomousEntityState:
	for entity in model.autonomous_entities:
		if entity.entity_id == entity_id: return entity
	return null


func _present_tile_effect_additions(events: Array[ChessCoreEvent], core_state: ChessCoreState) -> void:
	for event in events:
		if event.kind == &"tile_effect_refreshed" and StringName(event.data.get("spawn_reason", &"")) != &"wraith_projectile_capture":
			_present_tile_effect_refreshed(event, core_state)
		elif event.kind == &"tile_effect_added" and StringName(event.data.get("spawn_reason", &"")) != &"wraith_projectile_capture":
			_present_tile_effect_added(event, core_state)


func _present_tile_effect_added(event: ChessCoreEvent, core_state: ChessCoreState) -> void:
	var effect_id := String(event.data.get("effect_id", ""))
	if model.tile_effects.any(func(effect): return effect.effect_id == effect_id): return
	var core_effect: ChessCoreTileEffect = core_state.effects_by_id.get(effect_id)
	if core_effect == null: return
	var effect := core_effect.to_effect_state()
	model.tile_effects.append(effect)
	model._reserve_state_id(effect.effect_id)
	model.tile_effect_added.emit(effect)


func _present_tile_effect_removed(event: ChessCoreEvent) -> void:
	var effect_id := String(event.data.get("effect_id", ""))
	for effect in model.tile_effects.duplicate():
		if effect.effect_id != effect_id: continue
		model.tile_effects.erase(effect)
		model.tile_effect_removed.emit(effect)
		return


func _present_tile_effect_refreshed(event: ChessCoreEvent, core_state: ChessCoreState) -> void:
	var effect_id := String(event.data.get("effect_id", ""))
	var core_effect: ChessCoreTileEffect = core_state.effects_by_id.get(effect_id)
	if core_effect == null: return
	for effect in model.tile_effects:
		if effect.effect_id != effect_id: continue
		effect.owner_color = core_effect.owner_color
		effect.source_piece_id = core_effect.source_piece_id
		effect.custom_state = core_effect.custom_state.duplicate(true)
		model.tile_effect_refreshed.emit(effect)
		return


func _present_archer_state_events(events: Array[ChessCoreEvent]) -> void:
	for event in events:
		if event.kind != &"archer_state_changed": continue
		var archer := model.find_piece_by_id(String(event.data.get("piece_id", ""))) as ArcherKing
		if archer != null:
			model.archer_state_changed.emit(archer, StringName(event.data.get("state", &"idle")), String(event.data.get("message", "")))


func _present_entity_removed(event: ChessCoreEvent) -> void:
	var entity_id := String(event.data.get("entity_id", ""))
	for entity in model.autonomous_entities.duplicate():
		if entity.entity_id != entity_id: continue
		model.autonomous_entities.erase(entity)
		var gate := CompletionGate.new()
		model.autonomous_entity_removed.emit(entity, StringName(event.data.get("reason", &"")), gate)
		gate.close()
		await gate.wait_until_released()
		return


func _validate_projection(context: String) -> bool:
	var projected := model._capture_projected_position()
	var authoritative := ClassicChessCore.export_position(state)
	if projected == null:
		_record_projection_mismatch("%s: projected position unavailable" % context)
		return false
	if authoritative == null:
		var reason := "authoritative position unavailable"
		if state == null:
			reason = "authoritative state unavailable"
		elif state.pending_choice != null:
			reason = "authoritative state still has pending choice '%s'" % String(state.pending_choice.kind)
		_record_projection_mismatch("%s: %s" % [context, reason])
		return false
	if ChessPositionCodec.to_json(projected, false) != ChessPositionCodec.to_json(authoritative, false):
		_record_projection_mismatch(context)
		return false
	return true
