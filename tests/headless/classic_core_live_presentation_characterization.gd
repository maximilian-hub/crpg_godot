extends Node

const GAME_SCENE := preload("res://scenes/chess_game.tscn")
var failures: Array[String] = []
var checks := 0
var game: ChessGame
var model: ChessBoardModel
var adapter: ChessPresentationAdapter


func _ready() -> void:
	game = GAME_SCENE.instantiate()
	game.control_mode = ChessGame.ControlMode.PLAYER_VS_PLAYER
	game.play_opening_presentation = false
	game.apply_initial_piece_placement_variation = false
	add_child(game)
	await get_tree().process_frame
	model = game.model
	adapter = game.get_node("ChessPresentationAdapter")
	adapter.presentation_policy.speed = ChessPresentationPolicy.Speed.INSTANT
	await _test_move_and_capture()
	await _test_last_move_highlights()
	await _test_castle()
	await _test_promotion()
	await _test_arakne_presentation()
	await _test_necromancer_presentation()
	await _test_blocked_raise_dead()
	await _test_king_capture_reaction_sound()
	await _test_volley_reaction_sounds()
	await _test_wraith_projectile_capture_presentation()
	await _test_archer_presentation()
	await _test_minotaur_presentation()
	await _test_wall_charge_arrival()
	await _test_quarterly_presentation()
	await _test_slime_presentation()
	if failures.is_empty():
		print("CLASSIC CORE LIVE PRESENTATION: PASS (", checks, " checks)")
		get_tree().quit(0)
		return
	printerr("CLASSIC CORE LIVE PRESENTATION: FAIL")
	for failure in failures: printerr(" - ", failure)
	get_tree().quit(1)


func _test_move_and_capture() -> void:
	_load([ClassicKing.new("white", Vector2i(7, 7)), ClassicKing.new("black", Vector2i(0, 7)), Rook.new("white", Vector2i(4, 4)), Pawn.new("black", Vector2i(4, 1))])
	var rook := model.board[4][4] as ModelPiece
	var victim := model.board[4][1] as ModelPiece
	_expect(await model.submit_move(rook, Vector2i(4, 2)), "presented core quiet move completes")
	_expect(is_instance_valid(adapter.get_piece_view(rook)) and model.board[4][2] == rook, "quiet presentation retains mover view identity")
	_expect(await model.submit_move(model.board[0][7], Vector2i(0, 6)), "opponent replies before the rook captures")
	var victim_view := adapter.get_piece_view(victim) as Node2D
	var hand := adapter.view.get_hand_rig_for_color("white")
	var stages: Array[StringName] = []
	var observe_exit := func(stage: StringName):
		if stage == &"exit" and is_instance_valid(victim_view) and victim_view.is_visible_in_tree() and victim_view.get_parent() == hand.get_node("CapturedPiecePivot"):
			stages.append(stage)
	hand.capture_stage_changed.connect(observe_exit)
	model.piece_destroyed.connect(func(piece):
		if piece == victim: stages.append(&"destroyed")
	, CONNECT_ONE_SHOT)
	hand.move_animation_finished.connect(func(): stages.append(&"finished"), CONNECT_ONE_SHOT)
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.FAST)
	_expect(await model.submit_move(rook, Vector2i(4, 1)), "presented core capture completes")
	hand.capture_stage_changed.disconnect(observe_exit)
	_expect(stages == [&"destroyed", &"exit", &"finished"], "capture removes the defender at pickup and carries its visible view through withdrawal")
	_expect(model.board[4][1] == rook and not adapter.piece_views.has(victim), "capture presentation removes defender mapping")
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.INSTANT)


func _test_last_move_highlights() -> void:
	game.controller.configure_player_controlled_colors(["white"])
	_load([ClassicKing.new("white", Vector2i(7, 7)), ClassicKing.new("black", Vector2i(0, 7)), Rook.new("black", Vector2i(2, 3)), Pawn.new("white", Vector2i(5, 3))])
	var opening := model.capture_position()
	_expect(await model.submit_move(model.board[7][7], Vector2i(7, 6)) and _marked_squares().is_empty(), "a human move leaves no last-move highlights")
	_expect(await model.submit_move(model.board[2][3], Vector2i(5, 3)), "Black AI capture completes")
	var endpoints := [Vector2i(2, 3), Vector2i(5, 3)]
	_expect(_marked_squares() == endpoints, "Black AI capture marks both endpoints")
	var after_capture := model.capture_position()
	adapter.view.highlight_squares(endpoints)
	adapter.view.preview_area([endpoints[1]])
	adapter.view.clear_area_preview()
	adapter.view.clear_highlights()
	adapter.view.set_viewing_color("black")
	_expect(_marked_squares() == endpoints, "overlays and reversing the board preserve the marked model squares")
	for square: SquareView in adapter.view.get_node("Squares").get_children():
		if square.coordinate in endpoints:
			var circle := square.get_node("LastMoveHighlight") as Polygon2D
			_expect(circle.polygon == adapter.view.projection.get_cell_polygon(square.coordinate), "circle uses its square's reprojected corners")
	adapter.view.set_viewing_color("white")
	_expect(await model.submit_move(model.board[7][6], Vector2i(7, 7)) and _marked_squares().is_empty(), "committing a human reply clears the previous AI move")
	model.load_position(after_capture)
	_expect(_marked_squares() == endpoints, "restoring a position restores its opponent move")
	game.controller.configure_player_controlled_colors([])
	_expect(_marked_squares().is_empty(), "AI versus AI hides the last-move highlights")
	game.controller.configure_player_controlled_colors(["white", "black"])
	_expect(await model.submit_move(model.board[7][6], Vector2i(7, 7)) and _marked_squares().is_empty(), "human versus human leaves no last-move highlights")
	game.controller.configure_player_controlled_colors(["black"])
	_expect(_marked_squares().is_empty(), "assigning an AI side never relabels a previous human move")
	game.controller.configure_player_controlled_colors(["white"])
	model.load_position(opening)
	_expect(_marked_squares().is_empty(), "restoring the opening clears both highlights")
	game.controller.configure_player_controlled_colors(["white", "black"])


