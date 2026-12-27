extends RefCounted
## Main thread only. Hold references for identity checks, never for the worker.
## One ticket spans the decision, optional manual delay and its own prompt.
const PROBE := &"DupreWorkerProbe"
const HANDOFF_US := 125000
const BALANCED_WORK := 1500000
const MAX_DEPTH := 7

signal finished(response: String)
var board: ChessBoardModel
var owner: ChessCpuPlayer
var brain: DupreAiBrain
var generation: int
var revision: int
var mode: int
var side: String
var rng_state: int
var began := Time.get_ticks_usec()
var deadline: int
var balanced: bool
var token := ""
var calls := 0
var sent := 0
var cancelled := false
var selected := {}
var thought: ChessAiThought
var forecast := {}
var snapshot: ChessCoreState
var position := {}
var actual := ""
var reason := ""


func _init(cpu: ChessCpuPlayer) -> void:
	owner = cpu
	board = cpu.model
	brain = cpu.brain
	generation = cpu._schedule_generation
	revision = board.position_revision
	mode = cpu.execution_mode
	side = cpu.controlled_color
	balanced = cpu.balanced
	rng_state = cpu.rng.state
	deadline = began + clampi(brain.think_budget_msec,0,7000)*1000


func valid() -> bool:
	return not cancelled and is_instance_valid(owner) and owner.is_inside_tree() and \
		not owner.is_queued_for_deletion() and is_instance_valid(board) and board.is_inside_tree() and \
		not board.is_queued_for_deletion() and owner.model==board and owner.brain==brain and \
		owner.brain_kind==ChessCpuPlayer.BrainKind.DUPRE and owner.is_enabled and owner.execution_mode==mode and \
		owner._schedule_generation==generation and owner.balanced==balanced and owner.controlled_color==side and owner.rng.state==rng_state and \
		board.position_revision==revision and not board.battle_over and board.current_turn==side


static func command(message: String) -> String:
	if not ClassDB.class_exists(PROBE): return "missing"
	return ClassDB.class_call_static(PROBE,&"command",message)


func _finish(response: String) -> void:
	var tree := owner.get_tree()
	if tree.process_frame.is_connected(_poll): tree.process_frame.disconnect(_poll)
	token = ""
	finished.emit(response)


func cancel() -> void:
	cancelled = true
	if token.is_empty(): return
	command("cancel "+token)
	_finish("cancelled")


func _poll() -> void:
	if not valid() or not board.is_settled():
		cancel()
		return
	if Time.get_ticks_usec() >= deadline-10000:
		command("cancel "+token)
		_finish("deadline")
		return
	var response := command("take "+token)
	if response not in ["pending","searching"]: _finish(response)


func _request() -> String:
	var body := JSON.stringify(position)
	var remaining := floori((deadline-Time.get_ticks_usec()-HANDOFF_US)/1000.0)
	if remaining<=0: return "deadline"
	var payload := '{"position":%s,"depth":%d,"target":%d,"work":%d,"ms":%d,"witness":true}' % [
		body,MAX_DEPTH,BALANCED_WORK if balanced else 0,brain.max_reply_leaves,remaining]
	calls += 1
	sent = Time.get_ticks_usec()
	var reply := command("start "+payload)
	if not reply.is_valid_int(): return reply
	token = reply
	owner.get_tree().process_frame.connect(_poll)
	return await finished


# JSON numbers come back as floats. Compare individual components without
# rounding or converting malformed coordinates into legal ones.
static func _square(value, square: Vector2i) -> bool:
	return value is Array and value.size()==2 and value[0]==square.x and value[1]==square.y


static func _path(value, path: Array) -> bool:
	if not value is Array or value.size()!=path.size(): return false
	for i in path.size():
		if not _square(value[i],path[i]): return false
	return true


# A current, unambiguous legal command, including every intermediate landing.
# Only exact duplicates from movement grants can share a representative.
func lookup(move: Dictionary) -> ChessPrimaryAction:
	if not valid() or not board.is_settled() or move.get("color",side)!=side: return null
	var found: ChessPrimaryAction
	for action in board.get_legal_primary_actions(side):
		if action.piece.color!=side or action.piece.piece_id!=move.get("piece_id") or action.kind!=move.get("kind") or \
				not _square(move.get("from"),action.piece.coordinate) or not _square(move.get("target"),action.target) or \
				not _path(move.get("path"),action.path):
			continue
		if found!=null and (found.piece!=action.piece or action.kind!=ChessPrimaryAction.Kind.MOVE or \
				action.piece.granted_movement_types.is_empty()): return null
		found = action
	if found!=null and move.has("promotion") and (found.piece.type!="pawn" or \
			found.kind!=ChessPrimaryAction.Kind.MOVE or found.target.x!=(0 if side=="white" else 7) or \
			move.promotion not in ["queen","rook","bishop","knight"]): return null
	return found


static func _adjacent(a: Vector2i, b: Vector2i) -> bool:
	var d := (a-b).abs()
	return maxi(d.x,d.y)<=1


