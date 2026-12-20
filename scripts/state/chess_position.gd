extends Resource
class_name ChessPosition

const CURRENT_SCHEMA_VERSION := 5

@export var schema_version: int = CURRENT_SCHEMA_VERSION
@export var board_size := Vector2i(8, 8)
@export var board_type: StringName = &"default"
@export var pieces: Array[ChessPieceState] = []
@export var tile_effects: Array[ChessTileEffectState] = []
@export var autonomous_entities: Array[ChessAutonomousEntityState] = []
@export_enum("white", "black") var current_turn := "white"
@export var last_move: ChessLastMoveState = ChessLastMoveState.new()
@export var battle_over := false
@export var battle_result := ""
@export var defeated_king_colors: Array[String] = []
## Presence of a color identifies a Fool army; the value counts enemy captures.
@export var fool_captures := {}
@export var victory_reason := ""
@export var lunacy_by_color := {"white": 0, "black": 0}
@export var socratic_turns_by_color := {"white": 0, "black": 0}
## Model-owned random streams are part of reproducible authoritative state.
## Values are encoded as decimal strings by ChessPositionCodec so JSON never
## rounds their full 64-bit state.
@export var random_states := {}
@export var global_turn_number := 1
@export var active_ability_cooldowns_disabled := false
## High-water mark for deterministic piece/effect/entity IDs after reload.
@export var next_state_id := 1

func copy() -> ChessPosition:
	var result := ChessPosition.new()
	result.schema_version = schema_version
	result.board_size = board_size
	result.board_type = board_type
	for piece in pieces:
		result.pieces.append(piece.copy())
	for effect in tile_effects:
		result.tile_effects.append(effect.copy())
	for entity in autonomous_entities:
		result.autonomous_entities.append(entity.copy())
	result.current_turn = current_turn
	result.last_move = last_move.copy() if last_move != null else ChessLastMoveState.new()
	result.battle_over = battle_over
	result.battle_result = battle_result
	result.defeated_king_colors.assign(defeated_king_colors)
	result.fool_captures = fool_captures.duplicate()
	result.victory_reason = victory_reason
	result.lunacy_by_color = lunacy_by_color.duplicate(true)
	result.socratic_turns_by_color = socratic_turns_by_color.duplicate(true)
	result.random_states = random_states.duplicate(true)
	result.global_turn_number = global_turn_number
	result.active_ability_cooldowns_disabled = active_ability_cooldowns_disabled
	result.next_state_id = next_state_id
	return result