func _marked_squares() -> Array[Vector2i]:
	var marked: Array[Vector2i] = []
	for square: SquareView in adapter.view.get_node("Squares").get_children():
		if square.get_node("LastMoveHighlight").visible:
			marked.append(square.coordinate)
	return marked


func _test_castle() -> void:
	game.controller.configure_player_controlled_colors(["black"])
	_load([ClassicKing.new("white", Vector2i(7, 4)), Rook.new("white", Vector2i(7, 7)), ClassicKing.new("black", Vector2i(0, 7))])
	var king := model.board[7][4] as ModelPiece
	var rook := model.board[7][7] as ModelPiece
	_expect(await model.submit_move(king, Vector2i(7, 6)), "presented core castle completes")
	_expect(model.board[7][6] == king and model.board[7][5] == rook and is_instance_valid(adapter.get_piece_view(king)) and is_instance_valid(adapter.get_piece_view(rook)), "castling presentation preserves both visual identities")
	_expect(_marked_squares() == [Vector2i(7, 4), Vector2i(7, 6)], "castling highlights only the king's origin and landing")
	game.controller.configure_player_controlled_colors(["white", "black"])


func _test_promotion() -> void:
	_load([ClassicKing.new("white", Vector2i(7, 7)), ClassicKing.new("black", Vector2i(0, 7)), Pawn.new("white", Vector2i(1, 0))])
	var pawn := model.board[1][0] as ModelPiece
	var hand := adapter.view.get_hand_rig_for_color("white")
	var releases: Array[String] = []
	var on_release := func(piece_view): releases.append(piece_view.model.type)
	hand.piece_released.connect(on_release)
	model.turn_changed.connect(func(color): releases.append(color), CONNECT_ONE_SHOT)
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.FAST)
	model.promotion_selection_requested.connect(func(_piece, _options): model.call_deferred("submit_promotion_selection", &"knight"), CONNECT_ONE_SHOT)
	_expect(await model.submit_move(pawn, Vector2i(0, 0)), "presented core promotion completes")
	hand.piece_released.disconnect(on_release)
	_expect(releases == ["pawn", "knight", "black"], "promotion releases the pawn and replacement before handing over the turn")
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.INSTANT)
	var promoted := model.board[0][0] as ModelPiece
	_expect(promoted is Knight and is_instance_valid(adapter.get_piece_view(promoted)) and not adapter.piece_views.has(pawn), "promotion presentation replaces the visual mapping")


