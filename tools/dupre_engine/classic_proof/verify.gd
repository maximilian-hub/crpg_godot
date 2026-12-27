extends "res://tools/dupre_native/wraith/pursuit/oracle.gd"
## Independent referee for a restricted Classic ending. References are looked
## up in a table of the game's own *completed* states. No native key is read.
const QUIET_LEAF := -1000000
const TYPES := [&"pawn", &"knight", &"bishop", &"rook", &"queen", &"classic_king"]
var tokens: Array
var index: int
var target: String
var win: bool
var full: bool
var complete: Dictionary
var report: Dictionary
var error: String


func reject(reason: String) -> bool:
	error = reason
	return false


func eligible(s: ChessCoreState) -> bool:
	if s.board_size != Vector2i(8,8) or s.board_type != &"default": return false
	if s.battle_over or s.battle_result != "" or s.pending_choice != null: return false
	if not s.reaction_queue.is_empty() or not s.defeated_king_colors.is_empty(): return false
	if not s.fool_captures.is_empty() or not s.resolution_context.is_empty(): return false
	if not s.autonomous_entities.is_empty() or not s.tile_effects.is_empty(): return false
	if s.consecutive_forced_passes != 0 or s.pieces.size() > 12: return false
	if s.socratic_resolution_color != "" or s.victory_reason != "": return false
	for side in ["white","black"]:
		if s.lunacy_by_color[side] != 0 or s.socratic_turns_by_color[side] != 0: return false
	var kings := {}
	var pawns := ""
	for p in s.pieces:
		if p.type_id not in TYPES or p.color not in ["white","black"]: return false
		if p.current_hp != 1 or p.max_hp != 1 or p.attack_power != 1: return false
		if p.stunned or p.stun_timer != 0 or p.current_cooldown != 0: return false
		if p.cooldown_reset_pending or p.initial_cooldown_turn_pending: return false
		if not p.granted_movement_types.is_empty() or not p.custom_state.is_empty(): return false
		if s.occupant(p.coordinate) != p or s.piece_by_id(p.piece_id) != p: return false
		if p.type_id == &"classic_king":
			if not p.has_moved or kings.has(p.color): return false
			kings[p.color] = true
		elif p.type_id == &"pawn":
			if not pawns.is_empty() and pawns != p.color: return false
			pawns = p.color
	return kings.size() == 2


func position_key(s: ChessCoreState, left: int) -> PackedByteArray:
	# Every omitted field is fixed by eligible() or constant for this root.
	# No pair of enemy pawns exists, so last_move cannot grant en passant.
	var fields := [left, s.current_turn, s.global_turn_number, s.next_state_id,
			s.next_reaction_sequence, s.active_ability_cooldowns_disabled]
	for p in s.pieces:
		fields.append_array([p.piece_id, p.type_id, p.color, p.coordinate, p.has_moved])
	return var_to_bytes(fields)


func check_step(s: ChessCoreState, step: ChessCoreStepResult) -> bool:
	if step.status not in [OK_STEP,PENDING]: return reject("invalid transition")
	if (step.status == PENDING) != (step.state.pending_choice != null): return reject("unsettled")
	if s.random_states != step.state.random_states: return reject("random action")
	return true


func confirm_leaf(s: ChessCoreState, options: Array) -> bool:
	# In the accepted state space victory requires a hit on the opposing
	# king. The only possible prompt promotes the pawn after contact.
	for a: ChessCoreAction in options:
		if a.kind != ChessCoreAction.Kind.MOVE or a.path.size() != 1 or a.target != a.path[0]:
			return reject("unexpected route")
		if a.color != s.current_turn: return reject("wrong color")
		var victim := s.occupant(a.target)
		if victim != null and victim.is_king(): return reject("available king capture")
		report.routes += 1
		# Settle every possible promotion even when contact is impossible.
		var pawn := s.piece_by_id(a.piece_id).type_id == &"pawn"
		if full or (pawn and a.target.x in [0,7]):
			var step := ClassicChessCore.resolve_action(s,a,false)
			report.extra += 1
			if not check_step(s,step): return false
			var after := step.state
			if after.pending_choice == null:
				if after.battle_result == target: return reject("unexpected win")
			else:
				if after.pending_choice.kind != &"promotion" or after.pending_choice.options.is_empty():
					return reject("unexpected prompt")
				for answer in after.pending_choice.options:
					var result := ClassicChessCore.resolve_choice(after,answer,false)
					report.extra += 1
					if not check_step(after,result): return false
					if result.status != OK_STEP or result.state.battle_result == target:
						return reject("unexpected result on promotion")
	report.safe += 1
	return true


