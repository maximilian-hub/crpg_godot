extends "host.gd"
## Development scene only. The game and its regular CPU nodes stay intact.
const Runtime := preload("runtime.gd")
const EXPERIMENT := 3
const BALANCED := 4
const KINGS := [&"classic_king",&"cannon_king",&"necromancer_king",&"arakne_king",&"quarterly_initiative_king",&"slime_king",&"wraith_king",&"minotaur_king"]
const SIDES := ["white","black"]
const ACCENT := Color("f3c96e")
const WARNING := Color("ffb871")

const Guarded := preload("ordered/guard.gd")

class TestCpu extends Guarded:
	func get_brain_name() -> String:
		return "Experimental Dupre"

var selected := {"white":false,"black":false}
var regular := {}
var workers := {}
var availability := ""
var status: Label
var summary: Label
var last_move := ""
var fallback := false
var choice_side := ""
var choice_label := ""


func _enter_tree() -> void:
	for side in SIDES: next_armies[side] = &"classic_king"
	super._enter_tree()


func _ready() -> void:
	identification = Runtime.new().load_local()
	availability = identification.get("error","")
	selected.black = availability.is_empty()
	regular = {"white":game.white_cpu_player,"black":game.black_cpu_player}
	for side in SIDES:
		var cpu := TestCpu.new()
		cpu.model = model
		cpu.name = side.capitalize()+"Experimental"
		game.add_child(cpu)
		cpu.configure(false,side)
		cpu.thought_changed.connect(_on_ai_thought_changed)
		cpu.thinking_changed.connect(func(_active): _refresh_control_states())
		workers[side] = cpu
	super._ready()
	model.reaction_selection_requested.connect(_on_prompt)
	model.promotion_selection_requested.connect(func(pawn, _options): _track(pawn.color, "Promotion"))
	model.movement_type_selection_requested.connect(func(king, _piece, _options): _track(king.color, "Grant movement"))
	_build_status()
	_refresh_control_states()
	if availability.is_empty() and game.black_cpu_player==workers.black:
		print("DUPRE LAB READY ", identification.release)
	else:
		print("DUPRE LAB DISABLED ", availability)


func _add_army_selectors(parent: Control) -> void:
	var first := parent.get_child_count()
	super._add_army_selectors(parent)
	for i in SIDES.size():
		var picker := parent.get_child(first+i).get_child(1) as OptionButton
		for index in picker.item_count:
			if picker.get_item_metadata(index)==next_armies[SIDES[i]]: picker.select(index)


func _add_brain_selector(parent: Control, label_text: String, color: String) -> void:
	super._add_brain_selector(parent,label_text,color)
	var menu: OptionButton = ai_brain_options[color]
	for id in [EXPERIMENT,BALANCED]:
		var pace := "Maximum" if id == EXPERIMENT else "Balanced"
		menu.add_item("Dupré · " + pace, id)
		var detail := "Use the full search budget." if id == EXPERIMENT else "Stop earlier on expensive positions."
		menu.set_item_tooltip(menu.item_count - 1, detail + " Up to 7 plies and 7 seconds. Opening book off.")
		menu.set_item_disabled(menu.item_count - 1, not availability.is_empty())


func _on_brain_selected(color: String, kind: ChessCpuPlayer.BrainKind) -> void:
	var testing := int(kind) in [EXPERIMENT, BALANCED]
	selected[color] = testing and availability.is_empty()
	if testing: workers[color].balanced = int(kind) == BALANCED
	super._on_brain_selected(color, ChessCpuPlayer.BrainKind.DUPRE if testing else kind)


func _supported() -> bool:
	if not model.fool_captures.is_empty(): return false
	for color in SIDES:
		var king := model.get_king(color)
		if king!=null and king.get_position_type_id() not in KINGS: return false
	return true


func _apply_ai_configuration() -> void:
	# Swap only disabled controllers. The existing sandbox connects its
	# signals once to the regular pair, the preview to the second pair.
	if model.is_settled(): pending_ai.clear()
	var supported := _supported()
	for side in SIDES:
		var previous := game.white_cpu_player if side=="white" else game.black_cpu_player
		var next: ChessCpuPlayer = workers[side] if selected[side] and supported else regular[side]
		if previous==next: continue
		previous.configure(false,side)
		if side=="white": game.white_cpu_player = next
		else: game.black_cpu_player = next
	super._apply_ai_configuration()


func _apply_dupre_limits(color: String) -> void:
	var cpu := game.white_cpu_player if color=="white" else game.black_cpu_player
	# TestCpu sets its fixed limits when creating its brain.
	if not cpu is TestCpu: super._apply_dupre_limits(color)