func _test_arakne_presentation() -> void:
	game.controller.configure_player_controlled_colors(["black"])
	var source := ArakneKing.new("white", Vector2i(4, 4)); source.set_cooldown(0); source.initial_cooldown_turn_pending = false
	_load([source, ClassicKing.new("black", Vector2i(0, 7))])
	var arakne := model.board[4][4] as ArakneKing
	var view := adapter.get_piece_view(arakne)
	_expect(await model.submit_move_path(arakne, [Vector2i(4, 5), Vector2i(3, 6)]), "presented core Skitter completes")
	_expect(model.board[3][6] == arakne and adapter.get_piece_view(arakne) == view, "Skitter preserves Arakne's visual identity across both landings")
	_expect(_marked_squares() == [Vector2i(3, 6), Vector2i(4, 4)], "Skitter highlights its original square and final landing")
	game.controller.configure_player_controlled_colors(["white", "black"])

	source = ArakneKing.new("white", Vector2i(4, 4)); source.set_cooldown(0); source.initial_cooldown_turn_pending = false
	var target := Rook.new("black", Vector2i(4, 5)); target.max_hp = 2; target.current_hp = 2
	_load([source, ClassicKing.new("black", Vector2i(0, 7)), target])
	arakne = model.board[4][4] as ArakneKing
	var live_target := model.board[4][5] as ModelPiece
	_expect(await model.submit_active_ability(arakne, live_target.coordinate), "presented core Spike Burst completes")
	_expect(live_target.current_hp == 1 and is_instance_valid(adapter.get_piece_view(live_target)) and arakne.cooldown_reset_pending, "Spike Burst preserves its target view, damage, and scheduled cooldown presentation")

	source = ArakneKing.new("white", Vector2i(4, 4)); source.set_cooldown(0); source.initial_cooldown_turn_pending = false
	_load([source, NecromancerKing.new("black", Vector2i(0, 7)), Bishop.new("black", Vector2i(4, 5))])
	arakne = model.board[4][4] as ArakneKing
	live_target = model.board[4][5] as ModelPiece
	var clack := {"reaction_playing": false}
	var watch_director := func(node: Node):
		if node is ChessSpecialMoveDirector:
			node.final_impact_sound_selected.connect(func(cue: StringName):
				clack.reaction_playing = cue == &"capture_clack" and adapter.reaction_sound_scheduled and adapter.reaction_sound_player.playing
			, CONNECT_ONE_SHOT)
	adapter.view.child_entered_tree.connect(watch_director)
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.FAST)
	_expect(await model.submit_active_ability(arakne, live_target.coordinate), "presented lethal Spike Burst reaches Raise Dead")
	adapter.view.child_entered_tree.disconnect(watch_director)
	_expect(clack.reaction_playing, "Spike Burst starts the reaction sound with the final clack before the bishop flies off")
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.INSTANT)
	_expect(await model.submit_reaction_selection(Vector2i(3, 5)), "Raise Dead selection resolves after the knockoff")
	_expect(model.board[4][5] == null and not adapter.piece_views.has(live_target), "lethal Spike Burst removes the ordinary target's visual mapping")

	source = ArakneKing.new("white", Vector2i(4, 4)); source.set_cooldown(0); source.initial_cooldown_turn_pending = false
	_load([source, ClassicKing.new("black", Vector2i(3, 3))])
	arakne = model.board[4][4] as ArakneKing
	_expect(await model.submit_active_ability(arakne, Vector2i(3, 3)), "presented King-lethal Spike Burst completes")
	_expect(model.battle_over and model.battle_result == "white" and model.is_settled(), "King-lethal Spike Burst completes the existing battle presentation lifecycle")


func _test_necromancer_presentation() -> void:
	var source := NecromancerKing.new("white", Vector2i(7, 4)); source.set_cooldown(0); source.initial_cooldown_turn_pending = false
	_load([source, ClassicKing.new("black", Vector2i(0, 4)), Pawn.new("white", Vector2i(5, 0))])
	var necromancer := model.board[7][4] as NecromancerKing
	_expect(await model.submit_active_ability(necromancer, Vector2i(6, 3)), "presented core Bone Pawn summon completes")
	var summoned := model.board[6][3] as ModelPiece
	_expect(summoned is BonePawn and is_instance_valid(adapter.get_piece_view(summoned)) and necromancer.cooldown_reset_pending, "active summon retains its portal-backed visual mapping and cooldown")
	var summoned_view := adapter.get_piece_view(summoned)
	_expect(not summoned.stunned and adapter.view._get_descendant_effects_in_group(summoned_view, &"stun").is_empty(), "active Bone Pawn summon does not display misleading stun stars")
	var black_king := model.get_king("black")
	_expect(await model.submit_move(black_king, Vector2i(0, 3)), "opponent reply advances after the active summon")
	await get_tree().process_frame
	_expect(not summoned.stunned and adapter.view._get_descendant_effects_in_group(summoned_view, &"stun").is_empty(), "active Bone Pawn remains visibly ready on its owner's next turn")

	var black_necro := NecromancerKing.new("black", Vector2i(0, 7)); black_necro.set_cooldown(0); black_necro.initial_cooldown_turn_pending = false
	var rook := Rook.new("white", Vector2i(4, 0))
	var bishop := Bishop.new("black", Vector2i(4, 3))
	_load([ClassicKing.new("white", Vector2i(7, 7)), rook, black_necro, bishop])
	var live_rook := model.board[4][0] as Rook
	adapter.presentation_policy.speed = ChessPresentationPolicy.Speed.FAST
	var capture_hand := adapter.view.get_hand_rig_for_color("white")
	capture_hand.approach_duration = 0.01
	capture_hand.grasp_hold_duration = 0.01
	capture_hand.capture_approach_duration = 0.01
	capture_hand.capture_swipe_duration = 0.01
	capture_hand.capture_placement_duration = 0.01
	capture_hand.release_hold_duration = 0.01
	capture_hand.retreat_duration = 0.08
	adapter.reaction_sound_player.stop()
	var contact_feedback := {"pickup_frame": -1, "seen": false, "reaction_sound": false, "skulls": false, "queued": 0}
	capture_hand.captured_piece_grabbed.connect(func(_captured):
		contact_feedback.pickup_frame = Engine.get_process_frames()
	, CONNECT_ONE_SHOT)
	model.reaction_queued.connect(func(_caller, action_type: String, _event_data, _sequence):
		if action_type == "raise_dead":
			contact_feedback.queued += 1
			contact_feedback.seen = contact_feedback.pickup_frame == Engine.get_process_frames() and capture_hand.is_animating
			contact_feedback.reaction_sound = adapter.reaction_sound_player.playing and adapter.reaction_sound_scheduled
			contact_feedback.skulls = get_tree().get_nodes_in_group(&"reaction_skull_anchor").any(
				func(anchor): return anchor.get_parent() == adapter.view and anchor.emitting
			)
	)
	_expect(await model.submit_move(live_rook, Vector2i(4, 3)) and model.has_pending_reaction(), "presented core capture reveals Raise Dead selection")
	_expect(contact_feedback.seen and contact_feedback.reaction_sound and contact_feedback.skulls, "Raise Dead sound and skulls begin at capture pickup while the hand is still active")
	_expect(contact_feedback.queued == 1, "impact-time Raise Dead presentation is not replayed after capture retreat")
	adapter.presentation_policy.speed = ChessPresentationPolicy.Speed.INSTANT
	var target: Vector2i = model.get_pending_reaction().targets[0]
	_expect(await model.submit_reaction_selection(target), "presented core Raise Dead choice completes")
	summoned = model.board[target.x][target.y] as ModelPiece
	_expect(summoned is BonePawn and summoned.stunned and summoned.stun_timer == 1 and is_instance_valid(adapter.get_piece_view(summoned)) and model.is_settled(), "Raise Dead preserves its visual mapping and leaves the pawn sick for the immediately following owner turn")
	var reaction_view := adapter.get_piece_view(summoned)
	_expect(adapter.view._get_descendant_effects_in_group(reaction_view, &"stun").size() == 1, "Raise Dead sickness retains its stun-star warning")


