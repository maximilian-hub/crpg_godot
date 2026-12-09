extends Node
class_name ChessKingMagicController

signal capture_impact(defender: PieceView)

const KingPresentationProfile = preload("res://scripts/view/chess_king_presentation_profile.gd")
const PresentationTransform = preload("res://scripts/view/chess_presentation_transform.gd")
const STONE_SHADER := preload("res://effects/chess_stone_piece.gdshader")
const HoodActivationSequence := preload("res://scripts/view/chess_hood_activation_sequence.gd")
const CooldownPresentation := preload("res://scripts/view/chess_king_cooldown_presentation.gd")

## Runtime owner for one King's persistent aura and self-propelled actions.
var board: ChessBoardView
var hand: ChessHandRig
var king: PieceView
var profile: Resource
var resolved_aura_profile: ChessAuraProfile
var resolved_aura_mode := ChessAura2D.AuraMode.HYBRID
var king_aura: ChessAura2D
var hand_aura: ChessAura2D
var activation_sequence: ChessKingActivationSequence
var lightning: ChessLightning2D
var connection_anchor: Marker2D
var stone_sprite: Sprite2D
var cooldown_presentation: ChessKingCooldownPresentation
var running := false
var rng := RandomNumberGenerator.new()
var _gesture_direction := Vector2.RIGHT
var _hand_gesture_running := false
var _command_reached := false
var _king_move_released := false
var _finishing_compound_hand_move := false
var _ability_hand_prepared := false
var _ability_command_consumable := false
const SKITTER_DURATION_SCALE := 0.68
const SKITTER_ZIGZAG_AMPLITUDE := 5.0
const SKITTER_ZIGZAG_CYCLES := 2.0
const SKITTER_SQUASH_AMOUNT := 0.08
const SKITTER_SQUASH_CYCLES := 3.0
const SKITTER_ROTATION_DEGREES := 2.0
signal hand_command_reached()
signal king_move_released()
signal hand_gesture_completed()

func prepare_ability_hand(hover_duration: float) -> void:
	if running:
		return
	running = true
	_ability_hand_prepared = true
	if is_instance_valid(cooldown_presentation): cooldown_presentation.set_aura_suppressed(true)
	var move: Resource = profile.movement_profile
	king_aura.set_silhouette_power(move.king_silhouette_power)
	king_aura.set_particle_power(move.king_particle_power)
	if is_instance_valid(hand) and hand.can_animate():
		var effective_scale := board.get_world_scale() * hand.art_scale_multiplier
		hand.scale = Vector2.ONE * effective_scale
		hand._apply_pose(false)
		hand.set_magical_foreground(true, self)
		hand_aura.set_layer_z(ChessHandRig.MAGIC_AURA_Z, ChessHandRig.MAGIC_AURA_Z)
		hand.visible = true
		hand.position = hand._offscreen_rest_position(effective_scale)
		var hover := king.position + PresentationTransform.king_hover_offset(move.hand_hover_offset, hand.seat, false, board.get_world_scale())
		await _tween_position(hand, hover, move.hand_approach_duration)
		hand_aura.set_silhouette_power(move.hand_silhouette_power)
		hand_aura.set_particle_power(move.hand_particle_power)
	if hover_duration > 0.0:
		await get_tree().create_timer(hover_duration * board.animation_duration_scale).timeout

func command_ability_hand(from: Vector2i, to: Vector2i) -> void:
	if not _ability_hand_prepared:
		await prepare_ability_hand(0.0)
	var move: Resource = profile.movement_profile
	if is_instance_valid(hand) and hand.can_animate():
		var hover := king.position + PresentationTransform.king_hover_offset(move.hand_hover_offset, hand.seat, false, board.get_world_scale())
		var points := gesture_points(board.grid_to_screen(from.x, from.y), board.grid_to_screen(to.x, to.y), hover, move.gesture_corridor_clearance * board.get_world_scale(), move.gesture_sweep_distance * board.get_world_scale())
		_start_unified_hand_gesture(points[0], points[1], hand._offscreen_rest_position(board.get_world_scale() * hand.art_scale_multiplier))
	_start_king_move_delay(move.king_move_delay)
	if not _king_move_released: await king_move_released
	_ability_command_consumable = true

func finish_stationary_ability_hand(hold_duration: float) -> void:
	if hold_duration > 0.0:
		await get_tree().create_timer(hold_duration * board.animation_duration_scale).timeout
	await cancel_ability_hand()

func finish_commanded_ability_hand() -> void:
	_ability_command_consumable = false
	_ability_hand_prepared = false
	if _hand_gesture_running:
		await hand_gesture_completed
	king_aura.set_silhouette_power(profile.activation_profile.resting_aura_power)
	king_aura.set_particle_power(profile.activation_profile.resting_particle_power)
	running = false
	if is_instance_valid(cooldown_presentation): cooldown_presentation.set_aura_suppressed(false)

