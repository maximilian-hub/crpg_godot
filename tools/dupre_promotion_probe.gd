extends "res://tools/dupre_pair_probe.gd"
## Offline only. A primary pawn move can have four possible continuations.
## The prompt costs work but never consumes a second primary decision.

const WinProbe := preload("res://tools/dupre_win_probe.gd")

class PromotionLadder extends WinProbe.WinLadder:
	var prompts := 0
	var choices := 0
	var policy_choices := 0
	var pruned := 0
	var reverse_options := false

	func _init() -> void:
		verify_immediate = false
		promotion_search = explore

	func choose(s: ChessCoreState, option) -> ChessCoreStepResult:
		if expired(): return null
		if work_limit>=0 and resolutions>=work_limit:
			stop = "work"
			return null
		resolutions += 1
		choices += 1
		var step := ClassicChessCore.resolve_choice(s,option,false)
		if after_step.is_valid(): after_step.call(self,step)
		return step

	# Any further reactions retain the existing public policy. They remain
	# conditional assumptions and are not new strategic decisions here.
	func settle(step: ChessCoreStepResult) -> ChessCoreState:
		while step!=null and step.status==ChessCoreStepResult.Status.PENDING_CHOICE:
			var c := step.choice
			var owner := step.state.piece_by_id(c.piece_id)
			var option = B.policy_option(step.state,c)
			if owner==null or option==null:
				stop = "invalid_resolution"
				return null
			assumptions.choice(c.kind,owner.color,c.options.size())
			var before := choices
			step = choose(step.state,option)
			policy_choices += choices-before
		if step==null: return null
		if step.status!=ChessCoreStepResult.Status.COMPLETED:
			stop = "invalid_resolution"
			return null
		return step.state

	func explore(s: ChessCoreState, step: ChessCoreStepResult, a: Dictionary, left: int,
			alpha: float, beta: float, ply: int, first: String) -> Dictionary:
		var c := step.choice
		var pawn := step.state.piece_by_id(a.piece_id)
		var direct: bool = c.kind==&"promotion" and c.piece_id==a.piece_id and pawn!=null and pawn.color==s.current_turn
		var options := [null]
		if direct:
			prompts += 1
			options.assign(c.options)
			if reverse_options: options.reverse()
		var maximize := s.current_turn==perspective
		var best := {}
		for i in options.size():
			var primary := wire(a)
			var next := step
			if direct:
				primary["promotion"] = String(options[i])
				next = choose(step.state,options[i])
			var settled := settle(next)
			if settled==null: return {}
			assumptions.observe_streams(s.random_states,settled.random_states)
			# A reply refutes only the particular piece we promoted to.
			if ply==1 and not maximize and settled.battle_over and settled.battle_result==s.current_turn and settled.random_states==initial_streams:
				if not veto.has(first): witnesses.append({"root":JSON.parse_string(first),"reply":primary})
				veto[first] = true
			if expired(): return {}
			var key := JSON.stringify(primary) if ply==0 else first
			var child := visit(settled,left-1,alpha,beta,ply+1,key,false)
			if child.is_empty() or expired(): return {}
			if best.is_empty() or (child.value>best.value if maximize else child.value<best.value):
				best = child
				best["primary"] = primary
			if maximize: alpha = maxf(alpha,best.value)
			else: beta = minf(beta,best.value)
			if alpha>=beta:
				pruned += options.size()-i-1
				break
		return best

	func run(s: ChessCoreState) -> Dictionary:
		var result := super.run(s)
		result["promotion_work"] = {"prompts":prompts,"choices":choices,"pruned":pruned}
		if charge_all_choices: result["policy_choices"] = policy_choices
		return result


class PromotionCpu extends ChessCpuPlayer:
	# Limit the choice to one execution of one thought. The base player clears
	# the thought immediately before submitting the matching legal action.
	var planned := {}
	var planned_for: ChessAiThought
	var intent := {}
	var executing_brain: ChessAiBrain
	var revision := -1
	var generation := -1

	func think():
		var thought = await super.think()
		if thought!=null and thought==last_thought and brain is Challenger:
			var selected: Dictionary = brain.measurement.line[0]
			if selected.has("promotion"):
				planned = selected.duplicate(true)
				planned_for = thought
		return thought

	func clear_thought() -> void:
		planned = {}
		planned_for = null
		super.clear_thought()

	func cancel_pending_schedule() -> void:
		super.cancel_pending_schedule()
		clear_thought()
		intent = {}

	func _on_action_cancelled() -> void:
		intent = {}
		clear_thought()
		super._on_action_cancelled()

	func execute_thought() -> bool:
		if not planned.is_empty():
			if last_thought==null or last_thought!=planned_for or not is_enabled or \
					brain_kind!=BrainKind.DUPRE or last_thought.brain_id!=&"dupre" or model==null or \
					last_thought.model_revision!=model.position_revision or last_thought.color!=controlled_color:
				return false
			var piece := model.find_piece_by_id(planned.piece_id)
			if piece==null or piece.type!="pawn" or piece.color!=controlled_color or \
					piece.coordinate!=last_thought.piece_coordinate or last_thought.action_kind!=ChessPrimaryAction.Kind.MOVE:
				return false
			var move := ChessPrimaryAction.new(last_thought.action_kind,piece,last_thought.target,last_thought.path)
			if not Audit.matches(planned,ChessActionCodec.describe(move)): return false
			intent = planned
			executing_brain = brain
			revision = model.position_revision
			generation = _schedule_generation
		var accepted := await super.execute_thought()
		intent = {}
		executing_brain = null
		return accepted

	func applicable(pawn: ModelPiece, options: Array) -> bool:
		return not intent.is_empty() and brain==executing_brain and brain_kind==BrainKind.DUPRE and \
			model.position_revision==revision and generation==_schedule_generation and \
			model.is_piece_active(pawn) and pawn.color==controlled_color and pawn.piece_id==intent.piece_id and \
			[pawn.coordinate.x,pawn.coordinate.y]==intent.target and StringName(intent.promotion) in options

	func _on_promotion_selection_requested(pawn: ModelPiece, options: Array[StringName]) -> void:
		if not applicable(pawn,options):
			super._on_promotion_selection_requested(pawn,options)
			return
		call_deferred("_play_promotion",pawn,model.pending_promotion)

	func _play_promotion(pawn: ModelPiece, prompt: Dictionary) -> void:
		if model==null or not is_same(model.pending_promotion,prompt) or prompt.get("pawn")!=pawn: return
		if not is_instance_valid(pawn) or execution_mode==ExecutionMode.DISABLED or pawn.color!=controlled_color: return
		var option := StringName(intent.promotion) if applicable(pawn,prompt.options) else &"queen"
		intent = {}
		if option in prompt.options: model.submit_promotion_selection(option)


var enabled := false


func _new_cpu() -> ChessCpuPlayer:
	return PromotionCpu.new() if enabled else super._new_cpu()


func _new_search() -> PromotionLadder:
	var engine := PromotionLadder.new()
	engine.depth_limit = depth
	engine.replay = replay
	return engine


func _cpu(model: ChessBoardModel, side: String) -> ChessCpuPlayer:
	var cpu := super._cpu(model,side)
	if enabled and side==model.current_turn:
		active.engine_factory = _new_search
	return cpu


func _play(item: Dictionary) -> Dictionary:
	if not _require(item.arm in ["plain","choices"] and not item.staged,"unknown promotion arm"): return {}
	enabled = item.arm=="choices"
	return await super._play(item)