func _test_blocked_raise_dead() -> void:
	var corner := Vector2i.ZERO
	_load([ClassicKing.new("white", Vector2i(7, 7)), Knight.new("white", Vector2i(2, 1)),
		NecromancerKing.new("black", Vector2i(0, 7)), Bishop.new("black", corner),
		Pawn.new("black", Vector2i(1, 0)), Pawn.new("black", Vector2i(0, 1)), Pawn.new("black", Vector2i(1, 1))])
	var cues: Array[String] = []
	var on_child := func(child: Node):
		if child.scene_file_path == adapter.SKULL_BURST_SCENE.resource_path: cues.append("skulls")
	var on_queued := func(_caller, action_type, _coord, _sequence):
		if action_type == "raise_dead" and adapter.reaction_sound_player.playing: cues.append("sound")
	var on_finished := func(_caller, action_type, _coord, _sequence, resolved):
		if action_type == "raise_dead" and not resolved: cues.append("skipped")
	adapter.view.child_entered_tree.connect(on_child)
	model.reaction_queued.connect(on_queued)
	model.reaction_finished.connect(on_finished)
	adapter.reaction_sound_player.stop()
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.FAST)
	_expect(await model.submit_move(model.board[2][1], corner), "knight captures a fully surrounded bishop in the corner")
	_expect(cues == ["sound", "skipped"] and adapter.raise_dead_skull_anchors.is_empty(), "blocked Raise Dead plays its trigger sound and never creates skull particles")
	_expect(model.current_turn == "black" and model.is_settled() and not model.has_pending_reaction(), "blocked Raise Dead advances directly to Black's turn")
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.INSTANT)
	adapter.view.child_entered_tree.disconnect(on_child)
	model.reaction_queued.disconnect(on_queued)
	model.reaction_finished.disconnect(on_finished)

	# Both Necromancers can initially use the only empty square. The first
	# summon fills it, so the second marker must also stop emitting.
	_load([NecromancerKing.new("white", Vector2i(7, 7)), Knight.new("white", Vector2i(2, 1)),
		NecromancerKing.new("black", Vector2i(0, 7)), Bishop.new("black", corner),
		Pawn.new("black", Vector2i(0, 1)), Pawn.new("black", Vector2i(1, 1))])
	_expect(await model.submit_move(model.board[2][1], corner), "capture queues two Necromancers for one open square")
	var anchors := adapter.raise_dead_skull_anchors.values()
	_expect(anchors.size() == 2, "both eligible Raise Dead reactions have a marker")
	_expect(await model.submit_reaction_selection(Vector2i(1, 0)), "first Raise Dead fills the last open square")
	_expect(model.is_settled() and adapter.raise_dead_skull_anchors.is_empty() and anchors.all(func(anchor): return not anchor.emitting), "both skull effects stop when the remaining summon becomes blocked")