func cancel_ability_hand() -> void:
	_ability_hand_prepared = false
	_ability_command_consumable = false
	if is_instance_valid(hand) and hand.can_animate() and hand.visible:
		await _tween_position(hand, hand._offscreen_rest_position(board.get_world_scale() * hand.art_scale_multiplier), profile.movement_profile.hand_approach_duration)
		hand.visible = false
		hand.set_magical_foreground(false, self)
		hand_aura.set_power(0.0)
		hand_aura.set_layer_z(ChessHandRig.GRIP_BACK_Z - 1, ChessHandRig.ARM_FOREGROUND_Z + 1)
	king_aura.set_silhouette_power(profile.activation_profile.resting_aura_power)
	king_aura.set_particle_power(profile.activation_profile.resting_particle_power)
	running = false
	if is_instance_valid(cooldown_presentation): cooldown_presentation.set_aura_suppressed(false)


func configure(board_view: ChessBoardView, hand_rig: ChessHandRig, king_view: PieceView, king_profile: Resource, king_type_id: StringName = &"classic_king", cooldown_profile: Resource = null) -> void:
	board = board_view
	hand = hand_rig
	king = king_view
	profile = king_profile if king_profile != null else KingPresentationProfile.new()
	profile.ensure_defaults()
	var aura_entry: Resource = profile.resolve_aura_entry(king_type_id)
	resolved_aura_profile = aura_entry.aura_profile if aura_entry != null else profile.aura_profile
	resolved_aura_mode = aura_entry.aura_mode if aura_entry != null else profile.aura_mode
	rng.randomize()
	_build_effects()
	_build_cooldown_presentation(cooldown_profile)


func _build_effects() -> void:
	king_aura = ChessAura2D.new()
	king_aura.profile = resolved_aura_profile.duplicate(true)
	king_aura.mode = resolved_aura_mode
	add_child(king_aura)
	king_aura.bind_targets([king.sprite])
	king_aura.set_silhouette_power(profile.activation_profile.resting_aura_power)
	king_aura.set_particle_power(profile.activation_profile.resting_particle_power)
	king_aura.set_runtime_multipliers(profile.activation_profile.resting_density_multiplier, profile.activation_profile.resting_speed_multiplier)
	if is_instance_valid(hand) and hand.can_animate():
		hand_aura = ChessAura2D.new()
		hand_aura.profile = resolved_aura_profile.duplicate(true)
		hand_aura.mode = resolved_aura_mode
		add_child(hand_aura)
		hand.bind_aura(hand_aura)
		hand_aura.set_power(0.0)


func _build_cooldown_presentation(cooldown_profile: Resource) -> void:
	cooldown_presentation = CooldownPresentation.new()
	add_child(cooldown_presentation)
	cooldown_presentation.configure(
		board, king, king_aura, cooldown_profile, resolved_aura_profile, king.model.current_cooldown,
		{
			"silhouette": profile.activation_profile.resting_aura_power,
			"particles": profile.activation_profile.resting_particle_power,
			"density": profile.activation_profile.resting_density_multiplier,
			"speed": profile.activation_profile.resting_speed_multiplier,
		}
	)


func set_cooldown(value: int, animate := true) -> void:
	if is_instance_valid(cooldown_presentation): cooldown_presentation.set_cooldown(value, animate)


func set_cooldown_pending(value: bool) -> void:
	if is_instance_valid(cooldown_presentation): cooldown_presentation.set_recharge_pending(value)


func release_initial_cooldown_motes() -> void:
	if is_instance_valid(cooldown_presentation): cooldown_presentation.release_initial_motes()


func set_selected(value: bool) -> void:
	if is_instance_valid(cooldown_presentation): cooldown_presentation.set_selected(value)


func set_targeting(value: bool) -> void:
	if is_instance_valid(cooldown_presentation): cooldown_presentation.set_targeting(value)


func refresh_geometry() -> void:
	if activation_sequence == null or activation_sequence.running or not is_instance_valid(hand) or not is_instance_valid(king):
		return
	var effective_scale := board.get_world_scale() * hand.art_scale_multiplier
	hand.scale = Vector2.ONE * effective_scale
	activation_sequence.base_hand_position = king.position + PresentationTransform.king_hover_offset(
		activation_sequence.profile.hand_hover_offset,
		hand.seat,
		hand.visual_mirrored,
		board.get_world_scale()
	)
	activation_sequence.hand_rest_position = hand._offscreen_rest_position(effective_scale)
	activation_sequence.hand_motion_scale = board.get_world_scale()
	activation_sequence.mirror_hand_motion = hand.visual_mirrored != (hand.seat == ChessHandRig.Seat.FAR)


