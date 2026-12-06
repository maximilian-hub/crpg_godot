extends Node

## Phase 0 behavior characterization.
##
## These tests deliberately exercise the current, fully composed battle scene.
## They document existing coupling as well as gameplay behavior; they are not a
## headless Model harness. A later phase must make the same rule flows available
## without constructing ChessBoardView or ChessBoardController.

const CHESS_GAME_SCENE := preload("res://scenes/chess_game.tscn")
const HOOD_HAND_STYLE := preload("res://assets/arms/opponent/hood_hand_style.tres")
const PIECE_PLACEMENT_PROFILE := preload("res://scripts/view/chess_piece_placement_profile.gd")
const SETUP_LAB_SCRIPT := preload("res://tools/dev_chess_setup/chess_setup_lab.gd")
const PROJECTILE_LAB_SCRIPT := preload("res://tools/dev_chess_projectile/chess_projectile_lab.gd")
const SPECIAL_MOVE_DIRECTOR := preload("res://scripts/view/chess_special_move_director.gd")
const ArcherKing := preload("res://scripts/pieces/archer_king.gd")

var _failures: Array[String] = []
var _checks: int = 0


func _ready() -> void:
	await _run_suite()

	if _failures.is_empty():
		print("PHASE 0 CHARACTERIZATION: PASS (", _checks, " checks)")
		get_tree().quit(0)
		return

	printerr("PHASE 0 CHARACTERIZATION: FAIL (", _failures.size(), " failures)")
	for failure in _failures:
		printerr(" - ", failure)
	get_tree().quit(1)


func _run_suite() -> void:
	await _test_default_initialization_and_normal_move()
	await _test_player_hand_move_presentation()
	await _test_seeded_piece_placement_variation()
	await _test_player_hand_castling_presentation()
	await _test_player_hand_promotion_presentation()
	await _test_diegetic_king_cooldown_presentation()
	await _test_arakne_staged_skitter_presentation()
	await _test_player_hand_capture_presentation()
	await _test_surrounded_knight_depth_presentation()
	await _test_ai_configuration_and_turns()
	await _test_black_view_hand_presentation()
	await _test_nonlethal_attack_presentation()
	await _test_regular_capture_lethal_king_hp_presentation()
	await _test_archer_sharpshooter_presentation()
	await _test_archer_volley_presentation()
	await _test_arakne_spike_burst()
	await _test_arakne_spike_burst_lethal_knockoff()
	await _test_arakne_spike_burst_lethal_king()
	await _test_nonlocal_active_ability_windup()
	await _test_minotaur_charge_survivor_landing()
	await _test_minotaur_charge_lethal_king_landing()
	await _test_minotaur_charge_capture_knockoff()
	await _test_minotaur_charge_wall_arrival()
	await _test_minotaur_rage_barrier()
	await _test_active_bone_pawn_summon_presentation()
	await _test_rage_raise_dead_death_square_target()
	await _test_raise_dead_reaction_trigger_bursts()
	await _test_terminal_rank_raise_dead_expiration()
	await _test_rage_priority_before_raise_dead()
	await _test_raise_dead_selection_resume()
	await _test_battle_completion()


func _test_seeded_piece_placement_variation() -> void:
	var context := await _create_game()
	var view: ChessBoardView = context.view
	var pawn: ModelPiece = context.model.board[6][0]
	var pawn_view: PieceView = context.adapter.get_piece_view(pawn)
	var profile: Resource = PIECE_PLACEMENT_PROFILE.new()
	profile.max_across_error = 6.0
	profile.max_depth_error = 4.0
	profile.center_bias = 1.0
	view.set_piece_placement_profiles(profile, null)
	view.set_piece_placement_seed(4242)
	var first := view.roll_hand_placement(pawn_view, pawn.coordinate)
	var first_offset: Vector2 = view._piece_placement_offsets[pawn]
	view.set_piece_placement_seed(4242)
	var repeated := view.roll_hand_placement(pawn_view, pawn.coordinate)
	_expect(first == repeated, "a fixed presentation seed reproduces a hand placement")
	_expect(absf(first_offset.x) <= 6.0 and absf(first_offset.y) <= 4.0, "sampled placement remains inside its authored across/depth limits")
	pawn_view.position = first
	view._layout_board()
	_expect(pawn_view.position == view.get_piece_rest_position(pawn_view, pawn.coordinate), "board relayout preserves a piece's stored placement offset")
	view.set_viewing_color("black")
	_expect(pawn_view.position == view.get_piece_rest_position(pawn_view, pawn.coordinate), "perspective changes reproject stored placement in physical board space")
	await _destroy_game(context.game)


func _test_player_hand_move_presentation() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var view: ChessBoardView = context.view
	var rig: Node2D = view.get_node("NearHandRig")
	var piece_slot: Node2D = rig.get_node("PieceSlot")
	var grip_back: Sprite2D = rig.get_node("GripBack")
	var grip_front: Sprite2D = rig.get_node("GripFront")
	var arm_foreground: Sprite2D = rig.get_node("ArmForeground")
	var sound_set := _make_test_hand_sound_set()
	var board_sound_set := _make_test_board_sound_set()
	var test_hand_style: ChessHandStyle = rig.hand_style.duplicate()
	test_hand_style.sounds = sound_set
	rig.set_hand_style(test_hand_style)
	rig.set_board_sound_set(board_sound_set)
	rig.approach_duration = 0.01
	rig.grasp_hold_duration = 0.01
	rig.carry_duration = 0.01
	rig.release_hold_duration = 0.01
	rig.retreat_duration = 0.01

	var pawn: ModelPiece = model.board[6][0]
	var pawn_view: Node2D = context.adapter.get_piece_view(pawn)
	var nearer_rook_view: Node2D = context.adapter.get_piece_view(model.board[7][0])
	var unrelated_nearer_piece: Node2D = context.adapter.get_piece_view(model.board[7][1])
	_expect(view.get_piece_directly_toward_viewer(Vector2i(6, 0)) == nearer_rook_view, "White perspective identifies only the same-file piece one displayed row nearer")
	var nearer_rook_original_z := nearer_rook_view.z_index
	var unrelated_nearer_original_z := unrelated_nearer_piece.z_index
	rig._set_grounded_depth(pawn_view.z_index)
	_expect(grip_front.z_index < nearer_rook_view.z_index and nearer_rook_view.z_index < arm_foreground.z_index, "grounded Skeleton thumb sits below the naturally nearer piece while its foreground arm remains above")
	_expect(nearer_rook_view.z_index == nearer_rook_original_z and unrelated_nearer_piece.z_index == unrelated_nearer_original_z, "grounding the hand never changes stationary board-piece depths")
	rig._set_elevated_depth()
	_expect(view.get_player_hand_carry_path(context.adapter.get_piece_view(model.board[7][1]), Vector2i(7, 1), Vector2i(5, 2)) == &"jump", "knights always use the jump carry path")
	_expect(view.get_player_hand_carry_path(context.adapter.get_piece_view(model.board[7][0]), Vector2i(7, 0), Vector2i(5, 0)) == &"slide", "two-square rook movement retains the slide carry path")
	_expect(view.get_player_hand_carry_path(context.adapter.get_piece_view(model.board[7][0]), Vector2i(7, 0), Vector2i(4, 0)) == &"slide", "straight sliders can slide at any distance")
	var bishop_view: Node2D = context.adapter.get_piece_view(model.board[7][2])
	var bishop_clearance_blockers := view.get_player_hand_clearance_blockers(bishop_view, Vector2i(7, 2), Vector2i(6, 3))
	_expect(view.get_player_hand_carry_path(bishop_view, Vector2i(7, 2), Vector2i(6, 3)) == &"jump", "a one-square bishop move jumps when its two corner-adjacent squares form a squeezed passage")
	_expect(context.adapter.get_piece_view(model.board[7][3]) in bishop_clearance_blockers and context.adapter.get_piece_view(model.board[6][2]) in bishop_clearance_blockers, "diagonal clearance identifies both the adjacent queen and pawn as jump obstacles")
	_expect(context.adapter.get_piece_view(model.board[7][3]).z_index == view.get_piece_depth(Vector2i(7, 3)), "bishop jump selection does not alter the adjacent queen's board depth")
	_expect(view.get_player_hand_carry_path(bishop_view, Vector2i(4, 3), Vector2i(2, 5)) == &"slide", "a bishop can slide diagonally at any distance when every crossed corner is clear")
	_expect(view.get_player_hand_carry_path(context.adapter.get_piece_view(model.board[7][3]), Vector2i(7, 3), Vector2i(4, 6)) == &"jump", "a diagonally moving queen uses the same squeezed-corner rule as a bishop")
	_expect(view.get_player_hand_carry_path(context.adapter.get_piece_view(model.board[7][3]), Vector2i(4, 3), Vector2i(2, 5)) == &"slide", "a diagonally moving queen slides through a clear corridor")
	_expect(view.get_player_hand_carry_path(context.adapter.get_piece_view(model.board[7][4]), Vector2i(7, 4), Vector2i(4, 4)) == &"slide", "kings retain the slide carry path")
	var expected_grip_position := view.to_local(pawn_view.get_grip_anchor().global_position)
	var observations: Array[String] = []
	var carry_paths: Array[StringName] = []
	rig.pose_changed.connect(func(pose: StringName): observations.append(String(pose)))
	rig.carry_path_started.connect(func(path: StringName): carry_paths.append(path))
	rig.piece_grabbed.connect(
		func(piece: Node2D):
			observations.append("grabbed")
			_expect(piece == pawn_view and piece.get_parent() == piece_slot, "player hand sandwiches the grabbed piece in its carry slot")
			_expect(not grip_back.z_as_relative and not piece_slot.z_as_relative and not grip_front.z_as_relative, "grounded hand layers use explicit row-band depths")
			_expect(rig.position.is_equal_approx(expected_grip_position), "player hand aligns its grip to the piece head anchor plus the configured offset")
			_expect(nearer_rook_view.z_index > grip_front.z_index, "the direct lower piece continues to occlude the closed front grip after the grab clicks into place")
			_expect(not arm_foreground.z_as_relative and arm_foreground.z_index > nearer_rook_view.z_index, "the foreground arm remains above the naturally nearer piece")
	)
	rig.piece_released.connect(
		func(piece: Node2D):
			observations.append("released")
			_expect(piece.get_parent() == view.get_node("Pieces"), "player hand restores the released piece to the board piece layer")
			_expect(piece.z_index == view.get_piece_depth(Vector2i(4, 0)) and nearer_rook_view.z_index == nearer_rook_original_z, "placed piece assumes destination depth while every stationary piece retains natural depth")
			_expect(rig.get_node("PlaceSound").stream == board_sound_set.default_place and rig.get_node("ReleaseSound").stream == null, "placement sounds at board contact before the hand releases")
	)
	rig.move_animation_finished.connect(func(): observations.append("finished"))

	controller.select_piece(pawn)
	await controller._on_square_clicked(Vector2i(4, 0))

	_expect(observations == ["open", "grabbed", "closed", "open", "released", "finished"], "player hand uses the open-grab-close-carry-open-release sequence")
	_expect(nearer_rook_view.z_index == nearer_rook_original_z and unrelated_nearer_piece.z_index == unrelated_nearer_original_z, "stationary depths remain unchanged through the complete hand visit")
	_expect(carry_paths == [&"slide"], "two-square pawn movement retains the sliding carry path")
	_expect(rig.calculate_jump_position(Vector2.ZERO, Vector2(100, 40), 0.0, 32.0) == Vector2.ZERO, "jump arc begins at the exact grip position")
	_expect(rig.calculate_jump_position(Vector2.ZERO, Vector2(100, 40), 0.5, 32.0) == Vector2(50, -12), "jump arc reaches its configured height above the straight midpoint")
	_expect(rig.calculate_jump_position(Vector2.ZERO, Vector2(100, 40), 1.0, 32.0) == Vector2(100, 40), "jump arc ends at the exact destination")
	var approach_start := Vector2(200, 200)
	var approach_destination := Vector2(50, 50)
	var departure_control: Vector2 = approach_start.lerp(approach_destination, rig.approach_departure_progress) + Vector2.UP * rig.approach_departure_lift
	var arrival_control: Vector2 = approach_destination + rig.approach_arrival_handle
	_expect(rig.calculate_bezier_position(approach_start, departure_control, arrival_control, approach_destination, 0.0) == approach_start, "approach Bezier begins at the exact off-board rest point")
	_expect(rig.calculate_bezier_position(approach_start, departure_control, arrival_control, approach_destination, 1.0) == approach_destination, "approach Bezier ends at the exact grip position")
	_expect(rig.approach_arrival_handle.y < 0.0 and rig.calculate_bezier_position(approach_start, departure_control, arrival_control, approach_destination, 0.9).y < approach_destination.y, "approach Bezier reaches the piece from above by default")
	_expect(rig.approach_path_debug.get_parent() == view and not rig.show_approach_path_debug, "approach path preview is reparented into board space and disabled by default")
	_expect(grip_back.z_index < piece_slot.z_index and piece_slot.z_index < rig.get_node("CapturedPiecePivot").z_index and rig.get_node("CapturedPiecePivot").z_index < grip_front.z_index, "active interaction stack orders back grip, attacker, captured defender, and front grip")
	_expect(grip_back.texture.resource_path.ends_with("skeleton_open_rear_fingers.png"), "released hand displays the open back-grip artwork")
	_expect(grip_front.texture.resource_path.ends_with("skeleton_open_thumb.png"), "released hand displays the open front-grip artwork")
	_expect(arm_foreground.texture.resource_path.ends_with("skeleton_open_arm.png"), "released hand displays the open foreground-arm artwork")
	_expect(rig.get_node("GrabSound").stream == sound_set.grab, "ordinary movement plays its grab sound")
	_expect(rig.get_node("PlaceSound").stream == board_sound_set.default_place, "ordinary movement plays the board's default placement sound")
	_expect(rig.get_node("ReleaseSound").stream == sound_set.release, "ordinary movement plays its release sound")
	_expect(rig.get_node("CapturePickupSound").stream == null, "ordinary movement does not play a capture pickup sound")
	_expect(rig.get_node("SlideSound").stream == board_sound_set.default_slide, "sliding movement uses the board's default slide sound")
	_expect(rig.get_node("GrabSound").bus == &"SFX" and is_equal_approx(rig.get_node("GrabSound").volume_db, sound_set.grab_volume_db), "grab sounds use the SFX bus and their independently configured volume")
	_expect(rig.get_node("ReleaseSound").bus == &"SFX" and is_equal_approx(rig.get_node("ReleaseSound").volume_db, sound_set.release_volume_db), "release sounds use the SFX bus and their independently configured volume")
	_expect(rig.get_node("GrabSound").pitch_scale >= 0.92 and rig.get_node("GrabSound").pitch_scale <= 1.08, "hand sound pitch stays inside its configured variation")
	var expected_rest_position: Vector2 = rig._offscreen_rest_position(view.get_world_scale() * rig.art_scale_multiplier)
	_expect(not rig.visible and not rig.is_animating and rig.position.is_equal_approx(expected_rest_position), "player hand retreats to its durable lower-right rest position")
	_expect(rig.position.x > rig.get_viewport_rect().size.x and rig.position.y > rig.get_viewport_rect().size.y, "player hand rests fully beyond the viewport's right and bottom edges")
	_expect(pawn_view.position == view.get_piece_rest_position(pawn_view, Vector2i(4, 0)) and pawn_view.coordinate == Vector2i(4, 0), "hand-carried piece lands at its stored varied destination")
	_expect(model.current_turn == "black" and not model.action_in_progress, "hand animation completes before the player move changes turns")

	await _destroy_game(context.game)