func _test_king_capture_reaction_sound() -> void:
	_load([ClassicKing.new("white", Vector2i(4, 4)), Bishop.new("black", Vector2i(4, 5)), NecromancerKing.new("black", Vector2i(0, 7))])
	var beats := {"impact": -1, "sound": -1, "count": 0}
	adapter.get_king_magic_controller("white").capture_impact.connect(func(_defender):
		beats.impact = Engine.get_process_frames()
	, CONNECT_ONE_SHOT)
	var on_queued := func(_caller, _type, _coord, _sequence):
		beats.count += 1
		if adapter.reaction_sound_player.playing and adapter.reaction_sound_scheduled:
			beats.sound = Engine.get_process_frames()
	model.reaction_queued.connect(on_queued)
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.FAST)
	_expect(await model.submit_move(model.board[4][4], Vector2i(4, 5)), "King knockoff triggers Raise Dead")
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.INSTANT)
	_expect(await model.submit_reaction_selection(Vector2i(3, 5)), "Raise Dead resolves after the King's capture")
	model.reaction_queued.disconnect(on_queued)
	_expect(beats.impact >= 0 and beats.sound == beats.impact and beats.count == 1, "King capture plays one reaction cue on the knockoff impact frame")


func _test_volley_reaction_sounds() -> void:
	var archer := ArcherKing.new("white", Vector2i(7, 4))
	archer.set_cooldown(0)
	var pieces := [archer, NecromancerKing.new("black", Vector2i(0, 7))]
	for file in range(7):
		pieces.append(Bishop.new("black", Vector2i(0, file)))
	_load(pieces)
	var cue_frames := {}
	var impact_frames := {}
	var observe_cue := func(_caller, action_type, coordinate, _sequence):
		if action_type == "raise_dead" and adapter.reaction_sound_player.playing:
			cue_frames[coordinate] = Engine.get_process_frames()
	var observe_knockoff := func(piece: ModelPiece, active: bool):
		if active:
			impact_frames[piece.coordinate] = Engine.get_process_frames()
	model.reaction_queued.connect(observe_cue)
	adapter.archer_volley_knockoff_state_changed.connect(observe_knockoff)
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.FAST)
	_expect(await model.submit_active_ability(model.get_king("white"), archer.coordinate), "Archer fires its opening volley")
	_expect(not impact_frames.is_empty() and impact_frames == cue_frames, "each volley casualty cues Raise Dead on its own arrow's impact frame")
	model.reaction_queued.disconnect(observe_cue)
	adapter.archer_volley_knockoff_state_changed.disconnect(observe_knockoff)
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.INSTANT)
	while model.has_pending_reaction():
		if not await model.submit_reaction_selection(model.get_pending_reaction().targets[0]):
			_expect(false, "volley Raise Dead selection resolves")
			break


func _test_archer_presentation() -> void:
	game.controller.configure_player_controlled_colors(["black"])
	var source := ArcherKing.new("white", Vector2i(4, 4))
	var target := Pawn.new("black", Vector2i(1, 4)); target.max_hp = 2; target.current_hp = 2
	var reply_pawn := Pawn.new("black", Vector2i(1, 0))
	_load([source, ClassicKing.new("black", Vector2i(0, 7)), target, reply_pawn])
	var archer := model.board[4][4] as ArcherKing
	var live_target := model.board[1][4] as ModelPiece
	var target_view := adapter.get_piece_view(live_target)
	var committed_shots := [0]
	model.archer_attack_committed.connect(func(_attacker, _defender, _from, _to, _presentation): committed_shots[0] += 1)
	_expect(await model.submit_move(archer, live_target.coordinate), "presented Archer Draw completes")
	_expect(_marked_squares().is_empty(), "a stationary Archer Draw leaves its target unmarked")
	game.controller.configure_player_controlled_colors(["white", "black"])
	var archer_view := adapter.get_piece_view(archer) as PieceView
	var drawing_text_visible := adapter.view.find_children("*", "Label", true, false).any(func(label: Label): return label.text == "Drawing Bow")
	_expect(committed_shots[0] == 0 and live_target.current_hp == 2 and adapter.get_piece_view(live_target) == target_view, "Draw leaves the target untouched and presents no premature shot")
	_expect(adapter.archer_targeting_visuals.has(archer) and &"drawing" in archer_view.status_icons.statuses and drawing_text_visible, "Draw presents its red arc, sweat icon, and Drawing Bow float text")
	_expect(await model.submit_move(model.board[1][0], Vector2i(2, 0)), "opponent reply advances the pending Draw")
	_expect(committed_shots[0] == 1 and live_target.current_hp == 1 and adapter.get_piece_view(live_target) == target_view, "next-turn Archer shot damages the target exactly once")
	_expect(not adapter.archer_targeting_visuals.has(archer) and &"drawing" not in archer_view.status_icons.statuses, "shot release clears the Draw arc and sweat icon")