func visit(s: ChessCoreState, left: int, ply: int) -> bool:
	var primary := s.pending_choice == null
	if primary and (s.battle_over or left == 0):
		if s.battle_over and s.battle_result not in ["white","black","draw"]: return reject("bad result")
		if (s.battle_result == target) != win: return reject("false terminal")
		report.leaves += 1
		return true
	if index >= tokens.size(): return reject("missing branch")
	if ply > 64: return reject("too many commands")
	var raw = tokens[index]
	index += 1
	if typeof(raw) not in [TYPE_INT,TYPE_FLOAT] or raw != int(raw): return reject("bad token")
	var value := int(raw)
	var state_key := PackedByteArray()
	if primary:
		if not eligible(s): return reject("out of scope")
		if left >= 2: state_key = position_key(s,left)
	if value == 0:
		if state_key.is_empty() or not complete.has(state_key): return reject("unproved reference")
		report.references += 1
		return true
	var owner := s.current_turn
	var options: Array
	if primary:
		options = ClassicChessCore.legal_actions(s,owner)
	else:
		if s.pending_choice.kind != &"promotion": return reject("unexpected choice")
		var piece := s.piece_by_id(s.pending_choice.piece_id)
		if piece == null: return reject("missing owner")
		owner = piece.color
		options = s.pending_choice.options
	if options.is_empty() or owner not in ["white","black"]: return reject("missing actions")
	if value == QUIET_LEAF:
		if win or not primary or left != 1 or owner != target: return reject("invalid final test")
		return confirm_leaf(s, options)
	var pick := (owner == target) == win
	if pick:
		if value < 1 or value > options.size(): return reject("bad selection")
	elif value != -options.size():
		return reject("missing alternatives")
	for i in range(value-1 if pick else 0, value if pick else options.size()):
		var step: ChessCoreStepResult
		if primary:
			var a: ChessCoreAction = options[i]
			if a.color != owner: return reject("wrong actor")
			if ply == 0: report.roots.append(plain(Desc.descriptor(a)))
			step = ClassicChessCore.resolve_action(s,a,false)
			report.actions += 1
		else:
			step = ClassicChessCore.resolve_choice(s,options[i],false)
			report.prompts += 1
		if not check_step(s,step): return false
		if not visit(step.state,left-int(primary),ply+1): return false
	if not state_key.is_empty(): complete[state_key] = true
	return true


func _grade(item: Dictionary) -> Dictionary:
	var s := _decode(item.position)
	if s == null: return {}
	var before := immutable(s)
	index = 0
	error = ""
	complete = {}
	report = {"actions":0,"prompts":0,"roots":[],"leaves":0,"references":0,
			"safe":0,"routes":0,"extra":0}
	tokens = item.tokens
	full = item.full
	target = item.side
	win = item.win
	var left := int(item.depth)
	if left < 0 or left > 24 or left != item.depth or target not in ["white","black"] or typeof(item.win) != TYPE_BOOL:
		error = "bad claim"
	elif not eligible(s):
		error = "invalid root"
	elif visit(s,left,0) and index != tokens.size():
		error = "unused continuation"
	if not _require(immutable(s) == before, "changed input"): return {}
	var result := {"id":label, "error":error}
	if error.is_empty():
		report.distinct = complete.size()
		result.summary = report
	complete = {}
	return result