func prepare_for_activation() -> void:
	if is_instance_valid(cooldown_presentation): cooldown_presentation.set_awakened(false)
	if not is_instance_valid(hand) or not hand.can_animate():
		return
	if activation_sequence == null:
		_build_activation_sequence()
	else:
		activation_sequence.restart(false)
	refresh_geometry()


func play_activation(playback_speed := 1.0) -> void:
	if not is_instance_valid(hand) or not hand.can_animate() or running:
		return
	if activation_sequence == null:
		_build_activation_sequence()
	refresh_geometry()
	activation_sequence.set_playback_speed(playback_speed)
	if is_instance_valid(cooldown_presentation): cooldown_presentation.set_aura_suppressed(true)
	running = true
	activation_sequence.play()
	await activation_sequence.activation_completed
	running = false
	if is_instance_valid(cooldown_presentation):
		cooldown_presentation.set_awakened(true)
		cooldown_presentation.set_aura_suppressed(false)


func finish_activation_immediately() -> void:
	if activation_sequence != null and activation_sequence.running:
		activation_sequence.complete_immediately()
	running = false
	if is_instance_valid(cooldown_presentation):
		cooldown_presentation.set_awakened(true)
		cooldown_presentation.set_aura_suppressed(false)


func _build_activation_sequence() -> void:
	stone_sprite = Sprite2D.new()
	stone_sprite.texture = king.sprite.texture
	stone_sprite.centered = king.sprite.centered
	stone_sprite.offset = king.sprite.offset
	var stone_material := ShaderMaterial.new()
	stone_material.shader = STONE_SHADER
	stone_sprite.material = stone_material
	king.sprite.add_child(stone_sprite)
	connection_anchor = Marker2D.new()
	connection_anchor.position = hand.get_connection_anchor_position()
	hand.add_child(connection_anchor)
	lightning = ChessLightning2D.new()
	lightning.z_index = ChessHandRig.ACTIVE_PIECE_Z
	add_child(lightning)
	activation_sequence = HoodActivationSequence.new() if profile.activation_choreography == ChessKingPresentationProfile.ActivationChoreography.HOOD_DECISIVE else ChessKingActivationSequence.new()
	add_child(activation_sequence)
	var effective_scale := board.get_world_scale() * hand.art_scale_multiplier
	hand.scale = Vector2.ONE * effective_scale
	hand.position = king.position + PresentationTransform.king_hover_offset(profile.activation_profile.hand_hover_offset, hand.seat, hand.visual_mirrored, board.get_world_scale())
	activation_sequence.configure(
		profile.activation_profile.duplicate(true), hand, connection_anchor, king.sprite, stone_sprite,
		hand_aura, king_aura, lightning, {}, hand._offscreen_rest_position(effective_scale), board.get_world_scale(),
		hand.visual_mirrored != (hand.seat == ChessHandRig.Seat.FAR)
	)


func play_move(from: Vector2i, to: Vector2i, continue_from_current_hand := false, arrival_callback: Callable = Callable()) -> void:
	_finishing_compound_hand_move = continue_from_current_hand
	await _begin_gesture(from, to, continue_from_current_hand)
	king.coordinate = to
	board.clear_piece_placement(king)
	await _travel_king(board.get_piece_rest_position(king, to), profile.movement_profile.travel_duration)
	board._update_piece_depth(king)
	if arrival_callback.is_valid(): arrival_callback.call()
	await _end_gesture()


## Continues an already-commanded compound move without summoning or swiping
## the hand a second time.
func play_followup_move(to: Vector2i, arrival_callback: Callable = Callable()) -> void:
	running = true
	if is_instance_valid(cooldown_presentation): cooldown_presentation.set_aura_suppressed(true)
	var move: Resource = profile.movement_profile
	king_aura.set_silhouette_power(move.king_silhouette_power)
	king_aura.set_particle_power(move.king_particle_power)
	king.coordinate = to
	board.clear_piece_placement(king)
	await _travel_skitter_king(
		board.grid_to_screen(to.x, to.y),
		move.travel_duration * SKITTER_DURATION_SCALE
	)
	board._update_piece_depth(king)
	if arrival_callback.is_valid(): arrival_callback.call()
	king_aura.set_silhouette_power(profile.activation_profile.resting_aura_power)
	king_aura.set_particle_power(profile.activation_profile.resting_particle_power)
	running = false
	if is_instance_valid(cooldown_presentation): cooldown_presentation.set_aura_suppressed(false)


func play_capture(from: Vector2i, to: Vector2i, defender: PieceView, arrival_callback: Callable = Callable()) -> void:
	var knocked_off: Array[PieceView] = []
	if is_instance_valid(defender): knocked_off.append(defender)
	await play_contact(from, to, knocked_off, true, Callable(), arrival_callback)