func _test_wall_charge_arrival() -> void:
	var source := MinotaurKing.new("white", Vector2i(4, 0))
	source.set_cooldown(0)
	source.initial_cooldown_turn_pending = false
	_load([source, ClassicKing.new("black", Vector2i(0, 0))])
	var king := model.board[4][0] as MinotaurKing
	var king_view := adapter.get_piece_view(king) as Node2D
	var target := Vector2i(4, 7)
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.FAST)
	adapter._begin_ability_windup(king, true, king.get_active_ability_targets())
	adapter._on_ability_targeting_ended(king, MinotaurKing.ACTIVE_ABILITY_NAME, "confirmed")
	_expect(adapter.pending_charge_aura_impacts.has(king) and not adapter.view._get_descendant_effects_in_group(king_view, &"aura").is_empty(), "confirmed Charge has an aura waiting for impact")
	var arrival := {"stars": false, "dispersing": false}
	model.piece_landed.connect(func(_piece, _from, _to, _gate):
		arrival.stars = king_view.position.is_equal_approx(adapter.view.grid_to_screen(target.x, target.y)) and adapter.view._get_descendant_effects_in_group(king_view, &"stun").size() == 1
		arrival.dispersing = not adapter.pending_charge_aura_impacts.has(king)
	, CONNECT_ONE_SHOT)
	_expect(await model.submit_active_ability(king, target), "wall Charge completes")
	_expect(arrival.stars and arrival.dispersing, "wall Charge shows stun stars and begins aura dispersal at landing")
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.INSTANT)


func _test_minotaur_presentation() -> void:
	game.controller.configure_player_controlled_colors(["black"])
	var source := MinotaurKing.new("white", Vector2i(4, 0)); source.set_cooldown(0); source.initial_cooldown_turn_pending = false
	var target := MinotaurKing.new("black", Vector2i(4, 4)); target.stunned = true; target.stun_timer = 20
	_load([source, target])
	var minotaur := model.board[4][0] as MinotaurKing
	var target_view := adapter.get_piece_view(model.board[4][4])
	_expect(await model.submit_active_ability(minotaur, Vector2i(4, 4)), "presented durable Charge completes")
	_expect(model.board[4][3] == minotaur and model.board[4][4].current_hp == 2 and adapter.get_piece_view(model.board[4][4]) == target_view, "durable Charge presents adjacent landing and retains the damaged target view")
	_expect(_marked_squares() == [Vector2i(4, 0), Vector2i(4, 3)], "Charge highlights the square where the king lands")
	game.controller.configure_player_controlled_colors(["white", "black"])

	var rook := Rook.new("white", Vector2i(4, 0))
	var victim := Bishop.new("white", Vector2i(3, 3))
	var defender := MinotaurKing.new("black", Vector2i(4, 4))
	_load([NecromancerKing.new("white", Vector2i(7, 7)), rook, victim, defender])
	var live_victim := model.board[3][3] as ModelPiece
	var hand := adapter.view.get_hand_rig_for_color("white")
	var hp_bar := adapter.get_piece_view(model.board[4][4]).get_node("HpBar")
	var beats: Array[String] = []
	hand.piece_grabbed.connect(func(_piece):
		if not adapter.reaction_sound_scheduled and hp_bar.current_hp == defender.max_hp:
			beats.append("approach")
	, CONNECT_ONE_SHOT)
	hand.attack_contact.connect(func(_piece):
		if adapter.reaction_sound_scheduled and adapter.reaction_sound_player.playing and hp_bar.current_hp == defender.max_hp - 1:
			beats.append("impact")
	, CONNECT_ONE_SHOT)
	model.ability_started.connect(func(_king, _ability, _gate): beats.append("retaliation"), CONNECT_ONE_SHOT)
	var collateral_hit := {"frame": -1, "cue_frames": []}
	var on_damage := func(piece, _amount, _hp, _max_hp):
		if piece == live_victim:
			collateral_hit.frame = Engine.get_process_frames()
	var on_reaction := func(_caller, action_type, coordinate, _sequence):
		if action_type == "raise_dead" and coordinate == live_victim.coordinate and adapter.reaction_sound_player.playing and adapter.reaction_sound_scheduled:
			collateral_hit.cue_frames.append(Engine.get_process_frames())
	model.piece_damaged.connect(on_damage)
	model.reaction_queued.connect(on_reaction)
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.FAST)
	_expect(await model.submit_move(model.board[4][0], Vector2i(4, 4)), "presented automatic Rage completes")
	_expect(beats == ["approach", "impact", "retaliation"], "Retaliate sounds with the HP loss at hand contact before the passive animation starts")
	_expect(collateral_hit.frame >= 0 and collateral_hit.cue_frames == [collateral_hit.frame], "Retaliate killing the bishop plays one Raise Dead cue on the collateral hit")
	model.piece_damaged.disconnect(on_damage)
	model.reaction_queued.disconnect(on_reaction)
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.INSTANT)
	_expect(await model.submit_reaction_selection(Vector2i(2, 3)), "Raise Dead resolves after the retaliation")
	_expect(not adapter.piece_views.has(live_victim) and model.board[3][3] == null and model.is_settled(), "Rage presentation removes destroyed adjacent-piece visuals and settles")