func _configure_ai(next_mode: ChessCpuPlayer.ExecutionMode) -> void:
	var promotion := model.pending_promotion
	var grant := model.pending_movement_type_grant
	var releasing := next_mode==ChessCpuPlayer.ExecutionMode.DISABLED and ai_mode!=next_mode
	super._configure_ai(next_mode)
	# An already-open CPU prompt predates the new human owner. Present the
	# same pending choice to them without submitting the old CPU's answer.
	if not releasing or replay_mode: return
	if not promotion.is_empty() and is_same(promotion,model.pending_promotion) and ai_sides[promotion.pawn.color]:
		game._on_promotion_selection_requested(promotion.pawn,promotion.options)
	if not grant.is_empty() and is_same(grant,model.pending_movement_type_grant) and ai_sides[grant.king.color]:
		game._on_movement_type_selection_requested(grant.king,grant.target,grant.options)
	if model.has_pending_reaction() and not game_controller.non_move_selection_mode:
		var reaction := model.get_pending_reaction()
		game_controller.initiate_non_move_selection_mode(reaction.calling_piece,reaction.targets)


func _track(side: String, label_text: String) -> void:
	choice_side = side
	choice_label = label_text
	_refresh_control_states()


func _on_authoritative_selection_committed(kind: StringName, option: Variant) -> void:
	if pending_ai.has("native_preview") and ai_mode==ChessCpuPlayer.ExecutionMode.DISABLED:
		pending_ai.native_preview["choice_owner"] = "human"
	super._on_authoritative_selection_committed(kind,option)
	if replay_mode or replay_analysis_running or choice_side.is_empty(): return
	# The model clears the prompt before this signal. Remember the side at
	# request time but identify its controller only when it actually commits.
	var answer := pending_selections.back() as Dictionary
	answer.owner = choice_side
	if game_controller.is_player_controlled(choice_side):
		answer.controller = "human"
	elif workers[choice_side].is_enabled:
		answer.controller = "dupre_experimental"
		answer.pace = "balanced" if workers[choice_side].balanced else "maximum"
	else:
		answer.controller = regular[choice_side].get_brain_name()
	choice_side = ""
	choice_label = ""


func _on_ai_thought_changed(thought) -> void:
	super._on_ai_thought_changed(thought)
	if thought==null or replay_mode or replay_analysis_running: return
	if pending_ai.has("native_preview"):
		var info: Dictionary = pending_ai.native_preview
		pending_ai.brain_id = "dupre_experimental" if info.player=="worker" else "emergency"
		var cpu: TestCpu = workers[thought.color]
		info["work"] = int(cpu.ticket.forecast.get("resolutions",0))
		info["nodes"] = int(cpu.ticket.forecast.get("nodes",0))
		info["verification"] = cpu.ticket.forecast.get("verification","none")
		info["verified_replies"] = int(cpu.ticket.forecast.get("verified_replies",0))
		info["replay_work"] = int(cpu.ticket.forecast.get("replay_work",0))
		pending_ai.performance.thinking_usec = info.elapsed_us
		pending_ai.performance.core_resolution_count = info.work
		pending_ai.performance.backend = "native_preview"
		pending_ai.performance.fallback_used = not info.fallback.is_empty()
		pending_ai.performance.unverified = info.depth==0
	_refresh_control_states()


func _on_primary_action_committed(descriptor: Dictionary) -> void:
	super._on_primary_action_committed(descriptor)
	if replay_mode or replay_analysis_running: return
	var side: String = descriptor.color
	if pending_ai.is_empty(): return
	var cpu := game.white_cpu_player if side=="white" else game.black_cpu_player
	if selected[side] and cpu==regular[side]:
		pending_ai["native_preview"] = identification.merged({"player":"regular","fallback":"unsupported king",
			"depth":0,"stop":"regular","elapsed_us":pending_ai.performance.get("thinking_usec",0)})
	var info: Dictionary = pending_ai.get("native_preview",{})
	fallback = not info.get("fallback","").is_empty()
	var name_text := cpu.get_brain_name()
	if info.get("player")=="worker":
		name_text = "%s · %d ply · %.2f s" % [String(info.pace).capitalize(),info.depth,info.elapsed_us/1000000.0]
	elif info.get("player")=="emergency": name_text = "Emergency move"
	elif info.get("player")=="regular": name_text = "Regular Dupré"
	last_move = "%s · %s" % [side.capitalize(),name_text]
	if fallback: last_move += "\n"+String(info.fallback).replace("_"," ").capitalize()
	elif info.get("verification")=="reply_win":
		last_move += "\n%d replies checked" % info.verified_replies if info.verified_replies!=1 else "\n1 reply checked"
	_refresh_control_states()


func _on_board_rebuilt(board: Array) -> void:
	choice_side = ""
	choice_label = ""
	last_move = ""
	fallback = false
	pending_ai.clear()
	super._on_board_rebuilt(board)