func play_attack(from: Vector2i, target: Vector2i, contact_callback := Callable()) -> void:
	var defender := board.get_piece_node(target) as PieceView
	var contact := defender.position if is_instance_valid(defender) and not defender.model is LeviathanKing else board.grid_to_screen(target.x, target.y)
	await play_contact(from, target, [], false, contact_callback, Callable(), contact)


## One hand command and one impact beat, regardless of the number of defenders.
## The caller supplies the resolved knockoffs and whether the attacker advances.
func play_contact(from: Vector2i, to: Vector2i, knocked_off: Array[PieceView], advance: bool, contact_callback: Callable, arrival_callback := Callable(), destination := Vector2.INF) -> void:
	await _begin_gesture(from, to)
	var origin := king.position
	if advance:
		king.coordinate = to
		board.clear_piece_placement(king)
	if destination == Vector2.INF:
		destination = board.get_piece_rest_position(king, to)
	var flights: Tween
	if knocked_off.is_empty():
		await _travel_king(destination, profile.movement_profile.travel_duration)
		if contact_callback.is_valid(): contact_callback.call()
	else:
		flights = await _travel_with_knockoff(destination, knocked_off, to, contact_callback)
	if not advance:
		await _travel_king(origin, profile.movement_profile.attack_rebound_duration)
	board._update_piece_depth(king)
	if arrival_callback.is_valid(): arrival_callback.call()
	if flights != null and flights.is_running(): await flights.finished
	await _end_gesture()


func _begin_gesture(from: Vector2i, to: Vector2i, continue_from_current_hand := false) -> void:
	if _ability_command_consumable:
		_ability_command_consumable = false
		_ability_hand_prepared = false
		return
	running = true
	if is_instance_valid(cooldown_presentation): cooldown_presentation.set_aura_suppressed(true)
	var move: Resource = profile.movement_profile
	if is_instance_valid(hand) and hand.can_animate():
		var effective_scale := board.get_world_scale() * hand.art_scale_multiplier
		hand.scale = Vector2.ONE * effective_scale
		hand._apply_pose(false)
		hand.set_magical_foreground(true, self)
		if is_instance_valid(hand_aura):
			hand_aura.set_layer_z(ChessHandRig.MAGIC_AURA_Z, ChessHandRig.MAGIC_AURA_Z)
		hand.visible = true
		if not continue_from_current_hand:
			hand.position = hand._offscreen_rest_position(effective_scale)
		var base_hover := king.position + PresentationTransform.king_hover_offset(move.hand_hover_offset, hand.seat, false, board.get_world_scale())
		var points := gesture_points(
			board.grid_to_screen(from.x, from.y), board.grid_to_screen(to.x, to.y), base_hover,
			move.gesture_corridor_clearance * board.get_world_scale(), move.gesture_sweep_distance * board.get_world_scale()
		)
		_gesture_direction = (board.grid_to_screen(to.x, to.y) - board.grid_to_screen(from.x, from.y)).normalized()
		if _gesture_direction.is_zero_approx(): _gesture_direction = Vector2.RIGHT
		await _tween_position(hand, points[0], move.hand_approach_duration)
		hand_aura.set_silhouette_power(move.hand_silhouette_power)
		hand_aura.set_particle_power(move.hand_particle_power)
	king_aura.set_silhouette_power(move.king_silhouette_power)
	king_aura.set_particle_power(move.king_particle_power)
	if move.gesture_lock_duration > 0.0:
		await get_tree().create_timer(move.gesture_lock_duration * board.animation_duration_scale).timeout
	if is_instance_valid(hand) and hand.can_animate():
		var base_hover := king.position + PresentationTransform.king_hover_offset(move.hand_hover_offset, hand.seat, false, board.get_world_scale())
		var points := gesture_points(board.grid_to_screen(from.x, from.y), board.grid_to_screen(to.x, to.y), base_hover, move.gesture_corridor_clearance * board.get_world_scale(), move.gesture_sweep_distance * board.get_world_scale())
		_start_unified_hand_gesture(points[0], points[1], hand._offscreen_rest_position(board.get_world_scale() * hand.art_scale_multiplier))
		_start_king_move_delay(move.king_move_delay)
		if not _king_move_released:
			await king_move_released
	else:
		await get_tree().create_timer(move.king_move_delay * board.animation_duration_scale).timeout