func _test_wraith_projectile_capture_presentation() -> void:
	var allied_wraith := WraithKing.new("white", Vector2i(7, 7))
	var allied_rook := Rook.new("white", Vector2i(4, 0))
	var ordinary_victim := Pawn.new("black", Vector2i(4, 3))
	_load([allied_wraith, allied_rook, ordinary_victim, ClassicKing.new("black", Vector2i(0, 7))])
	var live_rook := model.board[4][0] as ModelPiece
	_expect(await model.submit_move(live_rook, ordinary_victim.coordinate), "presented Wraith-allied capture completes")
	var ordinary_marks := model.tile_effects.filter(func(effect: ChessTileEffectState): return effect.type_id == &"cursed_mark" and effect.coordinate == ordinary_victim.coordinate)
	_expect(ordinary_marks.size() == 1 and adapter.tile_effect_views.has(ordinary_marks[0].effect_id), "ordinary allied capture presents its target-square Cursed Mark")

	var source := WraithKing.new("white", Vector2i(7, 7))
	var mover := Rook.new("white", Vector2i(6, 0))
	var target := Pawn.new("black", Vector2i(3, 3))
	var defender_king := ClassicKing.new("black", Vector2i(0, 7))
	source.piece_id = "piece_wraith_source_fixture"
	mover.piece_id = "piece_wraith_mover_fixture"
	target.piece_id = "piece_wraith_target_fixture"
	defender_king.piece_id = "piece_wraith_defender_king_fixture"
	var position := ChessPosition.new()
	position.current_turn = "white"
	position.global_turn_number = 4
	for piece in [source, mover, target, defender_king]:
		position.pieces.append(piece.capture_piece_state())
	var entity := ChessAutonomousEntityState.new()
	entity.entity_id = "entity_wraith_capture_fixture"
	entity.type_id = &"wraith"
	entity.coordinate = Vector2i(4, 4)
	entity.owner_color = "white"
	entity.source_piece_id = source.piece_id
	entity.target_piece_id = target.piece_id
	entity.custom_state = {"next_move_turn": 4}
	position.autonomous_entities.append(entity)
	_expect(model.load_position(position), "lethal Wraith presentation fixture loads")
	_expect(model.set_live_authority(ChessBoardModel.LiveAuthority.CLASSIC_CORE), "lethal Wraith fixture activates core authority")
	var live_mover := model.find_piece_by_id(mover.piece_id)
	var live_target := model.find_piece_by_id(target.piece_id)
	var target_view := adapter.get_piece_view(live_target)
	var explosion_seen := {"value": false}
	var observe_explosion := func(child: Node):
		if child.name == &"Explosion": explosion_seen.value = true
	adapter.view.child_entered_tree.connect(observe_explosion)
	adapter.presentation_policy.speed = ChessPresentationPolicy.Speed.FAST
	var old_wraith_duration := adapter.wraith_move_duration
	adapter.wraith_move_duration = 0.01
	_expect(await model.submit_move(live_mover, Vector2i(6, 1)), "lethal Wraith projectile turn completes")
	await get_tree().process_frame
	adapter.view.child_entered_tree.disconnect(observe_explosion)
	adapter.wraith_move_duration = old_wraith_duration
	adapter.presentation_policy.speed = ChessPresentationPolicy.Speed.INSTANT
	_expect(explosion_seen.value, "lethal Wraith projectile uses the canned explosion presentation")
	_expect(model.find_piece_by_id(target.piece_id) == null and not adapter.piece_views.has(live_target) and not is_instance_valid(target_view), "lethal Wraith projectile removes the captured piece and its sprite")
	var marks := model.tile_effects.filter(func(effect: ChessTileEffectState): return effect.type_id == &"cursed_mark" and effect.coordinate == target.coordinate)
	_expect(marks.size() == 1 and marks[0].source_piece_id == source.piece_id, "lethal Wraith projectile leaves one sourced Cursed Mark on its impact square")
	_expect(adapter.tile_effect_views.has(marks[0].effect_id) and is_instance_valid(adapter.tile_effect_views[marks[0].effect_id]), "projectile-created Cursed Mark receives a live presentation view")


func _test_quarterly_presentation() -> void:
	var source := QuarterlyInitiativeKing.new("white", Vector2i(7, 7)); source.set_cooldown(0); source.initial_cooldown_turn_pending = false
	_load([source, Rook.new("white", Vector2i(5, 5)), ClassicKing.new("black", Vector2i(0, 0))])
	var quarterly := model.board[7][7] as QuarterlyInitiativeKing
	var rook := model.board[5][5] as Rook
	var view := adapter.get_piece_view(rook)
	model.movement_type_selection_requested.connect(func(_king, _target, _options): model.call_deferred("submit_movement_type_grant", &"bishop"), CONNECT_ONE_SHOT)
	_expect(await model.submit_active_ability(quarterly, rook.coordinate), "presented core Stakeholder Pandering completes")
	_expect(&"bishop" in rook.granted_movement_types and adapter.get_piece_view(rook) == view and quarterly.current_hp == 3, "Quarterly grant preserves recipient view identity, movement badge state, and HP presentation")