func _build_status() -> void:
	var box := PanelContainer.new()
	box.name = "ExperimentalStatus"
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	$SandboxLayer.add_child(box)
	box.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	box.offset_left = -282
	box.offset_right = -22
	box.offset_top = 18
	var style := StyleBoxFlat.new()
	style.bg_color = Color("100e14fa")
	style.set_corner_radius_all(10)
	style.set_border_width_all(2)
	style.border_color = Color("a67c32")
	style.shadow_color = Color("00000099")
	style.shadow_size = 8
	style.set_content_margin_all(9)
	box.add_theme_stylebox_override("panel",style)
	var column := VBoxContainer.new()
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(column)
	var title := Label.new()
	title.text = "DUPRÉ LAB · MINOTAUR"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size",16)
	title.add_theme_color_override("font_color",ACCENT)
	column.add_child(title)
	status = Label.new()
	summary = Label.new()
	for label in [status,summary]:
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.add_theme_font_size_override("font_size",15)
		column.add_child(label)


func _refresh_control_states() -> void:
	# The CPU cancels on exit, after the UI subtree may have been removed.
	if is_queued_for_deletion() or not is_instance_valid(panel) or not panel.is_inside_tree(): return
	super._refresh_control_states()
	if status==null: return
	var testing := []
	var thinking := ""
	for side in SIDES:
		if selected[side]:
			var menu: OptionButton = ai_brain_options[side]
			menu.select(menu.get_item_index(BALANCED if workers[side].balanced else EXPERIMENT))
			if ai_sides[side]: testing.append(side.capitalize())
		var cpu := game.white_cpu_player if side=="white" else game.black_cpu_player
		if cpu.is_thinking: thinking = side.capitalize()
		var limits: bool = not selected[side] and ai_sides[side] and ai_brains[side]==ChessCpuPlayer.BrainKind.DUPRE
		dupre_controls[side].group.visible = limits
	dupre_settings_panel.visible = dupre_controls.white.group.visible or dupre_controls.black.group.visible
	var warning := false
	var detail := last_move
	if not availability.is_empty():
		status.text = availability
		detail = "Regular brains only"
		warning = true
	elif replay_mode:
		status.text = "Replay"
		detail = ""
	elif testing.is_empty() or ai_mode==ChessCpuPlayer.ExecutionMode.DISABLED:
		status.text = "Test player off"
	elif not _supported():
		status.text = "Unsupported king"
		detail = "Using regular Dupré"
		warning = true
	else:
		var names := []
		for color in SIDES:
			if selected[color] and ai_sides[color]:
				names.append("Balanced" if workers[color].balanced else "Maximum")
		if testing.size() == 2:
			status.text = "Both · %s" % names[0] if names[0] == names[1] else "W %s · B %s" % names
		else:
			status.text = "%s · %s · 7 s max" % [testing[0], names[0]]
		if detail.is_empty(): detail = "Press P to play" if mode==Mode.EDIT else "Opening book off"
	if not thinking.is_empty(): detail = thinking+" is thinking…"
	status.modulate = WARNING if warning else Color.WHITE
	summary.text = detail
	summary.modulate = WARNING if fallback or warning else Color("cad6e3")
	if not replay_mode and not choice_side.is_empty() and game_controller.is_player_controlled(choice_side) and \
			(model.has_pending_reaction() or not model.pending_promotion.is_empty() or not model.pending_movement_type_grant.is_empty()):
		summary.text = "%s · %s" % [choice_side.capitalize(), choice_label]


func _on_prompt(caller: ModelPiece, kind: String, _targets: Array) -> void:
	_track(caller.color, kind.capitalize())
	if ai_mode != ChessCpuPlayer.ExecutionMode.MANUAL or game_controller.is_player_controlled(caller.color): return
	var cpu := game.white_cpu_player if caller.color=="white" else game.black_cpu_player
	# Step only drives the mover. Its own manual loop has first claim on
	# its prompts. Another CPU (including a regular brain) may owe a reply.
	if not cpu.is_enabled or (cpu is TestCpu and cpu.executing!=null): return
	var generation: int = cpu.release_generation if cpu is TestCpu else cpu._schedule_generation
	_respond.call_deferred(cpu, model, model.pending_reaction, model.position_revision, generation, cpu.brain)


func _respond(cpu: ChessCpuPlayer, board: ChessBoardModel, prompt: Dictionary, revision: int,
		generation: int, brain: ChessAiBrain) -> void:
	if not is_inside_tree() or is_queued_for_deletion() or replay_mode or mode!=Mode.PLAY: return
	if not is_instance_valid(cpu) or not cpu.is_inside_tree() or cpu.is_queued_for_deletion() or not cpu.is_enabled or \
			cpu.execution_mode!=ChessCpuPlayer.ExecutionMode.MANUAL or cpu.brain!=brain or \
			not is_instance_valid(board) or board!=model or board!=cpu.model or not board.is_inside_tree() or \
			board.is_queued_for_deletion() or board.battle_over or board.position_revision!=revision or \
			not board.has_pending_reaction() or not is_same(prompt,board.pending_reaction): return
	if cpu is TestCpu:
		if cpu.release_generation!=generation or cpu.executing!=null: return
	elif cpu._schedule_generation!=generation: return
	# A new request, even another placement in the same Split, gets a fresh check.
	await cpu._take_reaction()