func _test_player_hand_castling_presentation() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var view: ChessBoardView = context.view
	var rig: ChessHandRig = view.player_hand_rig
	var king := ClassicKing.new("white", Vector2i(7, 4))
	var rook := Rook.new("white", Vector2i(7, 7))
	_reset_battle(model, controller, [king, rook])
	rig.approach_duration = 0.01
	rig.grasp_hold_duration = 0.01
	rig.carry_duration = 0.01
	rig.jump_carry_duration = 0.01
	rig.release_hold_duration = 0.01
	rig.retreat_duration = 0.01

	var carry_paths: Array[StringName] = []
	var observation := {"castle_commits": 0, "rook_released": false, "hand_visible_after_rook": false, "rook_released_before_king": false, "completion_count": 0}
	model.piece_castling_committed.connect(func(_king: KingPiece, _rook: ModelPiece, _king_from: Vector2i, _king_to: Vector2i, _rook_from: Vector2i, _rook_to: Vector2i, _presentation): observation.castle_commits += 1)
	rig.carry_path_started.connect(func(path: StringName): carry_paths.append(path))
	rig.piece_released.connect(
		func(piece_node: Node2D):
			if piece_node.model == rook:
				observation.rook_released = true
				observation.hand_visible_after_rook = rig.visible
	)
	var magic := context.adapter.king_magic_controllers[king] as ChessKingMagicController
	magic.king_move_released.connect(func(): observation.rook_released_before_king = observation.rook_released, CONNECT_ONE_SHOT)
	rig.move_animation_finished.connect(func(): observation["completion_count"] += 1)

	controller.select_piece(king)
	await controller._on_square_clicked(Vector2i(7, 6))

	_expect(observation.castle_commits == 1, "castling commits one atomic compound presentation")
	_expect(carry_paths == [&"slide"], "castling moves the king magically and hand-carries only the rook")
	_expect(observation.rook_released and observation.hand_visible_after_rook and observation.rook_released_before_king, "castling places the rook first and keeps its hand on-board for the King gesture")
	_expect(observation.completion_count == 1, "the combined rook placement and magical King gesture complete as one hand visit")
	_expect(rig.position.is_equal_approx(rig._offscreen_rest_position(view.get_world_scale() * rig.art_scale_multiplier)), "castling retreats only after the magical King gesture")
	_expect(model.board[7][6] == king and model.board[7][5] == rook, "magical castling lands both pieces on their final squares")

	await _destroy_game(context.game)


func _test_player_hand_promotion_presentation() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var adapter: ChessPresentationAdapter = context.adapter
	var view: ChessBoardView = context.view
	var rig: ChessHandRig = view.player_hand_rig
	var pawn := Pawn.new("white", Vector2i(1, 0))
	var black_king := ClassicKing.new("black", Vector2i(7, 7))
	_reset_battle(model, controller, [pawn, black_king])
	var promotion_ui := {"options": [], "buttons": 0}
	model.promotion_selection_requested.connect(func(_pawn, options):
		promotion_ui.options = options.duplicate()
		var panel := context.game.get_node_or_null("LunacyLayer/LunacyUI/PromotionPanel") as PanelContainer
		if panel != null and panel.get_child_count() == 1: promotion_ui.buttons = panel.get_child(0).get_child_count()
		model.call_deferred("submit_promotion_selection", &"queen")
	, CONNECT_ONE_SHOT)
	rig.approach_duration = 0.01
	rig.grasp_hold_duration = 0.01
	rig.carry_duration = 0.01
	rig.release_hold_duration = 0.01
	rig.retreat_duration = 0.01

	var grabbed_types: Array[String] = []
	var released_types: Array[String] = []
	rig.piece_grabbed.connect(func(piece_node: Node2D): grabbed_types.append(piece_node.model.type))
	rig.piece_released.connect(func(piece_node: Node2D): released_types.append(piece_node.model.type))

	controller.select_piece(pawn)
	await controller._on_square_clicked(Vector2i(0, 0))
	var queen: ModelPiece = model.board[0][0]
	var queen_view := adapter.get_piece_view(queen) as Node2D
	_expect(queen is Queen and is_instance_valid(queen_view) and queen_view.visible, "promotion leaves a visible Queen on the destination square")
	_expect(promotion_ui.options == [&"queen", &"rook", &"bishop", &"knight"] and promotion_ui.buttons == 4, "promotion presents all four choices in the shared selection UI")
	_expect(grabbed_types == ["pawn", "queen"], "promotion carries the pawn directly offscreen before grabbing its Queen replacement")
	_expect(released_types == ["pawn", "queen"], "promotion releases the pawn offscreen and releases the Queen on the board")
	_expect(not rig.visible and not rig.is_animating, "the promotion exchange finishes before the hand becomes idle")
	_expect(model.current_turn == "black" and not model.action_in_progress, "the promotion exchange finishes before the turn changes")

	await _destroy_game(context.game)


func _test_diegetic_king_cooldown_presentation() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var adapter: ChessPresentationAdapter = context.adapter
	var board: ChessBoardView = context.view
	var king := ArakneKing.new("white", Vector2i(4, 4))
	var target := Pawn.new("black", Vector2i(3, 4))
	king.set_cooldown(3)
	_reset_battle(model, controller, [king, target])
	var magic := adapter.get_king_magic_controller("white")
	var cooldown: ChessKingCooldownPresentation = magic.cooldown_presentation
	_expect(cooldown.authoritative_count == 3 and cooldown.active_mote_count() == 3 and cooldown.absorbing_mote_count() == 0, "an initialized cooldown constructs its dormant motes without fake transitions")
	_expect(not cooldown.initial_release_pending and cooldown.release_players.size() == 4 and cooldown.absorption_players.size() == 4, "a playable King releases its initial cooldown through overlapping audio pools")
	_expect(cooldown.profile.release_sound.resource_path.ends_with("mote_release.wav") and cooldown.profile.absorption_sound.resource_path.ends_with("mote_absorption.wav") and cooldown.profile.completion_sound.resource_path.ends_with("mote_final.wav"), "the universal cooldown profile assigns all three authored mote sounds")
	var waiting_mote := cooldown.motes[2] as ChessCooldownMote2D
	_expect(waiting_mote.motion_state == ChessCooldownMote2D.MotionState.WAITING_RELEASE and not waiting_mote.visible and waiting_mote.position.is_equal_approx(cooldown._absorption_anchor_position()) and is_equal_approx(waiting_mote.transition_delay, cooldown.profile.release_stagger * 2.0), "initial motes wait at the absorption anchor with the authored release stagger")
	cooldown._play_absorption(2)
	_expect(is_equal_approx(cooldown.absorption_players[0].pitch_scale, pow(2.0, -2.0 / 12.0)), "ordinary mote absorption drops one semitone per remaining cooldown turn")
	var first_mote := cooldown.motes[0] as ChessCooldownMote2D
	var expected_white := Color(1.0, 1.0, 1.0, cooldown.profile.mote_opacity)
	var expected_charged := first_mote.color
	expected_charged.a *= cooldown.profile.mote_opacity
	_expect(first_mote.modulate.is_equal_approx(expected_white), "orbiting cooldown motes remain white")
	first_mote.set_visual_charge(1.0)
	_expect(first_mote.modulate.is_equal_approx(expected_charged), "a fully charged absorbing mote reaches the King aura color")
	first_mote.set_visual_charge(0.0)

	king.set_cooldown(2)
	_expect(cooldown.authoritative_count == 2 and cooldown.active_mote_count() == 2 and cooldown.absorbing_mote_count() == 1, "a cooldown reduction immediately reconciles its authoritative count and begins one absorption")
	king.set_cooldown(0)
	_expect(cooldown.authoritative_count == 0 and cooldown.absorbing_mote_count() > 0 and is_equal_approx(magic.king_aura.particle_power, cooldown.resting_particles), "direct reduction to zero keeps the aura resting while motes are still absorbing")
	for _frame in range(120):
		if cooldown.absorbing_mote_count() == 0:
			break
		await get_tree().process_frame
	_expect(cooldown.absorbing_mote_count() == 0 and magic.king_aura.particle_power >= cooldown.profile.ready_particle_power, "the ready aura begins when the final mote reaches the King")
	king.set_cooldown(5)
	king.set_cooldown(2)
	king.set_cooldown(4)
	_expect(cooldown.active_mote_count() == 4, "rapid overlapping cooldown changes reconcile immediately to the newest count")

	king.set_cooldown(0)
	await controller._on_square_clicked(king.coordinate)
	_expect(controller.selected_piece == king and cooldown.absorbing_mote_count() > 0 and cooldown.selection_orb.visible, "a model-ready King remains selectable and shows its orb while the aura awaits final mote absorption")
	await controller._on_square_clicked(king.coordinate)
	_expect(controller.active_ability_selected and controller.active_king == king and not cooldown.selection_orb.visible, "clicking the selected King's square again enters existing ability targeting")
	controller.deselect_active_ability(true)
	_expect(king.current_cooldown == 0, "opening and cancelling ability targeting does not consume the ability")

	king.set_cooldown(3)
	var king_view := adapter.get_piece_view(king) as PieceView
	var mote := cooldown.motes[0] as ChessCooldownMote2D
	var old_mote_position := mote.position
	king_view.position += Vector2(180.0, -80.0)
	await get_tree().process_frame
	_expect(mote.position.distance_to(old_mote_position) < 100.0, "motes trail a moving King instead of inheriting its transform rigidly")
	for _frame in range(180): await get_tree().process_frame
	_expect(mote.position.distance_to(cooldown._desired_position(mote)) < 24.0, "trailing motes catch up and settle near their moving orbit targets")

	await _destroy_game(context.game)


