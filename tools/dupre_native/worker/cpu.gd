extends ChessCpuPlayer
## Opt-in preview player. Inherit the real CPU's scheduling, public policy,
## thought creation and authoritative command submission. No default changes.
const Ticket := preload("res://tools/dupre_native/worker/ticket.gd")
var ticket: Ticket
var executing: Ticket
var announced_clear := false


class Preview extends DupreAiBrain:
	func choose_plan(actions: Array[ChessPrimaryAction]) -> ChessAiPlan:
		return await player.ticket.decide(actions)


func _set_brain_instance() -> void:
	if brain_kind!=BrainKind.DUPRE:
		super._set_brain_instance()
		return
	brain = Preview.new(self)
	brain.max_book_moves = 0
	brain.max_reply_leaves = -1
	brain.think_budget_msec = 7000


func _invalidate() -> void:
	if ticket: ticket.cancel()
	if executing: executing.cancel()
	clear_thought()


func _exit_tree() -> void:
	_invalidate()


func cancel_pending_schedule() -> void:
	super.cancel_pending_schedule()
	_invalidate()


func configure_mode(mode: ExecutionMode, color: String) -> void:
	_invalidate()
	super.configure_mode(mode,color)


func set_brain(kind: BrainKind) -> void:
	_invalidate()
	super.set_brain(kind)


func set_random_seed(value: int) -> void:
	_invalidate()
	super.set_random_seed(value)


func _on_board_rebuilt(board: Array) -> void:
	_invalidate()
	super._on_board_rebuilt(board)


func _on_action_cancelled() -> void:
	_invalidate()
	super._on_action_cancelled()


func think():
	if brain_kind!=BrainKind.DUPRE: return await super.think()
	if is_thinking or model==null or executing!=null or not model.is_settled(): return null
	if ticket: ticket.cancel()
	var request := Ticket.new(self)
	ticket = request
	var result = await super.think()
	if result==null or ticket!=request or not request.valid() or result!=last_thought:
		if ticket==request: clear_thought()
		return null
	request.thought = result
	return result


func clear_thought() -> void:
	if announced_clear:
		announced_clear = false
		last_thought = null
		return
	super.clear_thought()


func execute_thought() -> bool:
	if brain_kind!=BrainKind.DUPRE: return await super.execute_thought()
	if not ticket or last_thought==null or last_thought!=ticket.thought or not ticket.valid(): return false
	var request := ticket
	# The base CPU emits thought_changed(null) between its last legality
	# check and model submission. Let listeners run first, then recheck
	# ownership before giving the parent its one reference to consume.
	clear_thought()
	if ticket!=request or last_thought!=null or not request.valid(): return false
	var action := ticket.lookup(ticket.selected)
	if action==null or action.piece.coordinate!=request.thought.piece_coordinate or \
			action.piece.get_position_type_id()!=request.thought.piece_type_id or action.kind!=request.thought.action_kind or \
			action.target!=request.thought.target or action.path!=request.thought.path: return false
	executing = request
	last_thought = request.thought
	announced_clear = true
	var ok := await super.execute_thought()
	announced_clear = false
	if executing==request: executing = null
	return ok


func _on_promotion_selection_requested(pawn: ModelPiece, options: Array[StringName]) -> void:
	if brain_kind!=BrainKind.DUPRE:
		super._on_promotion_selection_requested(pawn,options)
		return
	if not executing or not executing.valid() or pawn.color!=controlled_color: return
	var pick := &"queen"
	var move := executing.selected
	if move.has("promotion"):
		if pawn.piece_id!=move.piece_id or move.target!=[pawn.coordinate.x,pawn.coordinate.y]: return
		pick = StringName(move.promotion)
	if pick in options:
		_answer.call_deferred(executing,model.pending_promotion,pawn,pick,true)


func _on_movement_type_selection_requested(king: QuarterlyInitiativeKing, target: ModelPiece, options: Array[StringName]) -> void:
	if brain_kind!=BrainKind.DUPRE:
		super._on_movement_type_selection_requested(king,target,options)
		return
	if not executing or not executing.valid() or king.color!=controlled_color: return
	var pick = brain.choose_movement_type_grant(model,king,target,options)
	if pick in options:
		_answer.call_deferred(executing,model.pending_movement_type_grant,target,pick,false)


func _answer(request: Ticket, prompt: Dictionary, piece: ModelPiece, pick: StringName, promotion: bool) -> void:
	if request!=executing or not request.valid() or not is_instance_valid(piece) or not model.is_piece_active(piece): return
	var pending := model.pending_promotion if promotion else model.pending_movement_type_grant
	if not is_same(pending,prompt) or prompt.get("pawn" if promotion else "target")!=piece or \
			piece.color!=controlled_color or pick not in prompt.get("options",[]): return
	if promotion: model.submit_promotion_selection(pick)
	else: model.submit_movement_type_grant(pick)