func _end_gesture() -> void:
	var move: Resource = profile.movement_profile
	king_aura.set_silhouette_power(profile.activation_profile.resting_aura_power)
	king_aura.set_particle_power(profile.activation_profile.resting_particle_power)
	if _hand_gesture_running:
		await hand_gesture_completed
	if move.settle_duration > 0.0:
		await get_tree().create_timer(move.settle_duration * board.animation_duration_scale).timeout
	if _finishing_compound_hand_move and is_instance_valid(hand):
		hand.finish_compound_move()
	_finishing_compound_hand_move = false
	running = false
	if is_instance_valid(cooldown_presentation): cooldown_presentation.set_aura_suppressed(false)


func _start_unified_hand_gesture(lock: Vector2, swipe_end: Vector2, rest: Vector2) -> void:
	if _hand_gesture_running:
		return
	_hand_gesture_running = true
	_command_reached = false
	var move: Resource = profile.movement_profile
	var path := build_gesture_path(lock, swipe_end, rest, move.gesture_minimum_turn_radius * board.get_world_scale())
	build_path_timing(path, move.gesture_launch_speed, move.gesture_turn_speed, move.gesture_exit_speed)
	var initial_silhouette: float = move.hand_silhouette_power
	var initial_particles: float = move.hand_particle_power
	var tween := create_tween()
	tween.tween_method(func(progress: float):
		var sample := sample_timed_path(path, progress)
		hand.position = sample.position
		if not _command_reached and sample.distance + 0.01 >= float(path.straight_length):
			_command_reached = true
			hand_command_reached.emit()
		var curve_progress := clampf((sample.distance - float(path.straight_length)) / maxf(float(path.total_length) - float(path.straight_length), 0.001), 0.0, 1.0)
		var aura_factor := 1.0 - smoothstep(0.0, 1.0, curve_progress)
		hand_aura.set_silhouette_power(initial_silhouette * aura_factor)
		hand_aura.set_particle_power(initial_particles * aura_factor)
	, 0.0, 1.0, move.gesture_duration * board.animation_duration_scale)
	await tween.finished
	if not _command_reached:
		_command_reached = true
		hand_command_reached.emit()
	hand.position = rest
	hand_aura.set_power(0.0)
	hand.visible = false
	hand.set_magical_foreground(false, self)
	hand_aura.set_layer_z(ChessHandRig.GRIP_BACK_Z - 1, ChessHandRig.ARM_FOREGROUND_Z + 1)
	_hand_gesture_running = false
	hand_gesture_completed.emit()


func _start_king_move_delay(delay: float) -> void:
	_king_move_released = false
	if delay > 0.0:
		await get_tree().create_timer(delay * board.animation_duration_scale).timeout
	_king_move_released = true
	king_move_released.emit()


func _travel_king(target: Vector2, duration: float) -> void:
	var start := king.position
	var original_z := king.z_index
	king.z_index = ChessHandRig.ACTIVE_PIECE_Z
	var tween := create_tween()
	tween.tween_method(func(progress: float): king.position = _arc(start, target, progress, profile.movement_profile.lift_height), 0.0, 1.0, duration * board.animation_duration_scale).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	await tween.finished
	king.position = target
	king.z_index = original_z


func _travel_skitter_king(target: Vector2, duration: float) -> void:
	var start := king.position
	var authored_scale := king.scale
	var authored_rotation := king.rotation
	var original_z := king.z_index
	var direction := (target - start).normalized()
	var perpendicular := Vector2(-direction.y, direction.x)
	var amplitude := SKITTER_ZIGZAG_AMPLITUDE * board.get_world_scale()
	king.z_index = ChessHandRig.ACTIVE_PIECE_Z
	var tween := create_tween()
	tween.tween_method(func(progress: float):
		var eased := smoothstep(0.0, 1.0, progress)
		var envelope := sin(PI * progress)
		var zigzag := sin(TAU * SKITTER_ZIGZAG_CYCLES * progress) * envelope
		var scuttle := sin(TAU * SKITTER_SQUASH_CYCLES * progress) * envelope
		king.position = start.lerp(target, eased) + perpendicular * amplitude * zigzag
		king.scale = authored_scale * Vector2(1.0 + SKITTER_SQUASH_AMOUNT * scuttle, 1.0 - SKITTER_SQUASH_AMOUNT * scuttle)
		king.rotation = authored_rotation + deg_to_rad(SKITTER_ROTATION_DEGREES) * zigzag
	, 0.0, 1.0, maxf(duration, 0.01) * board.animation_duration_scale)
	await tween.finished
	king.position = target
	king.scale = authored_scale
	king.rotation = authored_rotation
	king.z_index = original_z