func _test_arakne_staged_skitter_presentation() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var arakne := ArakneKing.new("white", Vector2i(4, 4))
	var black_king := ClassicKing.new("black", Vector2i(0, 0))
	_reset_battle(model, controller, [arakne, black_king])
	var magic: ChessKingMagicController = context.adapter.get_king_magic_controller("white")
	magic.profile.movement_profile.hand_approach_duration = 0.01
	magic.profile.movement_profile.gesture_lock_duration = 0.0
	magic.profile.movement_profile.gesture_duration = 0.01
	magic.profile.movement_profile.king_move_delay = 0.0
	magic.profile.movement_profile.travel_duration = 0.15
	magic.profile.movement_profile.settle_duration = 0.0
	_expect(context.adapter.arakne_skitter_sound.resource_path.ends_with("arakne_skitter.wav"), "the composed battle assigns Arakne's authored Skitter sound")
	var placeholder_sound := AudioStreamWAV.new()
	context.adapter.arakne_skitter_sound = placeholder_sound
	var landed_view_coordinates: Array[Vector2i] = []
	var gesture_commands := {"count": 0}
	var skitter_visual := {"started": false, "scale_delta": 0.0, "rotation_delta": 0.0}
	var arakne_view := context.adapter.get_piece_view(arakne) as PieceView
	var authored_scale := arakne_view.scale
	var authored_rotation := arakne_view.rotation
	magic.hand_command_reached.connect(func(): gesture_commands.count += 1)
	model.skitter_step_started.connect(func(_piece, _from, _to): skitter_visual.started = true)
	model.piece_landed.connect(func(piece, _from, _to, _gate):
		if piece == arakne:
			var piece_view := context.adapter.get_piece_view(piece) as PieceView
			landed_view_coordinates.append(piece_view.coordinate))
	controller.select_piece(arakne)
	await controller._on_square_clicked(Vector2i(4, 5))
	var expected_staged_targets: Array = [Vector2i(4, 5)]
	expected_staged_targets.append_array(arakne.get_skitter_destinations(Vector2i(4, 5)))
	_expect(controller.legal_moves == expected_staged_targets, "Skitter staging keeps the legal one-step stop highlighted beside second-step destinations")
	controller._on_square_clicked(Vector2i(3, 6))
	while model.action_in_progress:
		if skitter_visual.started:
			skitter_visual.scale_delta = maxf(skitter_visual.scale_delta, arakne_view.scale.distance_to(authored_scale))
			skitter_visual.rotation_delta = maxf(skitter_visual.rotation_delta, absf(arakne_view.rotation - authored_rotation))
		await get_tree().process_frame
	_expect(landed_view_coordinates == [Vector2i(4, 5), Vector2i(3, 6)], "Skitter completes and presents its intermediate landing before its final landing")
	_expect(gesture_commands.count == 1, "one magical hand swipe commands both Skitter movement steps")
	_expect(skitter_visual.scale_delta > 0.01 and skitter_visual.rotation_delta > 0.005, "the gesture-free second step visibly squashes and twitches during its zigzag burst")
	_expect(arakne_view.scale.is_equal_approx(authored_scale) and is_equal_approx(arakne_view.rotation, authored_rotation), "Skitter restores Arakne's authored transform after the burst")
	_expect(context.adapter.skitter_sound_player.stream == placeholder_sound, "Skitter's second step invokes its optional presentation sound hook")
	_expect(model.board[3][6] == arakne and not model.action_in_progress, "presented Skitter resolves as one completed action at its final square")
	await _destroy_game(context.game)


func _test_player_hand_capture_presentation() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var rig: Node2D = context.view.get_node("NearHandRig")
	var sound_set := _make_test_hand_sound_set()
	var board_sound_set := _make_test_board_sound_set()
	var test_hand_style: ChessHandStyle = rig.hand_style.duplicate()
	test_hand_style.sounds = sound_set
	rig.set_hand_style(test_hand_style)
	rig.set_board_sound_set(board_sound_set)
	for property_name in ["approach_duration", "grasp_hold_duration", "capture_approach_duration", "capture_swipe_duration", "capture_placement_duration", "release_hold_duration", "retreat_duration"]:
		rig.set(property_name, 0.01)

	var rook := Rook.new("white", Vector2i(4, 0))
	var bishop := Bishop.new("black", Vector2i(5, 0))
	_reset_battle(model, controller, [rook, bishop])
	var bishop_view: Node2D = context.adapter.get_piece_view(bishop)
	var observation := {"hand_completions": 0, "grips_aligned": false, "defender_occluded": false, "thumb_above_pre_swipe_defender": false}
	var capture_stages: Array[StringName] = []
	var capture_poses: Array[StringName] = []
	var removal_timeline: Array[String] = []
	rig.pose_changed.connect(func(pose: StringName): capture_poses.append(pose))
	rig.move_animation_finished.connect(
		func():
			observation["hand_completions"] += 1
			removal_timeline.append("hand_finished")
	)
	model.piece_destroyed.connect(
		func(piece: ModelPiece):
			if piece == bishop:
				removal_timeline.append("defender_destroyed")
	)
	rig.piece_grabbed.connect(
		func(piece: Node2D):
			if piece.model == rook:
				observation["defender_occluded"] = bishop_view.z_index > rig.get_node("GripFront").z_index and bishop_view.z_index < rig.get_node("ArmForeground").z_index
	)
	rig.capture_stage_changed.connect(
		func(stage: StringName):
			capture_stages.append(stage)
			if stage == &"swipe":
				observation["thumb_above_pre_swipe_defender"] = rig.get_node("GripFront").z_index > bishop_view.z_index
			if stage == &"exit":
				_expect(bishop_view.get_parent() == rig.get_node("CapturedPiecePivot"), "captured piece remains attached while the hand exits")
				_expect(
				rig.get_node("ArmForeground").texture == test_hand_style.closed_arm_foreground
				and rig.get_node("GripBack").texture == test_hand_style.closed_grip_back
				and rig.get_node("GripFront").texture == test_hand_style.closed_grip_front,
					"capture withdrawal keeps all three hand layers in the closed pose"
				)
				var moving_view: Node2D = context.adapter.get_piece_view(rook)
				_expect(moving_view.get_parent() == context.view.get_node("Pieces") and moving_view.position == context.view.get_piece_rest_position(moving_view, Vector2i(5, 0)), "attacker is released at its varied resting position before the closed hand withdraws")
	)
	rig.captured_piece_grabbed.connect(
		func(piece: Node2D):
			var moving_view: Node2D = context.adapter.get_piece_view(rook)
			observation["grips_aligned"] = piece.get_grip_anchor().global_position.is_equal_approx(moving_view.get_grip_anchor().global_position)
			observation["clack_vfx"] = _count_children_named(context.view, &"CaptureClackEffect") == 1
			_expect(rig.get_node("CapturePickupSound").stream == board_sound_set.default_capture_pickup, "the board's default capture pickup sounds at the instant the defender attaches")
			_expect(piece.get_parent() == rig.get_node("CapturedPiecePivot"), "captured piece is attached to its hand-rig pivot")
			_expect(rig.get_node("CapturedPiecePivot").z_index > rig.get_node("PieceSlot").z_index, "captured piece renders in front of the attacking piece")
			_expect(rig.depth_state == ChessHandRig.DepthState.GROUNDED, "capture swipe holds the layered rig in the defender's grounded row band")
	)

	controller.select_piece(rook)
	await controller._on_square_clicked(bishop.coordinate)
	await get_tree().process_frame

	var rook_view: Node2D = context.adapter.get_piece_view(rook)
	_expect(observation["hand_completions"] == 1, "player lethal capture reuses one ordinary hand-carry sequence")
	_expect(rig.position.is_equal_approx(rig._offscreen_rest_position(context.view.get_world_scale() * rig.art_scale_multiplier)), "capture retreats to the shared lower-right hand rest position")
	_expect(rig.get_node("GrabSound").stream == sound_set.grab and rig.get_node("PlaceSound").stream == board_sound_set.default_place and rig.get_node("ReleaseSound").stream == sound_set.release, "captures combine race-specific hand sounds with the board's default placement sound")
	_expect(rig.get_node("SlideSound").stream == null, "jumping capture movement does not play a slide sound")
	_expect(capture_stages == [&"initiation", &"swipe", &"placement", &"exit"], "player capture runs initiation, swipe, placement, and exit in order")
	_expect(capture_poses == [&"open", &"closed"], "player capture opens for approach, closes on pickup, and stays closed through withdrawal")
	_expect(observation["defender_occluded"], "a defender directly below the attacker retains natural occlusion during the initial attacker pickup")
	_expect(observation["thumb_above_pre_swipe_defender"], "near thumb settles above the waiting defender before the capture swipe begins")
	_expect(observation["grips_aligned"], "capture swipe stacks attacker and defender grip anchors at pickup")
	_expect(observation.get("clack_vfx", false), "ordinary capture pickup emits the shared clack burst without duplicating its existing sound")
	_expect(is_equal_approx(rad_to_deg(rig.get_node("CapturedPiecePivot").rotation), rig.captured_piece_rotation_degrees), "captured piece finishes at its configured carry angle")
	_expect(model.board[5][0] == rook and rook_view.position == context.view.get_piece_rest_position(rook_view, Vector2i(5, 0)), "hand-carried attacker occupies the captured piece's square at its varied resting position")
	_expect(removal_timeline == ["defender_destroyed", "hand_finished"], "captured defender becomes authoritatively destroyed at pickup while its view remains through hand retreat")
	_expect(context.adapter.get_piece_view(bishop) == null and not is_instance_valid(bishop_view), "captured defender is silently removed after leaving the viewport")
	_expect(_count_children_named(context.view, &"Explosion") == 0, "hand-carried defender does not spawn a capture explosion")

	await _destroy_game(context.game)


func _test_surrounded_knight_depth_presentation() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var view: ChessBoardView = context.view
	var rig: ChessHandRig = view.near_hand_rig
	for property_name in ["approach_duration", "grasp_hold_duration", "jump_carry_duration", "release_hold_duration", "retreat_duration"]:
		rig.set(property_name, 0.01)
	rig.jump_carry_duration = 0.12
	var knight := Knight.new("white", Vector2i(4, 3))
	var origin_nearer_queen := Queen.new("black", Vector2i(5, 3))
	var destination_nearer_queen := Queen.new("black", Vector2i(3, 4))
	var closer_rook := Rook.new("black", Vector2i(6, 3))
	_reset_battle(model, controller, [knight, origin_nearer_queen, destination_nearer_queen, closer_rook])
	var stationary_views: Array[Node2D] = [
		context.adapter.get_piece_view(origin_nearer_queen),
		context.adapter.get_piece_view(destination_nearer_queen),
		context.adapter.get_piece_view(closer_rook),
	]
	var natural_depths: Array[int] = []
	for piece_view in stationary_views:
		natural_depths.append(piece_view.z_index)
	var observed := {"origin_grounded": false, "destination_grounded": false, "elevated": false, "grounded_at_jump_start": false, "grounded_before_contact": false}
	var knight_view: Node2D = context.adapter.get_piece_view(knight)
	var origin_position := knight_view.position
	var origin_contact := view.to_local(knight_view.get_grip_anchor().global_position)
	var destination_contact := origin_contact + view.grid_to_screen(2, 4) - origin_position
	rig.carry_path_started.connect(
		func(path: StringName):
			if path == ChessHandRig.CARRY_PATH_JUMP:
				observed["grounded_at_jump_start"] = rig.depth_state == ChessHandRig.DepthState.GROUNDED
	)
	rig.piece_grabbed.connect(
		func(_piece: Node2D):
			observed["origin_grounded"] = (
				rig.depth_state == ChessHandRig.DepthState.GROUNDED
				and rig.grip_front_sprite.z_index < stationary_views[0].z_index
				and stationary_views[0].z_index < rig.arm_foreground_sprite.z_index
			)
	)
	rig.depth_state_changed.connect(
		func(state: ChessHandRig.DepthState, base_depth: int):
			if state == ChessHandRig.DepthState.ELEVATED:
				observed["elevated"] = rig.piece_slot.z_index > 7 * ChessBoardView.BOARD_DEPTH_STRIDE
			elif observed["elevated"] and base_depth == view.get_piece_depth(Vector2i(2, 4)):
				observed["grounded_before_contact"] = not rig.position.is_equal_approx(destination_contact)
	)
	rig.piece_released.connect(
		func(_piece: Node2D):
			observed["destination_grounded"] = (
				rig.depth_state == ChessHandRig.DepthState.GROUNDED
				and rig.grip_front_sprite.z_index < stationary_views[1].z_index
				and stationary_views[1].z_index < rig.arm_foreground_sprite.z_index
			)
	)
	controller.select_piece(knight)
	await controller._on_square_clicked(Vector2i(2, 4))
	_expect(observed["origin_grounded"] and observed["destination_grounded"], "surrounded knight grounds its thumb beneath the naturally nearer tall piece at pickup and landing")
	_expect(observed["grounded_at_jump_start"], "knight remains row-sorted when its jump begins instead of popping immediately into foreground")
	_expect(observed["elevated"], "jumping knight and grip enter the foreground band during the arc")
	_expect(observed["grounded_before_contact"], "descending knight returns to destination-row depth before reaching its exact landing contact")
	for index in range(stationary_views.size()):
		_expect(stationary_views[index].z_index == natural_depths[index], "surrounding tall piece %d keeps its natural board depth through the knight jump" % index)
	await _destroy_game(context.game)