func _test_slime_presentation() -> void:
	var source := SlimeKing.new("white", Vector2i(4, 4)); source.set_cooldown(0); source.initial_cooldown_turn_pending = false
	_load([source, Rook.new("black", Vector2i(4, 5)), ClassicKing.new("black", Vector2i(0, 0))])
	var slime := model.board[4][4] as SlimeKing
	var target := model.board[4][5] as Rook
	var target_id := target.piece_id
	var slime_view := adapter.get_piece_view(slime) as PieceView
	_expect(await model.submit_active_ability(slime, target.coordinate), "presented Engulf completes without a duration prompt")
	_expect(model.board[4][5] == slime and slime_view.coordinate == Vector2i(4, 5) and adapter.get_piece_view(slime) == slime_view and not adapter.piece_views.has(target), "Engulf moves the authoritative piece and its existing visual node onto the target square")
	var black_king := model.get_king("black")
	_expect(await model.submit_move(black_king, Vector2i(0, 1)), "opponent reply reaches the optional Spit Out turn")
	var active_button := game.get_node("UI/WhitePlayerUIContainer/WhiteActiveButton") as Button
	_expect(slime.get_active_ability_name() == SlimeKing.RELEASE_ABILITY_NAME and Vector2i(3, 4) in model.get_active_ability_targets(slime) and active_button.text.contains("Spit Out") and active_button.text.contains("Ready"), "engulfing Slime exposes a ready Spit Out through the normal active-ability button and targeting")
	var release_slide := {"started_at_slime": false}
	model.piece_released.connect(func(release_king: SlimeKing, piece: ModelPiece, _completion: CompletionGate):
		var king_node := adapter.get_piece_view(release_king) as Node2D
		var piece_node := adapter.get_piece_view(piece) as Node2D
		release_slide.started_at_slime = is_instance_valid(king_node) and is_instance_valid(piece_node) and piece_node.position.distance_to(king_node.position) < 0.1
	, CONNECT_ONE_SHOT)
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.FAST)
	_expect(await model.submit_active_ability(slime, Vector2i(3, 4)), "optional presented Spit Out completes")
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.INSTANT)
	var released := model.board[3][4] as Rook
	_expect(released != null and released.piece_id == target_id and is_instance_valid(adapter.get_piece_view(released)) and slime.get_active_ability_name() == SlimeKing.ACTIVE_ABILITY_NAME and active_button.text.contains("Engulf") and release_slide.started_at_slime, "Spit Out slides the swallowed piece from the Slime, restores its view, and returns the button to Engulf")

	source = SlimeKing.new("white", Vector2i(4, 4)); source.initial_cooldown_turn_pending = false
	_load([source, Rook.new("black", Vector2i(4, 6)), ClassicKing.new("black", Vector2i(0, 0))])
	slime = model.board[4][4] as SlimeKing
	var attacker := model.board[4][6] as Rook
	model.current_turn = "black"
	model._classic_core_bridge.state.current_turn = "black"
	var split_slide := {"count": 0, "all_started_at_slime": true}
	var observe_split := func(piece: ModelPiece, _completion: CompletionGate):
		if not piece is SlimePawn:
			return
		var king_node := adapter.get_piece_view(slime) as Node2D
		var piece_node := adapter.get_piece_view(piece) as Node2D
		split_slide.count += 1
		split_slide.all_started_at_slime = split_slide.all_started_at_slime and is_instance_valid(king_node) and is_instance_valid(piece_node) and piece_node.position.distance_to(king_node.position) < 0.1
	model.piece_summoned.connect(observe_split)
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.FAST)
	_expect(await model.submit_move(attacker, slime.coordinate) and model.has_pending_reaction(), "damage reaches presented Split placement")
	for _selection in range(2):
		if not model.has_pending_reaction():
			break
		var pending := model.get_pending_reaction()
		if String(pending.get("action_type", "")) != "split":
			break
		await model.submit_reaction_selection(pending.get("targets", [])[0])
	adapter.set_presentation_speed(ChessPresentationPolicy.Speed.INSTANT)
	model.piece_summoned.disconnect(observe_split)
	var slime_pawns: Array[ModelPiece] = []
	for row in model.board:
		for piece in row:
			if piece is SlimePawn:
				slime_pawns.append(piece)
	_expect(split_slide.count == 2 and split_slide.all_started_at_slime and slime_pawns.all(func(piece): return is_instance_valid(adapter.get_piece_view(piece))), "both Split pawns slide from the Slime King to their selected squares")


func _load(pieces: Array) -> void:
	var position := ChessPosition.new()
	position.current_turn = "white"
	for piece in pieces: position.pieces.append(piece.capture_piece_state())
	model.load_position(position)
	_expect(model.set_live_authority(ChessBoardModel.LiveAuthority.CLASSIC_CORE), "presentation fixture activates core authority")


func _expect(condition: bool, message: String) -> void:
	checks += 1
	if not condition: failures.append(message)