func _travel_with_knockoff(target: Vector2, defenders: Array[PieceView], to: Vector2i, contact_callback: Callable) -> Tween:
	var move: Resource = profile.movement_profile
	var origin := king.position
	var fraction := clampf(move.capture_impact_fraction, 0.1, 0.95)
	var duration: float = move.travel_duration * board.animation_duration_scale
	var depths := capture_collision_depths(origin, target, board.get_piece_rest_depth(king, to))
	king.z_index = depths.king
	for defender in defenders:
		defender.z_index = depths.defender
	var travel := func(progress: float): king.position = _arc(origin, target, progress, move.lift_height)
	var approach := create_tween()
	approach.tween_method(travel, 0.0, fraction, duration * fraction)
	await approach.finished

	var flights := create_tween().set_parallel(true)
	for defender in defenders:
		_add_capture_flight(flights, defender, origin, target)
		board.spawn_capture_clack(defender, defender == defenders.front())
		capture_impact.emit(defender)
	if contact_callback.is_valid(): contact_callback.call()

	var landing := create_tween()
	landing.tween_method(travel, fraction, 1.0, duration * (1.0 - fraction))
	await landing.finished
	return flights


func _add_capture_flight(flights: Tween, defender: PieceView, king_start: Vector2, king_target: Vector2) -> void:
	var move: Resource = profile.movement_profile
	var start := defender.position
	var start_rotation := defender.rotation
	var world_scale := board.get_world_scale()
	var knockoff := build_ballistic_knockoff(
		king_start, king_target, start, board.get_viewport_rect().size,
		piece_visual_radius(defender), move.knockoff_horizontal_speed * world_scale,
		move.knockoff_upward_speed * world_scale, move.knockoff_gravity * world_scale, rng)
	flights.tween_method(func(time: float):
		defender.position = ballistic_position(start, knockoff.initial_velocity, knockoff.gravity, time)
		defender.rotation = start_rotation + deg_to_rad(move.knockoff_angular_speed * knockoff.side) * time
	, 0.0, knockoff.duration, knockoff.duration * board.animation_duration_scale)


func disable_effects() -> void:
	if is_instance_valid(cooldown_presentation):
		cooldown_presentation.shutdown()
		cooldown_presentation.set_awakened(false)
	if is_instance_valid(king_aura): king_aura.set_power(0.0)
	if is_instance_valid(hand_aura): hand_aura.set_power(0.0)


static func gesture_points(origin: Vector2, destination: Vector2, base_hover: Vector2, clearance: float, sweep_distance: float) -> PackedVector2Array:
	var direction := (destination - origin).normalized()
	if direction.is_zero_approx():
		direction = Vector2.RIGHT
	# Clearance is retained in the signature for saved-resource/test compatibility.
	# The authored hover is deliberately the same recognizable lock in all eight
	# directions; only the command endpoint changes.
	return PackedVector2Array([base_hover, base_hover + direction * sweep_distance])


## Builds a straight command followed by the shortest clockwise/counterclockwise
## bounded-radius arc and its tangent line to the offscreen home.
static func build_gesture_path(lock: Vector2, swipe_end: Vector2, rest: Vector2, requested_radius: float, curve_samples := 96, straight_samples := 12) -> Dictionary:
	var direction := (swipe_end - lock).normalized()
	if direction.is_zero_approx():
		direction = (rest - lock).normalized()
	if direction.is_zero_approx():
		direction = Vector2.RIGHT
	var endpoint_distance := swipe_end.distance_to(rest)
	var effective_radius := minf(maxf(requested_radius, 1.0), endpoint_distance * 0.49)
	var clockwise := _turn_candidate(swipe_end, direction, rest, effective_radius, 1)
	var counterclockwise := _turn_candidate(swipe_end, direction, rest, effective_radius, -1)
	var chosen: Dictionary
	if clockwise.is_empty():
		chosen = counterclockwise
	elif counterclockwise.is_empty():
		chosen = clockwise
	elif float(clockwise.total_length) <= float(counterclockwise.total_length) + 0.001:
		chosen = clockwise
	else:
		chosen = counterclockwise
	var points := PackedVector2Array([lock])
	var cumulative := PackedFloat32Array([0.0])
	for index in range(1, maxi(straight_samples, 2) + 1):
		var point := lock.lerp(swipe_end, float(index) / float(maxi(straight_samples, 2)))
		cumulative.append(cumulative[-1] + points[-1].distance_to(point))
		points.append(point)
	var join_index := points.size() - 1
	var arc_angle: float = chosen.arc_angle
	var arc_samples := maxi(12, ceili(arc_angle / (TAU / float(maxi(curve_samples, 24)))))
	for index in range(1, arc_samples + 1):
		var angle: float = float(chosen.start_angle) + float(chosen.turn_sign) * arc_angle * float(index) / float(arc_samples)
		var point: Vector2 = chosen.center + Vector2.RIGHT.rotated(angle) * effective_radius
		cumulative.append(cumulative[-1] + points[-1].distance_to(point))
		points.append(point)
	var turn_end_index := points.size() - 1
	for index in range(1, 25):
		var point: Vector2 = chosen.tangent.lerp(rest, float(index) / 24.0)
		cumulative.append(cumulative[-1] + points[-1].distance_to(point))
		points.append(point)
	return {
		"points": points,
		"cumulative_lengths": cumulative,
		"straight_length": lock.distance_to(swipe_end),
		"total_length": cumulative[-1],
		"join_index": join_index,
		"turn_end_index": turn_end_index,
		"turn_sign": chosen.turn_sign,
		"effective_radius": effective_radius,
		"turn_center": chosen.center,
		"tangent_point": chosen.tangent,
	}