func _make_test_hand_sound_set() -> ChessHandSoundSet:
	var sound_set := ChessHandSoundSet.new()
	sound_set.grab = AudioStreamWAV.new()
	sound_set.grab_volume_db = -7.0
	sound_set.grab_pitch_variation = 0.08
	sound_set.release = AudioStreamWAV.new()
	sound_set.release_volume_db = -7.0
	sound_set.release_pitch_variation = 0.08
	return sound_set


func _make_test_board_sound_set() -> ChessBoardSoundSet:
	var sound_set := ChessBoardSoundSet.new()
	sound_set.default_capture_pickup = AudioStreamWAV.new()
	sound_set.default_place = AudioStreamWAV.new()
	sound_set.default_slide = AudioStreamWAV.new()
	sound_set.volume_db = -5.0
	sound_set.pitch_variation = 0.04
	return sound_set


func _test_active_bone_pawn_summon_presentation() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var necromancer := NecromancerKing.new("white", Vector2i(7, 4))
	necromancer.set_cooldown(0)
	var pawn := Pawn.new("white", Vector2i(6, 0))
	_reset_battle(model, controller, [necromancer, pawn])
	var observation := {"summoned_count": 0}
	model.piece_summoned.connect(
		func(piece: ModelPiece, _completion: CompletionGate):
			if piece is BonePawn:
				observation["summoned_count"] += 1
	)
	var target: Vector2i = necromancer.get_active_ability_targets()[0]
	await model.submit_active_ability(necromancer, target)
	await get_tree().process_frame

	var summoned_piece: ModelPiece = model.board[target.x][target.y]
	var piece_node: Node2D = context.adapter.get_piece_view(summoned_piece)
	_expect(summoned_piece is BonePawn and observation["summoned_count"] == 1, "active ability emits one Bone Pawn summon presentation event")
	_expect(piece_node.position == context.view.grid_to_screen(target.x, target.y), "summoned Bone Pawn settles exactly on its square")
	var summoned_sprite := piece_node.get_node("Sprite2D") as Sprite2D
	_expect(summoned_sprite.texture.resource_path == "res://assets/pieces/special/white_bone_pawn.png", "summoned White Bone Pawn resolves its authored special-piece art")
	_expect(summoned_sprite.material == null, "summoned White Bone Pawn remains exempt from the standard palette shader")
	_expect(_count_summon_portals(context.view) == 0, "active summon portal cleans itself up")
	_expect(not model.action_in_progress, "active summon animation completes before action resolution ends")

	await _destroy_game(context.game)


func _test_default_initialization_and_normal_move() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller

	_expect(_count_board_pieces(model) == 32, "default board contains 32 pieces")
	_expect(model.current_turn == "white", "default battle starts with White")
	_expect(model.get_king("white") != null, "default board has a White king")
	_expect(model.get_king("black") != null, "default board has a Black king")
	var white_king := model.get_king("white") as KingPiece
	var black_king := model.get_king("black") as KingPiece
	_expect(white_king.current_cooldown == white_king.base_cooldown and not white_king.is_active_ability_ready(), "White active ability starts on its authored cooldown")
	_expect(black_king.current_cooldown == black_king.base_cooldown and not black_king.is_active_ability_ready(), "Black active ability starts on its authored cooldown")

	var pawn: ModelPiece = model.board[6][0]
	var legal_moves := model.get_legal_moves(pawn)
	_expect(Vector2i(5, 0) in legal_moves, "unmoved White pawn can advance one square")
	_expect(Vector2i(4, 0) in legal_moves, "unmoved White pawn can advance two clear squares")

	await model.move_piece(pawn, Vector2i(4, 0))
	_expect(model.board[4][0] == pawn and model.board[6][0] == null, "normal move updates authoritative board state")
	_expect(pawn.coordinate == Vector2i(4, 0) and pawn.has_moved, "normal move updates piece state")
	_expect(model.last_move.get("piece") == pawn, "normal move records its piece")
	_expect(model.last_move.get("from") == Vector2i(6, 0), "normal move records its origin")
	_expect(model.last_move.get("to") == Vector2i(4, 0), "normal move records its destination")
	_expect(model.current_turn == "black", "resolved normal move switches the turn")
	_expect(not model.action_in_progress, "resolved normal move closes the action")
	_expect(not controller.is_input_locked, "resolved normal move unlocks ordinary input")
	_expect(context.game.control_mode == ChessGame.ControlMode.PLAYER_VS_PLAYER, "test battle is configured for two players")
	_expect(controller.is_player_controlled("white") and controller.is_player_controlled("black"), "two-player mode leaves both colors player-controlled")
	_expect(not context.game.white_cpu_player.is_enabled and not context.game.black_cpu_player.is_enabled, "two-player mode disables both CPU clients")
	var pawn_view: Node = context.adapter.get_piece_view(pawn)
	_expect(is_instance_valid(pawn_view), "presentation maps the moved pawn to a View node")
	_expect(pawn_view.coordinate == Vector2i(4, 0), "movement animation leaves the View node at the destination")
	await get_tree().process_frame
	_expect(model.current_turn == "black", "two-player mode does not automatically take Black's turn")
	controller.select_piece(model.board[1][0])
	_expect(controller.selected_piece == model.board[1][0], "two-player mode still permits Black Controller selection")

	await _destroy_game(context.game)


func _test_ai_configuration_and_turns() -> void:
	var white_player_context := await _create_game(ChessGame.ControlMode.PLAYER_VS_CPU, "white")
	var white_player_model: ChessBoardModel = white_player_context.model
	var white_player_controller: ChessBoardController = white_player_context.controller
	_expect(white_player_controller.is_player_controlled("white") and not white_player_controller.is_player_controlled("black"), "White-player game assigns Controller ownership to White")
	_expect(not white_player_context.game.white_cpu_player.is_enabled and white_player_context.game.black_cpu_player.is_enabled, "White-player game enables only the Black CPU")
	_expect(white_player_context.view.viewing_color == "white", "White-player game uses White board perspective")
	white_player_controller.select_piece(white_player_model.board[1][0])
	_expect(white_player_controller.selected_piece == null, "Controller cannot select a CPU-owned piece")
	var black_cpu_actions := {"count": 0}
	white_player_model.action_started.connect(
		func(color: String):
			if color == "black":
				black_cpu_actions["count"] += 1
	)
	await white_player_model.submit_move(white_player_model.board[6][0], Vector2i(4, 0))
	await _wait_for_idle_turn(white_player_model, "white")
	_expect(black_cpu_actions["count"] == 1, "Black CPU acts after the human action resolves")
	await _destroy_game(white_player_context.game)

	var black_player_context := await _create_game(ChessGame.ControlMode.PLAYER_VS_CPU, "black")
	var black_player_model: ChessBoardModel = black_player_context.model
	var black_player_controller: ChessBoardController = black_player_context.controller
	await _wait_for_idle_turn(black_player_model, "black")
	_expect(not black_player_controller.is_player_controlled("white") and black_player_controller.is_player_controlled("black"), "Black-player game assigns Controller ownership to Black")
	_expect(black_player_context.game.white_cpu_player.is_enabled and not black_player_context.game.black_cpu_player.is_enabled, "Black-player game enables only the White CPU")
	_expect(black_player_context.view.viewing_color == "black", "Black-player game uses Black board perspective")
	_expect(black_player_model.current_turn == "black" and not black_player_model.action_in_progress, "White CPU takes the opening turn before the Black player")
	black_player_context.game._on_battle_finished("black")
	_expect(black_player_context.game.completed_player_result == "win", "Black victory maps to a Black player's win")
	await _destroy_game(black_player_context.game)

	var zero_game := CHESS_GAME_SCENE.instantiate()
	zero_game.play_opening_presentation = false
	zero_game.control_mode = ChessGame.ControlMode.CPU_VS_CPU
	add_child(zero_game)
	var zero_model: ChessBoardModel = zero_game.get_node("ChessModel")
	var zero_controller: ChessBoardController = zero_game.get_node("ChessController")
	var white_cpu: ChessCpuPlayer = zero_game.get_node("WhiteCpuPlayer")
	var black_cpu: ChessCpuPlayer = zero_game.get_node("BlackCpuPlayer")
	var zero_action_owners: Array[String] = []
	zero_model.action_started.connect(
		func(color: String):
			zero_action_owners.append(color)
			if zero_action_owners.size() == 2:
				white_cpu.is_enabled = false
				black_cpu.is_enabled = false
	)
	await _wait_for_action_count(zero_action_owners, 2)
	await _wait_for_idle_turn(zero_model, "white")
	_expect(zero_controller.player_controlled_colors.is_empty(), "CPU-vs-CPU mode gives the Controller no colors")
	_expect(zero_action_owners == ["white", "black"], "CPU-vs-CPU mode alternates White then Black")
	_expect(white_cpu.controlled_color == "white" and black_cpu.controlled_color == "black", "CPU-vs-CPU assigns one shared-script instance to each color")
	await _destroy_game(zero_game)


func _test_black_view_hand_presentation() -> void:
	var context := await _create_game(ChessGame.ControlMode.PLAYER_VS_PLAYER, "black")
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var rig: ChessHandRig = context.view.near_hand_rig
	var far_rig: ChessHandRig = context.view.far_hand_rig
	far_rig._set_grounded_depth(40)
	_expect(
		far_rig.grip_back_sprite.z_index < 50
		and 50 < far_rig.grip_front_sprite.z_index
		and far_rig.grip_front_sprite.z_index < far_rig.arm_foreground_sprite.z_index,
		"Hood grounds its back/thumb layer while keeping foreground fingers and arm above nearer board pieces"
	)
	far_rig._set_elevated_depth()
	far_rig.has_approach_preview = true
	far_rig.approach_preview_start = Vector2.ZERO
	far_rig.approach_preview_target = Vector2(100.0, 100.0)
	far_rig.approach_preview_world_scale = 1.0
	far_rig.approach_preview_progress = 0.5
	far_rig._refresh_live_approach()
	var expected_far_approach := ChessHandRig.calculate_bezier_position(
		Vector2.ZERO,
		Vector2.ZERO.lerp(Vector2(100.0, 100.0), far_rig.approach_departure_progress) + Vector2.UP * far_rig.approach_departure_lift,
		Vector2(100.0, 100.0) + Vector2(-far_rig.approach_arrival_handle.x, far_rig.approach_arrival_handle.y),
		Vector2(100.0, 100.0),
		0.5
	)
	_expect(far_rig.position.is_equal_approx(expected_far_approach), "Far approach mirrors its horizontal handle while preserving upward lift")
	var jump_midpoint := ChessHandRig.calculate_jump_position(Vector2.ZERO, Vector2(100.0, 100.0), 0.5, 32.0)
	_expect(jump_midpoint.y < 50.0, "shared jump and capture arcs bow upward away from the board")
	for hand_rig in [rig, far_rig]:
		for property_name in ["approach_duration", "grasp_hold_duration", "carry_duration", "jump_carry_duration", "release_hold_duration", "retreat_duration"]:
			hand_rig.set(property_name, 0.01)
	var grabbed_colors: Array[String] = []
	var far_grabbed_colors: Array[String] = []
	far_rig.piece_grabbed.connect(func(piece: Node2D): far_grabbed_colors.append(piece.model.color))
	rig.piece_grabbed.connect(
		func(piece: Node2D):
			grabbed_colors.append(piece.model.color)
			if piece.model.color == "black":
				var nearer_black_rook: Node2D = context.adapter.get_piece_view(model.board[0][0])
				_expect(context.view.get_piece_directly_toward_viewer(Vector2i(1, 0)) == nearer_black_rook, "Black perspective identifies the rotated same-file piece one displayed row nearer")
				_expect(nearer_black_rook.z_index > rig.grip_front_sprite.z_index, "Black perspective keeps the direct lower piece over the closed front grip throughout the hand visit")
				_expect(rig.arm_foreground_sprite.z_index > nearer_black_rook.z_index, "the foreground arm remains above the promoted Black lower piece")
	)
	await controller._on_square_clicked(Vector2i(6, 0))
	await controller._on_square_clicked(Vector2i(5, 0))
	_expect(grabbed_colors.is_empty() and far_grabbed_colors == ["white"], "White movement uses the far Hood seat from Black perspective")
	_expect(far_rig.seat == ChessHandRig.Seat.FAR and far_rig.hand_style.open_arm_foreground.resource_path.ends_with("hood_open_arm_foreground.png"), "Far seat owns the Hood hand style independently of army color")
	await controller._on_square_clicked(Vector2i(1, 0))
	await controller._on_square_clicked(Vector2i(2, 0))
	_expect(grabbed_colors == ["black"], "Black movement uses the near Skeleton seat from Black perspective")
	_expect(context.adapter.get_piece_view(model.board[0][0]).z_index == context.view.get_piece_depth(Vector2i(0, 0)), "Black lower-piece depth restores after the hand retreats")
	await _destroy_game(context.game)