func _retreat(actions: Array[ChessPrimaryAction]) -> ChessPrimaryAction:
	# If the worker cannot even start, don't stay next to a Minotaur
	# that can hit us or retaliate. Never mutate or resolve the snapshot.
	if not snapshot: return null
	var king: ChessCorePiece
	var rival: ChessCorePiece
	for piece in snapshot.pieces:
		if piece.color==side:
			if piece.is_king(): king = piece
		elif piece.type_id==&"minotaur_king" and not piece.stunned:
			rival = piece
	if not king or not rival or not _adjacent(king.coordinate,rival.coordinate): return null
	# A healthier Minotaur can win a Rage exchange by staying put.
	if king.current_hp>1 and (king.type_id!=&"minotaur_king" or king.current_hp>rival.current_hp):
		return null
	var projected := snapshot.occupancy.duplicate()
	projected.erase(king.coordinate)
	var danger := []
	for entity in snapshot.autonomous_entities:
		if entity.type_id==&"arc_mortar" and entity.owner_color==rival.color and \
				int(entity.custom_state.get("landing_turn",0))<=snapshot.global_turn_number+int(side=="black"):
			danger.append_array(CannonCoreRules.area(entity.coordinate))
	for action in actions:
		if action.kind!=ChessPrimaryAction.Kind.MOVE or action.piece.piece_id!=king.piece_id or \
				action.target in danger or projected.has(action.target) or _adjacent(action.target,rival.coordinate) or \
				not _adjacent(king.coordinate,action.target): continue
		var clear := true
		for enemy in snapshot.pieces:
			if enemy.color!=side and ClassicChessCore.directly_attacks_in_occupancy(
					enemy,enemy.coordinate,action.target,projected):
				clear = false
				break
		if clear: return action
	return null


func _reserve(actions: Array[ChessPrimaryAction]) -> Dictionary:
	# This is a legal emergency action, with no tactical safety claim.
	var pick := actions[0]
	for action in actions:
		if owner._is_immediate_win(action):
			return ChessActionCodec.describe(action)
		if pick.kind!=ChessPrimaryAction.Kind.MOVE and action.kind==ChessPrimaryAction.Kind.MOVE:
			pick = action
	var retreat := _retreat(actions)
	return ChessActionCodec.describe(retreat if retreat else pick)


func decide(actions: Array[ChessPrimaryAction]) -> ChessAiPlan:
	if not valid() or not board.is_settled() or actions.is_empty(): return null
	brain._begin_profile(actions.size())
	brain._begin_book_profile()
	var public_root := brain._search_position()
	var imported := ClassicChessCore.import_position(public_root)
	if imported.ok and public_root.fool_captures.is_empty(): snapshot = imported.state
	var reserve := _reserve(actions)
	var start := Time.get_ticks_usec()
	var response := "unsupported"
	sent = start
	if snapshot:
		position = ChessPositionCodec.to_dictionary(ClassicChessCore.export_position(snapshot))
		# Saves sort entity IDs. Resolve simultaneous impacts in core order
		# on the private worker copy, even across entity_999 / entity_1000.
		if snapshot.autonomous_entities.size() > 1:
			var by_id := {}
			for entity in position.autonomous_entities:
				by_id[entity.id] = entity
			position.autonomous_entities.clear()
			for entity in snapshot.autonomous_entities:
				position.autonomous_entities.append(by_id[entity.entity_id])
		response = await _request()
	var received := Time.get_ticks_usec()
	if not valid() or not board.is_settled() or response in ["cancelled","stale"]: return null
	if response.begins_with("{"):
		var decoded = JSON.parse_string(response)
		if not decoded is Dictionary: return null
		forecast = decoded
		response = forecast.get("status","")
	if response in ["unsupported","deadline","missing","busy","unavailable","closed"]:
		reason = response
		actual = "emergency"
		selected = reserve
	elif response in ["completed","last_completed","partial_comparison","unverified_fallback","all_refuted"]:
		if forecast.get("line",[]).is_empty(): return null
		actual = "worker"
		if response in ["unverified_fallback","all_refuted"]: reason = response
		selected = forecast.line[0].duplicate(true)
		for it in forecast.iterations: it.elapsed_us += sent-start
		forecast["prepare_us"] = sent-start
		forecast["call_us"] = received-sent
		forecast["return_us"] = Time.get_ticks_usec()-received
		forecast["elapsed_us"] = forecast.prepare_us+forecast.call_us+forecast.return_us
		forecast["setup_us"] = start-began
		forecast["legal"] = actions.size()
	else:
		return null
	var action := lookup(selected)
	if action==null: return null
	selected = ChessActionCodec.describe(action).merged(selected)
	brain.last_profile["selected_status"] = response
	brain.last_profile["simulation_backend"] = &"core"
	brain.last_profile["native_preview"] = {"player":actual,"fallback":reason,
		"pace":"balanced" if balanced else "maximum","depth_cap":MAX_DEPTH,"target":BALANCED_WORK if balanced else 0,
		"depth":int(forecast.get("depth",0)),"stop":forecast.get("stop",""),"elapsed_us":Time.get_ticks_usec()-began}
	var plan := ChessAiPlan.new(action)
	plan.brain_id = &"dupre" if actual=="worker" else &"emergency"
	if forecast.get("value")!=null: plan.score = forecast.value
	plan.analyzed_leaf_count = int(forecast.get("leaves",0))
	plan.search_profile = brain.get_last_profile()
	return plan