static func _turn_candidate(start: Vector2, heading: Vector2, target: Vector2, radius: float, turn_sign: int) -> Dictionary:
	var normal := Vector2(-heading.y, heading.x)
	var center := start + normal * float(turn_sign) * radius
	var to_target := target - center
	var center_distance := to_target.length()
	if center_distance <= radius:
		return {}
	var offset_angle := acos(clampf(radius / center_distance, -1.0, 1.0))
	var start_radius := start - center
	var start_angle := start_radius.angle()
	for tangent_angle in [to_target.angle() + offset_angle, to_target.angle() - offset_angle]:
		var radial := Vector2.RIGHT.rotated(tangent_angle)
		var tangent := center + radial * radius
		var travel_heading := Vector2(-radial.y, radial.x) * float(turn_sign)
		var home_heading := (target - tangent).normalized()
		if travel_heading.dot(home_heading) < 0.999:
			continue
		var arc_angle := fposmod(tangent_angle - start_angle, TAU) if turn_sign > 0 else fposmod(start_angle - tangent_angle, TAU)
		return {
			"center": center,
			"tangent": tangent,
			"start_angle": start_angle,
			"arc_angle": arc_angle,
			"turn_sign": turn_sign,
			"total_length": radius * arc_angle + tangent.distance_to(target),
		}
	return {}


## Adds a normalized travel-time lookup to an arc-length path. Speed values are
## relative weights; total gesture duration remains authoritative.
static func build_path_timing(path: Dictionary, launch_speed: float, turn_speed: float, exit_speed: float) -> void:
	var lengths: PackedFloat32Array = path.cumulative_lengths
	var total_length: float = maxf(float(path.total_length), 0.001)
	var straight_length: float = clampf(float(path.straight_length), 0.0, total_length)
	var safe_launch := maxf(launch_speed, 0.05)
	var safe_exit := maxf(exit_speed, 0.05)
	var safe_turn := clampf(turn_speed, 0.05, minf(safe_launch, safe_exit))
	var times := PackedFloat32Array([0.0])
	for index in range(1, lengths.size()):
		var segment_distance := float(lengths[index] - lengths[index - 1])
		var midpoint := (float(lengths[index]) + float(lengths[index - 1])) * 0.5
		var weight: float
		if midpoint <= straight_length:
			var phase := midpoint / maxf(straight_length, 0.001)
			weight = lerpf(safe_launch, safe_turn, smoothstep(0.0, 1.0, phase))
		else:
			var phase := (midpoint - straight_length) / maxf(total_length - straight_length, 0.001)
			weight = lerpf(safe_turn, safe_exit, smoothstep(0.0, 1.0, phase))
		times.append(times[-1] + segment_distance / maxf(weight, 0.001))
	var total_time := maxf(times[-1], 0.001)
	for index in range(times.size()):
		times[index] /= total_time
	path["cumulative_times"] = times
	path["effective_turn_speed"] = safe_turn


static func sample_timed_path(path: Dictionary, time_progress: float) -> Dictionary:
	var times: PackedFloat32Array = path.cumulative_times
	var lengths: PackedFloat32Array = path.cumulative_lengths
	var points: PackedVector2Array = path.points
	var progress := clampf(time_progress, 0.0, 1.0)
	var upper := 1
	if times.size() < 2:
		return {"position": points[0], "distance": 0.0}
	while upper < times.size() - 1 and float(times[upper]) < progress:
		upper += 1
	var lower := maxi(upper - 1, 0)
	var span := maxf(float(times[upper] - times[lower]), 0.000001)
	var local := clampf((progress - float(times[lower])) / span, 0.0, 1.0)
	return {
		"position": points[lower].lerp(points[upper], local),
		"distance": lerpf(float(lengths[lower]), float(lengths[upper]), local),
	}


static func knockoff_side(origin: Vector2, destination: Vector2, random: RandomNumberGenerator) -> int:
	var delta_x := destination.x - origin.x
	if absf(delta_x) > 0.5:
		return 1 if delta_x > 0.0 else -1
	return -1 if random.randi_range(0, 1) == 0 else 1