func _test_nonlethal_attack_presentation() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var rig: ChessHandRig = context.view.player_hand_rig
	var rook := Rook.new("white", Vector2i(4, 0))
	var minotaur := MinotaurKing.new("black", Vector2i(4, 4))
	_reset_battle(model, controller, [rook, minotaur])
	var rook_view: Node = context.adapter.get_piece_view(rook)
	var minotaur_view: Node = context.adapter.get_piece_view(minotaur)
	var hp_bar = minotaur_view.get_node("HpBar")
	var original_position: Vector2 = rook_view.position
	var initial_displayed_hp: int = hp_bar.current_hp
	rig.approach_duration = 0.01
	rig.grasp_hold_duration = 0.01
	rig.attack_slam_duration = 0.01
	rig.attack_rebound_duration = 0.01
	rig.retreat_duration = 0.01
	var observation := {"attack_events": 0, "action_open": false, "gate_pending": false, "grabbed": false, "released": false, "visuals_delayed": false, "visuals_at_contact": false, "reaction_delayed": false, "reaction_at_contact": false}
	var carry_paths: Array[StringName] = []
	model.piece_attack_committed.connect(
		func(piece: ModelPiece, defender: ModelPiece, from: Vector2i, to: Vector2i, gate: CompletionGate):
			if piece == rook and defender == minotaur and from == Vector2i(4, 0) and to == Vector2i(4, 4):
				observation["attack_events"] += 1
				await get_tree().process_frame
				observation["action_open"] = model.action_in_progress
				observation["gate_pending"] = not gate.is_completed()
	)
	rig.piece_grabbed.connect(
		func(piece_node: Node2D):
			observation["grabbed"] = piece_node == rook_view and piece_node.get_parent() == rig.piece_slot
			observation["visuals_delayed"] = minotaur.current_hp < minotaur.max_hp and hp_bar.current_hp == initial_displayed_hp and _count_children_named(context.view, &"BloodSplatter") == 0
			observation["reaction_delayed"] = context.adapter.pending_damage_reactions.has(minotaur) and not context.adapter.reaction_sound_scheduled
	)
	rig.attack_contact.connect(
		func(piece_node: Node2D):
			observation["visuals_at_contact"] = piece_node == rook_view and hp_bar.current_hp == minotaur.current_hp and _count_children_named(context.view, &"BloodSplatter") == 1
			observation["reaction_at_contact"] = piece_node == rook_view and context.adapter.reaction_sound_scheduled and not context.adapter.pending_damage_reactions.has(minotaur)
	)
	rig.piece_released.connect(func(piece_node: Node2D): observation["released"] = piece_node == rook_view and piece_node.get_parent() == context.view.get_node("Pieces"))
	rig.carry_path_started.connect(func(path: StringName): carry_paths.append(path))

	controller.select_piece(rook)
	await controller._on_square_clicked(minotaur.coordinate)
	_expect(observation["attack_events"] == 1, "surviving-defender combat emits one presentation event")
	_expect(observation["action_open"] and observation["gate_pending"], "nonlethal attack animation runs inside the open Model action")
	_expect(observation["grabbed"] and observation["released"] and carry_paths == [&"slam"], "player ranged attack is carried through a hand-rig slam and rebound")
	_expect(observation["visuals_delayed"] and observation["visuals_at_contact"], "damage HP, splatter, and sound presentation begins when the hand-carried attacker contacts the king")
	_expect(observation["reaction_delayed"] and observation["reaction_at_contact"], "Retaliate feedback waits through hand approach and releases at Minotaur damage contact")
	_expect(minotaur.current_hp == minotaur.max_hp - rook.attack_power, "animated nonlethal attack applies damage")
	_expect(model.board[4][0] == rook and rook.coordinate == Vector2i(4, 0), "animated attacker remains on its Model square")
	_expect(rook_view.coordinate == Vector2i(4, 0), "attack animation does not change the PieceView coordinate")
	_expect(rook_view.position.is_equal_approx(original_position), "attack animation returns the PieceView to its original position")
	_expect(rig.position.is_equal_approx(rig._offscreen_rest_position(context.view.get_world_scale() * rig.art_scale_multiplier)), "ranged attack retreats to the shared lower-right hand rest position")
	_expect(model.current_turn == "black" and not model.action_in_progress, "turn completes after the attack returns")
	await _destroy_game(context.game)


func _test_regular_capture_lethal_king_hp_presentation() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var rook := Rook.new("white", Vector2i(4, 0))
	var minotaur := MinotaurKing.new("black", Vector2i(4, 4))
	minotaur.current_hp = rook.attack_power
	_reset_battle(model, context.controller, [rook, minotaur])
	var rook_view: Node2D = context.adapter.get_piece_view(rook)
	var minotaur_view: Node2D = context.adapter.get_piece_view(minotaur)
	var hp_bar = minotaur_view.get_node("HpBar")
	var death_profile: Resource = context.adapter.king_death_profile.duplicate(true)
	death_profile.death_sound = null
	death_profile.red_blink_count = 1
	death_profile.blink_on_duration = 0.01
	death_profile.blink_off_duration = 0.01
	death_profile.pre_death_hold_duration = 0.01
	death_profile.stone_fade_duration = 0.02
	death_profile.tremor_slowdown_duration = 0.01
	death_profile.result_delay = 0.03
	death_profile.rift_speed = 10000.0
	context.adapter.king_death_profile = death_profile
	var observation := {"hp_at_contact": -1}
	context.view.player_hand_rig.attack_contact.connect(func(piece_node: Node2D):
		if piece_node == rook_view:
			observation.hp_at_contact = hp_bar.current_hp
	)
	context.controller.select_piece(rook)
	await context.controller._on_square_clicked(minotaur.coordinate)
	_expect(observation.hp_at_contact == 0, "a regular piece's lethal King capture reduces the visible HP bar to zero at contact")
	await _destroy_game(context.game)


func _test_archer_volley_presentation() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var archer := ArcherKing.new("white", Vector2i(7, 7))
	var pieces: Array[ModelPiece] = [archer]
	for row in range(0, 3):
		for column in range(8):
			pieces.append(Pawn.new("black", Vector2i(row, column)))
	_reset_battle(model, context.controller, pieces)
	var archer_view := context.adapter.get_piece_view(archer) as PieceView
	_expect(archer_view.sprite.texture.resource_path == "res://assets/pieces/kings/white_archer.png", "Archer King uses its authored army-color artwork")
	archer.set_cooldown(0)
	model.set_archer_volley_random_seed(4404)
	var observation := {"launches": 0, "falls": 0, "markers": 0, "active_falls": 0, "max_falls": 0, "active_knockoffs": 0, "max_knockoffs": 0, "unfinished_at_destruction": 0, "presented_targets": []}
	context.adapter.archer_volley_projectile_presented.connect(func(phase: StringName, _index: int):
		if phase == &"launch": observation.launches += 1
		elif phase == &"fall": observation.falls += 1
	)
	context.view.child_entered_tree.connect(func(child: Node):
		if child is ChessCaptureClackEffect: observation.markers += 1
	)
	context.adapter.archer_volley_knockoff_state_changed.connect(func(_piece: ModelPiece, active: bool):
		observation.active_knockoffs += 1 if active else -1
		observation.max_knockoffs = maxi(observation.max_knockoffs, observation.active_knockoffs)
	)
	context.adapter.archer_volley_fall_state_changed.connect(func(active: bool):
		observation.active_falls += 1 if active else -1
		observation.max_falls = maxi(observation.max_falls, observation.active_falls)
	)
	context.adapter.archer_volley_target_presented.connect(func(target: Vector2i, _index: int): observation.presented_targets.append(target))
	model.piece_destroyed.connect(func(piece: ModelPiece):
		if piece.color == "black" and observation.active_knockoffs > 0:
			observation.unfinished_at_destruction += 1
	)
	await model.submit_active_ability(archer, archer.coordinate)
	_expect(observation.launches == 6, "Volley fires six arrows upward together in its launch phase")
	_expect(observation.falls == 6 and observation.markers == 6, "Volley drops six vertical arrows with Spike Burst hit markers")
	_expect(observation.max_falls >= 2 and observation.active_falls == 0, "Volley summons falling arrows in quick succession while earlier arrows remain onscreen")
	var presented_x_positions: Array = observation.presented_targets.map(func(target: Vector2i): return context.view.grid_to_screen(target.x, target.y).x)
	var presented_left_to_right := true
	for index in range(1, presented_x_positions.size()):
		presented_left_to_right = presented_left_to_right and presented_x_positions[index - 1] <= presented_x_positions[index]
	_expect(presented_left_to_right, "Volley presents its selected target squares from displayed left to right")
	_expect(observation.max_knockoffs >= 2 and observation.active_knockoffs == 0 and observation.unfinished_at_destruction == 0, "Volley knockoffs overlap independently and all clear the viewport before struck pieces are removed")
	await _destroy_game(context.game)


func _test_archer_sharpshooter_presentation() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var archer := ArcherKing.new("white", Vector2i(6, 1))
	var target := Pawn.new("black", Vector2i(3, 4))
	var black_pawn := Pawn.new("black", Vector2i(1, 0))
	_reset_battle(model, context.controller, [archer, target, black_pawn])
	var observation := {"projectiles": 0, "markers": 0, "hand_grabs": 0, "knockoffs": 0}
	context.view.child_entered_tree.connect(func(child: Node):
		if String(child.name).begins_with("ArcherSharpshooterArrow"): observation.projectiles += 1
		if child is ChessCaptureClackEffect: observation.markers += 1
	)
	context.view.player_hand_rig.piece_grabbed.connect(func(_piece: Node2D): observation.hand_grabs += 1)
	context.adapter.archer_volley_knockoff_state_changed.connect(func(piece: ModelPiece, active: bool):
		if piece == target and active: observation.knockoffs += 1
	)
	await model.submit_move(archer, target.coordinate)
	_expect(observation.projectiles == 0 and target.current_hp == 1, "Sharpshooter visibly draws before releasing its shot")
	await model.submit_move(black_pawn, Vector2i(2, 0))
	_expect(observation.projectiles == 1 and observation.markers == 1, "Sharpshooter reuses one Spike Burst projectile and hit marker")
	_expect(observation.hand_grabs == 0 and observation.knockoffs == 1, "Sharpshooter attacks without a hand and knocks a lethally struck piece off the board")
	await _destroy_game(context.game)


func _test_arakne_spike_burst() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var arakne := ArakneKing.new("white", Vector2i(4, 4))
	var target := MinotaurKing.new("black", Vector2i(3, 3))
	_reset_battle(model, context.controller, [arakne, target])
	var spike_profile := context.adapter.ability_presentations.find_profile(&"arakne_king", &"spike_burst") as ChessSpecialMovePresentationProfile
	var original_shot_interval := spike_profile.shot_interval
	spike_profile.shot_interval = 0.01
	var presentation_observation := {"committed_before_damage": false, "projectile_present_at_damage": false, "landed": 0, "damage_after_final": false, "max_in_flight": 0, "procedural_impact": false, "final_sound": &"", "splatter_present_at_damage": false}
	context.view.child_entered_tree.connect(func(child: Node):
		if child.get_script() == SPECIAL_MOVE_DIRECTOR:
			child.projectile_landed.connect(func(_index: int, _final: bool): presentation_observation.landed += 1)
			child.projectile_launched.connect(func(_index: int, _final: bool): presentation_observation.max_in_flight = maxi(presentation_observation.max_in_flight, context.view.find_children("*", "ChessProjectileEffect", true, false).size()))
			child.final_impact_sound_selected.connect(func(cue: StringName): presentation_observation.final_sound = cue))
	model.targeted_ability_committed.connect(func(ability_context):
		presentation_observation.committed_before_damage = target.current_hp == target.max_hp and ability_context.ability_id == ArakneKing.ACTIVE_ABILITY_ID)
	model.piece_damaged.connect(func(piece, _amount, _hp, _max_hp):
		if piece == target:
			presentation_observation.projectile_present_at_damage = not context.view.find_children("*", "ChessProjectileEffect", true, false).is_empty()
			presentation_observation.damage_after_final = presentation_observation.landed == 3
			presentation_observation.procedural_impact = _count_children_named(context.view, &"ChessCaptureClackEffect") >= 1
			presentation_observation.splatter_present_at_damage = _count_children_named(context.view, &"BloodSplatter") >= 1)

	var targets := arakne.get_active_ability_targets()
	_expect(Vector2i(3, 3) in targets, "Spike Burst targets an adjacent enemy")
	await model.perform_active_ability(arakne, Vector2i(3, 3))
	_expect(target.current_hp == target.max_hp - ArakneKing.SPIKE_BURST_DAMAGE, "Spike Burst applies its configured damage")
	_expect(presentation_observation.committed_before_damage and presentation_observation.projectile_present_at_damage, "Spike Burst commits presentation before damage and reveals damage at projectile impact")
	_expect(presentation_observation.landed == 3 and presentation_observation.damage_after_final, "Spike Burst presents three impacts and applies gameplay damage only after the final spike lands")
	_expect(presentation_observation.max_in_flight >= 2, "Spike Burst launches on its authored cadence while earlier spikes remain in flight")
	_expect(presentation_observation.procedural_impact and context.view.find_children("SpecialMoveHitMarker", "ChessLightning2D", true, false).is_empty(), "Spike Burst uses the procedural clack without layering chess-lightning markers")
	_expect(presentation_observation.splatter_present_at_damage, "Spike Burst damage to a multi-HP piece presents blood splatter at impact")
	_expect(presentation_observation.final_sound == &"spike_hit", "nonlethal Spike Burst uses its ordinary spike-hit sound on the final impact")
	var arakne_magic: ChessKingMagicController = context.adapter.get_king_magic_controller("white")
	var arakne_cooldown: ChessKingCooldownPresentation = arakne_magic.cooldown_presentation
	_expect(arakne.current_cooldown == 0 and arakne.cooldown_reset_pending, "Spike Burst schedules its cooldown for Arakne's next turn")
	_expect(arakne_cooldown.active_mote_count() == 0 and arakne_cooldown.recharge_pending and is_equal_approx(arakne_magic.king_aura.particle_power, arakne_cooldown.resting_particles), "a scheduled cooldown is dormant without motes or ready aura treatment")
	_expect(context.view.white_cooldown_button.text == "Spike Burst Recharging…", "a scheduled cooldown does not label the spent ability Ready")
	_expect(model.current_turn == "black", "Spike Burst consumes White's action")
	_expect(not model.action_in_progress, "Spike Burst finishes its action")
	model.switch_turn()
	_expect(arakne.current_cooldown == ArakneKing.ACTIVE_ABILITY_COOLDOWN and not arakne.cooldown_reset_pending and arakne_cooldown.active_mote_count() == ArakneKing.ACTIVE_ABILITY_COOLDOWN, "Arakne's next turn emits the configured cooldown motes without absorbing one")
	model.switch_turn()
	model.switch_turn()
	_expect(arakne.current_cooldown == 0 and arakne_cooldown.absorbing_mote_count() == 1, "Arakne's following turn begins the first cooldown mote absorption")
	spike_profile.shot_interval = original_shot_interval

	await _destroy_game(context.game)


func _test_arakne_spike_burst_lethal_knockoff() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var arakne := ArakneKing.new("white", Vector2i(4, 4))
	var target := Pawn.new("black", Vector2i(3, 3))
	var black_king := ChessPieceCatalog.create_piece(&"king", "black", Vector2i(0, 0)) as KingPiece
	_reset_battle(model, context.controller, [arakne, target, black_king])
	var target_view := context.adapter.get_piece_view(target) as PieceView
	var observation := {"landed": 0, "destroyed_after_final": false, "final_sound": &"", "splatter_count": 0}
	context.view.child_entered_tree.connect(func(child: Node):
		if child.name == "BloodSplatter": observation.splatter_count += 1
		if child.get_script() == SPECIAL_MOVE_DIRECTOR:
			child.projectile_landed.connect(func(_index: int, _final: bool): observation.landed += 1)
			child.final_impact_sound_selected.connect(func(cue: StringName): observation.final_sound = cue))
	model.piece_destroyed.connect(func(piece: ModelPiece):
		if piece == target:
			observation.destroyed_after_final = observation.landed == 3)
	await model.perform_active_ability(arakne, target.coordinate)
	await get_tree().process_frame
	_expect(model.board[3][3] == null and observation.destroyed_after_final, "lethal Spike Burst removes an ordinary target only after its third impact")
	_expect(observation.splatter_count == 0, "lethal Spike Burst knocks off a one-HP non-King without blood splatter")
	_expect(observation.final_sound == &"capture_clack", "lethal Spike Burst uses the board's default clack when its final impact destroys an ordinary piece")
	_expect(not is_instance_valid(target_view) and model.current_turn == "black" and not model.action_in_progress, "lethal Spike Burst completes its knockoff aftermath before advancing the turn")
	await _destroy_game(context.game)


func _test_arakne_spike_burst_lethal_king() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var arakne := ArakneKing.new("white", Vector2i(4, 4))
	var target := ClassicKing.new("black", Vector2i(3, 3))
	var durable_non_king := Pawn.new("black", Vector2i(2, 2))
	durable_non_king.max_hp = 2
	durable_non_king.current_hp = 2
	_expect(
		not ChessPresentationAdapter.should_present_damage_feedback(Pawn.new("black", Vector2i.ZERO))
		and ChessPresentationAdapter.should_present_damage_feedback(durable_non_king)
		and ChessPresentationAdapter.should_present_damage_feedback(target),
		"damage feedback policy covers multi-HP pieces and all Kings but excludes one-HP non-Kings"
	)
	_reset_battle(model, context.controller, [arakne, target])
	var target_view := context.adapter.get_piece_view(target) as PieceView
	var target_magic := context.adapter.king_magic_controllers[target] as ChessKingMagicController
	target_magic.cooldown_presentation.sync_immediate(3)
	var death_profile: Resource = context.adapter.king_death_profile.duplicate(true)
	death_profile.death_sound = null
	death_profile.red_blink_count = 1
	death_profile.blink_on_duration = 0.01
	death_profile.blink_off_duration = 0.01
	death_profile.pre_death_hold_duration = 0.01
	death_profile.stone_fade_duration = 0.02
	death_profile.tremor_slowdown_duration = 0.01
	death_profile.result_delay = 0.03
	death_profile.rift_speed = 10000.0
	context.adapter.king_death_profile = death_profile
	var observation := {"splatter_count": 0, "splatter_before_death": false, "splatter_count_at_fatal_impact": 0, "fatal_impacts": 0, "motes_before_beat": 0, "death_effect": null}
	context.adapter.king_fatal_impact_presented.connect(func():
		observation.fatal_impacts += 1
		observation.splatter_count_at_fatal_impact = observation.splatter_count)
	context.view.child_entered_tree.connect(func(child: Node):
		if child.name == "BloodSplatter":
			observation.splatter_count += 1
		elif child is ChessKingDeathEffect:
			observation.splatter_before_death = observation.splatter_count == 1
			observation.death_effect = child
			child.death_beat_reached.connect(func(): observation.motes_before_beat = target_magic.cooldown_presentation.active_mote_count(), CONNECT_ONE_SHOT))
	await model.perform_active_ability(arakne, target.coordinate)
	var death_effect := observation.death_effect as ChessKingDeathEffect
	if is_instance_valid(death_effect) and not death_effect.finished:
		await death_effect.completed
	await get_tree().process_frame
	_expect(observation.splatter_count == 1 and observation.splatter_before_death, "lethal Spike Burst presents one blood splatter before King death begins")
	_expect(observation.fatal_impacts == 1 and observation.splatter_count_at_fatal_impact == 1, "lethal King impact publishes the music cue on the initial blood splatter beat")
	_expect(observation.motes_before_beat == 3 and not is_instance_valid(target_magic), "projectile-fatal King motes persist until the shared death beat")
	_expect(is_instance_valid(target_view) and target_view.sprite.material is ShaderMaterial and (target_view.sprite.material as ShaderMaterial).shader.resource_path == "res://effects/chess_stone_piece.gdshader", "lethal Spike Burst completes the normal King stone-death transition")
	await _destroy_game(context.game)


func _test_nonlocal_active_ability_windup() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var charging_minotaur := MinotaurKing.new("white", Vector2i(4, 0))
	charging_minotaur.set_cooldown(0)
	var defending_king := MinotaurKing.new("black", Vector2i(0, 0))
	defending_king.stunned = true
	_reset_battle(model, context.controller, [charging_minotaur, defending_king])
	var charging_view := context.adapter.get_piece_view(charging_minotaur) as PieceView
	_expect(is_equal_approx(context.adapter.nonlocal_ability_reveal_duration, 0.6), "non-local active abilities use the authored 0.6-second reveal by default")
	context.adapter.nonlocal_ability_reveal_duration = 0.05
	var observation := {
		"flash_visible": false,
		"aura_visible": false,
		"highlight_count": -1,
	}
	context.view.flash_overlay.visibility_changed.connect(func():
		if context.view.flash_overlay.visible:
			observation.flash_visible = true
			observation.highlight_count = _count_highlighted_squares(context.view)
			await get_tree().process_frame
			observation.aura_visible = context.view._get_descendant_effects_in_group(charging_view, &"aura").size() == 1
	, CONNECT_ONE_SHOT)

	await model.submit_active_ability(charging_minotaur, Vector2i(4, 7))
	_expect(observation.flash_visible and observation.aura_visible, "a non-local active ability shows its public flash and King-specific windup")
	_expect(observation.highlight_count == 0, "a non-local active ability never reveals private target highlights")
	await _destroy_game(context.game)


func _test_minotaur_charge_survivor_landing() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var charging_minotaur := MinotaurKing.new("white", Vector2i(4, 0))
	charging_minotaur.set_cooldown(0)
	var defending_minotaur := MinotaurKing.new("black", Vector2i(4, 4))
	defending_minotaur.stunned = true
	_reset_battle(model, context.controller, [charging_minotaur, defending_minotaur])
	var charging_view: Node = context.adapter.get_piece_view(charging_minotaur)
	var observation := {"splatter_count": 0, "splatter_at_arrival": false}
	context.view.child_entered_tree.connect(func(child: Node):
		if child.name != "BloodSplatter":
			return
		observation.splatter_count += 1
		observation.splatter_at_arrival = charging_view.position.is_equal_approx(context.view.grid_to_screen(4, 3)))

	await model.submit_active_ability(charging_minotaur, defending_minotaur.coordinate)
	_expect(defending_minotaur.current_hp == defending_minotaur.max_hp - 2, "composed Charge damages its surviving target")
	_expect(model.board[4][4] == defending_minotaur, "composed surviving target retains its square")
	_expect(model.board[4][3] == charging_minotaur and charging_minotaur.coordinate == Vector2i(4, 3), "composed Charge ends adjacent to its surviving target")
	_expect(charging_view.coordinate == Vector2i(4, 3), "Charge presentation updates the Minotaur View coordinate")
	_expect(charging_view.position.is_equal_approx(context.view.grid_to_screen(4, 3)), "Charge presentation finishes on the adjacent square")
	_expect(observation.splatter_count == 1 and observation.splatter_at_arrival, "surviving King Charge damage presents blood only when the Minotaur arrives")
	_expect(model.current_turn == "white" and not model.action_in_progress, "a surviving stunned sole King automatically passes after the composed Charge lands")
	await _destroy_game(context.game)