static func capture_collision_depths(king_origin: Vector2, target: Vector2, destination_depth := 0) -> Dictionary:
	# Keep the collision pair inside the destination row's depth band so a
	# naturally nearer row continues to occlude both pieces. Only their local
	# ordering changes with the direction of impact.
	var arrives_from_below := king_origin.y > target.y + 0.5
	return {
		"king": destination_depth + 1 if arrives_from_below else destination_depth,
		"defender": destination_depth if arrives_from_below else destination_depth + 1,
	}


static func build_ballistic_knockoff(king_origin: Vector2, king_destination: Vector2, defender_origin: Vector2, viewport_size: Vector2, visual_radius: float, horizontal_speed: float, upward_speed: float, gravity: float, random: RandomNumberGenerator, sample_count := 64) -> Dictionary:
	var side := knockoff_side(king_origin, king_destination, random)
	var initial_velocity := Vector2(float(side) * maxf(horizontal_speed, 1.0), -maxf(upward_speed, 0.0))
	var safe_gravity := maxf(gravity, 1.0)
	var duration := ballistic_exit_time(defender_origin, initial_velocity, safe_gravity, viewport_size, maxf(visual_radius, 0.0))
	var points := PackedVector2Array()
	for index in range(maxi(sample_count, 2) + 1):
		points.append(ballistic_position(defender_origin, initial_velocity, safe_gravity, duration * float(index) / float(maxi(sample_count, 2))))
	return {
		"side": side,
		"initial_velocity": initial_velocity,
		"gravity": safe_gravity,
		"duration": duration,
		"points": points,
		"target": points[-1],
	}


static func ballistic_position(origin: Vector2, initial_velocity: Vector2, gravity: float, time: float) -> Vector2:
	return origin + initial_velocity * time + Vector2(0.0, 0.5 * gravity * time * time)


static func ballistic_exit_time(origin: Vector2, initial_velocity: Vector2, gravity: float, viewport_size: Vector2, radius: float) -> float:
	var candidates: Array[float] = []
	if initial_velocity.x > 0.0:
		candidates.append((viewport_size.x + radius - origin.x) / initial_velocity.x)
	elif initial_velocity.x < 0.0:
		candidates.append((-radius - origin.x) / initial_velocity.x)
	_append_positive_roots(candidates, 0.5 * gravity, initial_velocity.y, origin.y + radius)
	_append_positive_roots(candidates, 0.5 * gravity, initial_velocity.y, origin.y - viewport_size.y - radius)
	var earliest := 8.0
	for candidate in candidates:
		if candidate > 0.0:
			earliest = minf(earliest, candidate)
	return maxf(earliest, 0.01)


static func _append_positive_roots(results: Array[float], a: float, b: float, c: float) -> void:
	var discriminant := b * b - 4.0 * a * c
	if discriminant < 0.0:
		return
	var root := sqrt(discriminant)
	results.append((-b - root) / (2.0 * a))
	results.append((-b + root) / (2.0 * a))


static func piece_visual_radius(piece: PieceView) -> float:
	if not is_instance_valid(piece) or piece.sprite == null or piece.sprite.texture == null:
		return 32.0
	var width := float(piece.sprite.texture.get_width()) * absf(piece.sprite.scale.x)
	var height := float(piece.sprite.texture.get_height()) * absf(piece.sprite.scale.y)
	var local_radius := Vector2(width * 0.5, height).length()
	return local_radius * maxf(absf(piece.scale.x), absf(piece.scale.y))


static func _arc(start: Vector2, finish: Vector2, progress: float, height: float) -> Vector2:
	var p := clampf(progress, 0.0, 1.0)
	return start.lerp(finish, p) + Vector2.UP * (4.0 * height * p * (1.0 - p))


func _tween_position(node: Node2D, target: Vector2, duration: float) -> void:
	var tween := create_tween()
	tween.tween_property(node, "position", target, duration * board.animation_duration_scale).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	await tween.finished


static func _cubic_bezier(start: Vector2, control_a: Vector2, control_b: Vector2, finish: Vector2, progress: float) -> Vector2:
	var p := clampf(progress, 0.0, 1.0)
	var inverse := 1.0 - p
	return inverse * inverse * inverse * start + 3.0 * inverse * inverse * p * control_a + 3.0 * inverse * p * p * control_b + p * p * p * finish


func _exit_tree() -> void:
	if is_instance_valid(hand) and hand.magical_foreground_active:
		hand.set_magical_foreground(false, self)
	if is_instance_valid(king_aura): king_aura.clear_targets()
	if is_instance_valid(hand_aura): hand_aura.clear_targets()
	if is_instance_valid(connection_anchor): connection_anchor.queue_free()
	if is_instance_valid(stone_sprite): stone_sprite.queue_free()