func _test_minotaur_charge_lethal_king_landing() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var charging_minotaur := MinotaurKing.new("white", Vector2i(4, 0))
	charging_minotaur.set_cooldown(0)
	var defending_minotaur := MinotaurKing.new("black", Vector2i(4, 4))
	defending_minotaur.current_hp = 2
	_reset_battle(model, context.controller, [charging_minotaur, defending_minotaur])
	var charging_view := context.adapter.get_piece_view(charging_minotaur) as PieceView
	var death_profile: Resource = context.adapter.king_death_profile.duplicate(true)
	death_profile.death_sound = null
	death_profile.red_blink_count = 1
	death_profile.blink_on_duration = 0.01
	death_profile.blink_off_duration = 0.01
	death_profile.pre_death_hold_duration = 0.01
	death_profile.stone_fade_duration = 0.02
	death_profile.tremor_slowdown_duration = 0.01
	death_profile.result_delay = 0.03
	death_profile.rift_speed = 10000.0
	context.adapter.king_death_profile = death_profile
	context.adapter._begin_ability_windup(charging_minotaur, true, charging_minotaur.get_active_ability_targets())
	context.adapter._on_ability_targeting_ended(charging_minotaur, MinotaurKing.ACTIVE_ABILITY_NAME, "confirmed")
	var target := defending_minotaur.coordinate
	var adjacent := Vector2i(4, 3)
	var observation := {"splatter_at_impact": false, "death_started_at_impact": false}
	context.view.child_entered_tree.connect(func(child: Node):
		if child.name == "BloodSplatter":
			observation.splatter_at_impact = charging_view.position.is_equal_approx(context.view.grid_to_screen(adjacent.x, adjacent.y))
	)
	model.piece_destroyed.connect(func(piece: ModelPiece):
		if piece == defending_minotaur:
			var deaths: Array[Node] = context.view.find_children("*", "ChessKingDeathEffect", true, false)
			observation.death_started_at_impact = charging_view.position.is_equal_approx(context.view.grid_to_screen(adjacent.x, adjacent.y)) and not deaths.is_empty() and deaths[0].running
	, CONNECT_ONE_SHOT)

	await model.submit_active_ability(charging_minotaur, target)
	_expect(observation.splatter_at_impact, "lethal King Charge presents blood when the Minotaur reaches its target")
	_expect(observation.death_started_at_impact, "lethal King Charge begins the King death sequence at collision")
	_expect(model.board[adjacent.x][adjacent.y] == charging_minotaur and model.board[target.x][target.y] == null and defending_minotaur.color in model.defeated_king_colors, "lethal Charge stops adjacent to a durable target and defeats it without overlap")
	_expect(not context.adapter.pending_charge_aura_impacts.has(charging_minotaur), "lethal King Charge starts aura dispersal at collision")
	await _destroy_game(context.game)


func _test_minotaur_charge_capture_knockoff() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var charging_minotaur := MinotaurKing.new("white", Vector2i(4, 0))
	charging_minotaur.set_cooldown(0)
	var target_pawn := Pawn.new("black", Vector2i(4, 4))
	var nearer_queen := Queen.new("white", Vector2i(5, 4))
	var defending_king := MinotaurKing.new("black", Vector2i(0, 0))
	defending_king.stunned = true
	_reset_battle(model, context.controller, [charging_minotaur, target_pawn, nearer_queen, defending_king])
	var charging_magic: ChessKingMagicController = context.adapter.king_magic_controllers[charging_minotaur]
	var charging_view: PieceView = context.adapter.get_piece_view(charging_minotaur)
	var target_view: PieceView = context.adapter.get_piece_view(target_pawn)
	var nearer_view: PieceView = context.adapter.get_piece_view(nearer_queen)
	await charging_magic.prepare_ability_hand(0.0)
	context.adapter._begin_ability_windup(charging_minotaur, true, charging_minotaur.get_active_ability_targets())
	context.adapter.locally_previewed_abilities[charging_minotaur] = MinotaurKing.ACTIVE_ABILITY_ID
	var charge_aura := context.view._get_descendant_effects_in_group(charging_view, &"aura")[0] as Node2D
	_expect(charge_aura.position == charging_view.art_profile.charge_aura_offset and charge_aura.position == Vector2(0, -22), "Charge aura uses the Minotaur art profile's replacement-sprite alignment")
	_expect(charging_magic._ability_hand_prepared and charging_magic.hand.visible, "local Charge keeps its prepared hand hovering while a target is selected")
	context.adapter._on_ability_targeting_ended(charging_minotaur, MinotaurKing.ACTIVE_ABILITY_NAME, "confirmed")
	var observation := {"impact_count": 0, "explosion_count": 0, "aura_at_impact": 0, "command_count": 0, "behind_nearer_at_impact": false}
	charging_magic.hand_command_reached.connect(func(): observation.command_count += 1, CONNECT_ONE_SHOT)
	charging_magic.capture_impact.connect(func(hit: PieceView):
		if hit == target_view:
			observation.impact_count += 1
			observation.aura_at_impact = context.view._get_descendant_effects_in_group(charging_view, &"aura").size()
			observation.behind_nearer_at_impact = nearer_view.z_index > target_view.z_index and nearer_view.z_index > charging_view.z_index
	, CONNECT_ONE_SHOT)
	context.view.child_entered_tree.connect(func(child: Node):
		if child.name == "Explosion":
			observation.explosion_count += 1)

	await model.submit_active_ability(charging_minotaur, target_pawn.coordinate)
	_expect(observation.command_count == 1, "local Charge commands the already-prepared hand exactly once")
	_expect(observation.impact_count == 1, "lethal Charge knocks its target away at Minotaur collision")
	_expect(observation.behind_nearer_at_impact and nearer_view.z_index > charging_view.z_index, "Charge target and arriving Minotaur remain behind a tall piece in the nearer row")
	_expect(observation.aura_at_impact > 0, "Charge aura remains attached until the Minotaur reaches its target")
	_expect(context.view._get_descendant_effects_in_group(charging_view, &"aura").is_empty(), "Charge aura disperses after collision")
	_expect(observation.explosion_count == 0, "lethal Charge bypasses the legacy destruction explosion")
	_expect(model.board[4][4] == charging_minotaur and charging_minotaur.coordinate == Vector2i(4, 4), "lethal Charge occupies the captured square")
	await _destroy_game(context.game)


func _test_minotaur_charge_wall_arrival() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var charging_minotaur := MinotaurKing.new("white", Vector2i(4, 0))
	charging_minotaur.set_cooldown(0)
	var defending_king := MinotaurKing.new("black", Vector2i(0, 0))
	defending_king.stunned = true
	_reset_battle(model, context.controller, [charging_minotaur, defending_king])
	var charging_view := context.adapter.get_piece_view(charging_minotaur) as PieceView
	var charging_magic: ChessKingMagicController = context.adapter.king_magic_controllers[charging_minotaur]
	charging_magic.profile.movement_profile.hand_approach_duration = 0.01
	charging_magic.profile.movement_profile.gesture_lock_duration = 0.0
	charging_magic.profile.movement_profile.gesture_duration = 0.6
	charging_magic.profile.movement_profile.king_move_delay = 0.05
	charging_magic.profile.movement_profile.travel_duration = 0.05
	charging_magic.profile.movement_profile.settle_duration = 0.1
	context.adapter._begin_ability_windup(charging_minotaur, true, charging_minotaur.get_active_ability_targets())
	context.adapter._on_ability_targeting_ended(charging_minotaur, MinotaurKing.ACTIVE_ABILITY_NAME, "confirmed")
	var target := Vector2i(4, 7)
	var observation := {"stunned_at_destination": false, "hand_retreating": false, "stars_present": false, "aura_dispersing": false, "action_open": false}
	model.piece_stunned.connect(func(piece: ModelPiece, _duration: int):
		if piece != charging_minotaur:
			return
		observation.stunned_at_destination = charging_view.position.is_equal_approx(context.view.grid_to_screen(target.x, target.y))
		observation.hand_retreating = charging_magic.hand.visible and charging_magic._hand_gesture_running
		observation.stars_present = context.view._get_descendant_effects_in_group(charging_view, &"stun").size() == 1
		observation.aura_dispersing = not context.adapter.pending_charge_aura_impacts.has(charging_minotaur)
		observation.action_open = model.action_in_progress
	, CONNECT_ONE_SHOT)

	await model.submit_active_ability(charging_minotaur, target)
	_expect(observation.stunned_at_destination, "wall Charge applies stun when the Minotaur reaches the wall square")
	_expect(observation.hand_retreating and observation.action_open, "wall Charge arrival effects begin before hand retreat and action aftermath complete")
	_expect(observation.stars_present and observation.aura_dispersing, "wall Charge spawns stun stars and starts aura dispersal together at arrival")
	_expect(not charging_magic.hand.visible and context.view._get_descendant_effects_in_group(charging_view, &"aura").is_empty(), "wall Charge still waits for hand retreat and aura cleanup before completing")
	await _destroy_game(context.game)


func _test_minotaur_rage_barrier() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var minotaur := MinotaurKing.new("black", Vector2i(3, 3))
	var adjacent_pawn := Pawn.new("white", Vector2i(3, 4))
	_reset_battle(model, context.controller, [minotaur, adjacent_pawn])

	var observation := {"intro_completed": false}
	context.view.rage_intro_animation_completed.connect(
		func(): observation["intro_completed"] = true,
		CONNECT_ONE_SHOT
	)
	_expect(model.begin_action("white"), "Rage characterization action starts")
	await minotaur.take_damage(1)
	_expect(model.selection_queue.size() == 1, "surviving Minotaur damage queues one reaction")
	_expect(model.selection_queue[0]["action_type"] == "retaliating_rage", "queued Minotaur reaction is Retaliating Rage")
	await model.continue_action_resolution()

	_expect(observation["intro_completed"], "Rage intro animation completes before action resolution returns")
	_expect(model.board[3][4] == null, "Rage damages and destroys an adjacent one-HP piece")
	_expect(model.current_turn == "black", "completed Rage chain switches the turn")
	_expect(not model.action_in_progress, "completed Rage chain closes the action")

	await _destroy_game(context.game)


func _test_rage_raise_dead_death_square_target() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var minotaur := MinotaurKing.new("black", Vector2i(3, 3))
	var necromancer := NecromancerKing.new("black", Vector2i(0, 0))
	var rook := Rook.new("white", Vector2i(3, 4))
	_reset_battle(model, controller, [minotaur, necromancer, rook])

	_expect(model.begin_action("white"), "Rage-to-Raise-Dead action starts")
	await minotaur.take_damage(1)
	await model.continue_action_resolution()
	_expect(model.board[3][4] == null, "composed Rage leaves the defeated piece's square empty")
	_expect(controller.non_move_selection_mode, "Rage defeat enters Raise Dead selection mode")
	_expect(Vector2i(3, 4) in controller.legal_moves, "Controller receives the empty Rage death square as a Raise Dead target")
	await model.submit_reaction_selection(Vector2i(3, 4))
	await get_tree().process_frame
	_expect(model.board[3][4] is BonePawn, "composed Raise Dead summons on the Rage death square")
	_expect(_count_summon_portals(context.view) == 0, "Raise Dead uses and cleans up the shared summon portal")
	_expect(not controller.non_move_selection_mode, "death-square selection exits reaction mode")
	await _destroy_game(context.game)


func _test_raise_dead_reaction_trigger_bursts() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var necromancer := NecromancerKing.new("black", Vector2i(0, 0))
	var first_victim := Rook.new("white", Vector2i(3, 3))
	var second_victim := Bishop.new("white", Vector2i(4, 4))
	_reset_battle(model, context.controller, [necromancer, first_victim, second_victim])
	var queued_coordinates: Array[Vector2i] = []
	var queued_sequences: Array[int] = []
	model.reaction_queued.connect(func(_piece: ModelPiece, action_type: String, event_data, sequence: int):
		if action_type == "raise_dead":
			queued_coordinates.append(event_data)
			queued_sequences.append(sequence)
	)

	_expect(model.begin_action("white"), "multi-corpse reaction presentation action starts")
	model.destroy_piece(first_victim, true)
	model.destroy_piece(second_victim, true)
	var anchors := get_tree().get_nodes_in_group(&"reaction_skull_anchor")
	var anchor_positions: Array[Vector2] = []
	for anchor in anchors:
		if anchor.get_parent() == context.view:
			anchor_positions.append(anchor.position)
	_expect(queued_coordinates == [Vector2i(3, 3), Vector2i(4, 4)], "each eligible death emits its own queued Raise Dead event")
	_expect(anchors.size() == 2 and anchors.all(func(anchor): return anchor.emitting and not anchor.one_shot), "same-beat eligible deaths create persistent skull anchors for every corpse")
	_expect(context.view.cell_to_screen_center(3, 3) in anchor_positions and context.view.cell_to_screen_center(4, 4) in anchor_positions, "Raise Dead skull anchors use the geometric centers of the victims' former board squares")
	var skull_material := anchors[0].process_material as ParticleProcessMaterial
	_expect(skull_material.emission_shape == ParticleProcessMaterial.EMISSION_SHAPE_BOX and skull_material.emission_box_extents.x > 14.0 and skull_material.emission_box_extents.y > 14.0, "Raise Dead skulls emit across a broad area inside each square")
	_expect(skull_material.direction.y < 0.0 and skull_material.spread < 45.0 and skull_material.gravity.y < 0.0, "Raise Dead skulls begin upward and gently accelerate upward")
	_expect(context.adapter.reaction_sound_scheduled, "same-frame reactions share one deferred universal sound request")
	await get_tree().process_frame
	_expect(not context.adapter.reaction_sound_scheduled and context.adapter.reaction_sound_player.stream == context.adapter.reaction_trigger_sound, "same-frame reactions resolve to the configured universal sound without affecting skull bursts")
	model.reaction_finished.emit(necromancer, "raise_dead", queued_coordinates[0], queued_sequences[0], true)
	await get_tree().process_frame
	_expect(not anchors[0].emitting and anchors[0].dismissing and anchors[1].emitting, "resolving one Raise Dead dismisses only its matching corpse anchor")
	model.reaction_finished.emit(necromancer, "raise_dead", queued_coordinates[1], queued_sequences[1], false)
	await get_tree().process_frame
	_expect(not anchors[1].emitting and anchors[1].dismissing, "an expired Raise Dead opportunity also dismisses its corpse anchor")
	await _destroy_game(context.game)


func _test_terminal_rank_raise_dead_expiration() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var minotaur := MinotaurKing.new("black", Vector2i(6, 3))
	var necromancer := NecromancerKing.new("black", Vector2i(0, 0))
	var rook := Rook.new("white", Vector2i(7, 4))
	_reset_battle(model, controller, [minotaur, necromancer, rook])
	var observation := {"bone_pawns_added": 0, "bone_pawns_destroyed": 0, "event_order": []}
	model.piece_added.connect(
		func(piece: ModelPiece):
			if piece is BonePawn:
				observation["bone_pawns_added"] += 1
	)
	model.piece_summoned.connect(
		func(piece: ModelPiece, _completion: CompletionGate):
			if piece is BonePawn:
				observation["event_order"].append("summoned")
	)
	model.piece_destroyed.connect(
		func(piece: ModelPiece):
			if piece is BonePawn:
				observation["bone_pawns_destroyed"] += 1
				observation["event_order"].append("destroyed")
	)

	model.begin_action("white")
	await minotaur.take_damage(1)
	await model.continue_action_resolution()
	_expect(Vector2i(7, 4) in controller.legal_moves, "Controller keeps the opposite back rank selectable")
	await model.submit_reaction_selection(Vector2i(7, 4))
	_expect(observation["bone_pawns_added"] == 1 and observation["bone_pawns_destroyed"] == 1, "composed summon immediately adds and destroys the terminal Bone Pawn")
	_expect(observation["event_order"] == ["summoned", "destroyed"], "terminal Bone Pawn finishes its summon event before destruction")
	_expect(model.board[7][4] == null, "composed terminal-rank summon leaves the Model square empty")
	_expect(context.adapter.get_piece_view(model.last_destroyed_piece) == null, "presentation removes the expired Bone Pawn mapping")
	_expect(not controller.non_move_selection_mode and model.current_turn == "black", "terminal-rank selection resolves and finishes the action")
	await _destroy_game(context.game)


func _test_rage_priority_before_raise_dead() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var minotaur := MinotaurKing.new("black", Vector2i(3, 3))
	var necromancer := NecromancerKing.new("black", Vector2i(0, 0))
	var rook := Rook.new("white", Vector2i(6, 6))
	_reset_battle(model, controller, [minotaur, necromancer, rook])

	_expect(model.begin_action("white"), "mixed-reaction characterization action starts")
	model.destroy_piece(rook, true)
	await minotaur.take_damage(1)
	_expect(model.selection_queue.size() == 2, "Raise Dead and Rage coexist in the reaction queue")
	await model.continue_action_resolution()

	_expect(minotaur.current_hp == minotaur.max_hp - 1, "Rage source retains the triggering damage")
	_expect(controller.non_move_selection_mode, "Raise Dead pauses after automatic Rage resolves")
	_expect(controller.active_piece == necromancer, "pending selection belongs to the Necromancer")
	_expect(model.get_pending_reaction()["calling_piece"] == necromancer, "Model owns the pending mixed-reaction choice")
	_expect(model.action_in_progress, "action remains open while Raise Dead awaits a choice")

	var choice: Vector2i = controller.legal_moves[0]
	await model.submit_reaction_selection(choice)
	_expect(model.board[choice.x][choice.y] is BonePawn, "Raise Dead creates a Bone Pawn after the queued Rage")
	_expect(not model.action_in_progress, "mixed reaction action finishes after the choice")

	await _destroy_game(context.game)


func _test_raise_dead_selection_resume() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var necromancer := NecromancerKing.new("black", Vector2i(0, 0))
	var bishop := Bishop.new("white", Vector2i(4, 4))
	_reset_battle(model, controller, [necromancer, bishop])
	var reveal_observation := {"flash_seen": false}
	context.view.flash_overlay.visibility_changed.connect(func():
		if context.view.flash_overlay.visible:
			reveal_observation.flash_seen = true
	)

	_expect(model.begin_action("white"), "Raise Dead characterization action starts")
	model.destroy_piece(bishop, true)
	await model.continue_action_resolution()
	_expect(controller.non_move_selection_mode, "Raise Dead enters non-move selection mode")
	_expect(controller.active_piece == necromancer, "Raise Dead exposes its caller through Controller state")
	_expect(not controller.legal_moves.is_empty(), "Raise Dead exposes legal choices through Controller state")
	_expect(model.has_pending_reaction(), "Raise Dead exposes the pending choice through Model state")
	_expect(model.action_in_progress, "Raise Dead pauses the current Model action")
	var aura: GPUParticles2D = context.adapter.necromancer_auras.get(necromancer)
	_expect(not reveal_observation.flash_seen and is_instance_valid(aura) and aura.emitting, "Raise Dead reveals its skull aura without using the active-targeting white flash")

	var choice: Vector2i = controller.legal_moves[0]
	var commit_observation := {"aura_stopped": false}
	model.reaction_selection_committed.connect(func(piece: ModelPiece, action_type: String, _target: Vector2i):
		if piece == necromancer and action_type == "raise_dead":
			commit_observation.aura_stopped = is_instance_valid(aura) and not aura.emitting
	, CONNECT_ONE_SHOT)
	await model.submit_reaction_selection(choice)
	_expect(model.board[choice.x][choice.y] is BonePawn, "Raise Dead choice summons a Bone Pawn")
	_expect(not controller.non_move_selection_mode, "Raise Dead choice exits selection mode")
	_expect(commit_observation.aura_stopped and not aura.emitting, "Raise Dead skull aura stops when any controller commits its target")
	_expect(model.current_turn == "black", "Raise Dead choice resumes resolution and switches turn")

	await _destroy_game(context.game)


func _test_battle_completion() -> void:
	var context := await _create_game()
	var model: ChessBoardModel = context.model
	var controller: ChessBoardController = context.controller
	var white_king := ClassicKing.new("white", Vector2i(7, 7))
	var black_king := ClassicKing.new("black", Vector2i(0, 0))
	_reset_battle(model, controller, [white_king, black_king])

	var observation := {"reported_result": ""}
	model.battle_finished.connect(
		func(result: String): observation["reported_result"] = result,
		CONNECT_ONE_SHOT
	)
	_expect(model.begin_action("white"), "battle-completion characterization action starts")
	model.destroy_piece(black_king, true)
	await model.continue_action_resolution()

	_expect(model.battle_over, "destroying a king completes the battle")
	_expect(model.battle_result == "white", "destroying Black's king records White as winner")
	_expect(observation["reported_result"] == "white", "battle completion emits the winning color")
	_expect(controller.is_input_locked, "battle completion leaves Controller input locked")
	_expect(not model.action_in_progress, "battle completion closes the current action")

	await _destroy_game(context.game)


func _create_game(control_mode: ChessGame.ControlMode = ChessGame.ControlMode.PLAYER_VS_PLAYER, player_color: String = "white") -> Dictionary:
	var viewport := SubViewport.new()
	viewport.size = GameFlow.BATTLE_LOGICAL_SIZE
	viewport.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	viewport.snap_2d_transforms_to_pixel = true
	add_child(viewport)
	var game := CHESS_GAME_SCENE.instantiate()
	game.play_opening_presentation = false
	game.control_mode = control_mode
	game.player_color = player_color
	game.opponent_hand_style = HOOD_HAND_STYLE
	viewport.add_child(game)
	await get_tree().process_frame
	return {
		"game": game,
		"model": game.get_node("ChessModel"),
		"controller": game.get_node("ChessController"),
		"adapter": game.get_node("ChessPresentationAdapter"),
		"view": game.get_node("CanvasLayer/ChessBoard"),
	}


func _destroy_game(game: Node) -> void:
	var viewport := game.get_parent() as SubViewport
	if viewport != null:
		viewport.queue_free()
	else:
		game.queue_free()
	await get_tree().process_frame
	await get_tree().process_frame


func _wait_for_idle_turn(model: ChessBoardModel, color: String, max_frames: int = 600) -> void:
	for frame in range(max_frames):
		if model.current_turn == color and not model.action_in_progress:
			return
		await get_tree().process_frame


func _wait_for_action_count(owners: Array[String], expected: int, max_frames: int = 360) -> void:
	for frame in range(max_frames):
		if owners.size() >= expected:
			return
		await get_tree().process_frame


func _reset_battle(model: ChessBoardModel, controller: ChessBoardController, pieces: Array) -> void:
	var adapter: ChessPresentationAdapter = model.get_parent().get_node("ChessPresentationAdapter")
	for row in model.board:
		for piece in row:
			if piece != null:
				model.unregister_piece(piece)

	for piece_node in adapter.view.get_node("Pieces").get_children():
		piece_node.free()
	adapter.piece_views.clear()

	model.board = []
	for row_index in range(8):
		var row: Array = []
		for column_index in range(8):
			row.append(null)
		model.board.append(row)

	model.last_move = {}
	model.last_destroyed_piece = null
	model.current_turn = "white"
	model.battle_over = false
	model.battle_result = ""
	model.defeated_king_colors.clear()
	model.selection_queue.clear()
	model.pending_reaction.clear()
	model.selection_sequence = 0
	model.action_in_progress = false
	model.action_owner_color = ""

	controller.selected_piece = null
	controller.active_king = null
	controller.active_piece = null
	controller.last_active_piece = null
	controller.legal_moves.clear()
	controller.is_input_locked = false
	controller.active_ability_selected = false
	controller.non_move_selection_mode = false

	for piece in pieces:
		var added := model.add_piece(piece, piece.coordinate)
		_expect(added, "test setup adds %s at %s" % [piece.type, piece.coordinate])


func _count_board_pieces(model: ChessBoardModel) -> int:
	var count := 0
	for row in model.board:
		for piece in row:
			if piece != null:
				count += 1
	return count


func _count_highlighted_squares(view: ChessBoardView) -> int:
	var count := 0
	for square in view.get_node("Squares").get_children():
		if square.get_node("Highlight").visible:
			count += 1
	return count


func _count_summon_portals(view: ChessBoardView) -> int:
	var count := 0
	for child in view.get_children():
		if child is BonePawnSummonPortal:
			count += 1
	return count


func _count_children_named(parent: Node, child_name: StringName) -> int:
	var count := 0
	for child in parent.get_children():
		if child.name == child_name:
			count += 1
	return count


func _expect(condition: bool, description: String) -> void:
	_checks += 1
	if not condition:
		_failures.append(description)
