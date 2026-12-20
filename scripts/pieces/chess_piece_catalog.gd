extends RefCounted
class_name ChessPieceCatalog

const FOOL_ARMY := &"fool_king"

const DEFINITIONS := {
	&"checker": {"name": "Checker", "script": preload("res://scripts/pieces/checker.gd"), "art": &"checker", "palette": false, "palette_group": &"hidden"},
	&"pawn": {"name": "Pawn", "script": preload("res://scripts/pieces/pawn.gd"), "art": &"pawn", "palette": true, "palette_group": &"ordinary", "palette_order": 0},
	&"knight": {"name": "Knight", "script": preload("res://scripts/pieces/knight.gd"), "art": &"knight", "palette": true, "palette_group": &"ordinary", "palette_order": 1},
	&"bishop": {"name": "Bishop", "script": preload("res://scripts/pieces/bishop.gd"), "art": &"bishop", "palette": true, "palette_group": &"ordinary", "palette_order": 2},
	&"rook": {"name": "Rook", "script": preload("res://scripts/pieces/rook.gd"), "art": &"rook", "palette": true, "palette_group": &"ordinary", "palette_order": 3},
	&"queen": {"name": "Queen", "script": preload("res://scripts/pieces/queen.gd"), "art": &"queen", "palette": true, "palette_group": &"ordinary", "palette_order": 4},
	&"classic_king": {"name": "Classic King", "script": preload("res://scripts/pieces/classic_king.gd"), "art": &"king", "palette": true, "palette_group": &"king", "palette_order": 0},
	&"arakne_king": {"name": "Arakne King", "script": preload("res://scripts/pieces/arakne_king.gd"), "art": &"arakne_king", "palette": true, "palette_group": &"king", "palette_order": 1},
	&"minotaur_king": {"name": "Minotaur King", "script": preload("res://scripts/pieces/minotaur_king.gd"), "art": &"minotaur_king", "palette": true, "palette_group": &"king", "palette_order": 2},
	&"necromancer_king": {"name": "Necromancer King", "script": preload("res://scripts/pieces/necromancer_king.gd"), "art": &"necromancer_king", "palette": true, "palette_group": &"king", "palette_order": 3},
	&"wraith_king": {"name": "Wraith King", "script": preload("res://scripts/pieces/wraith_king.gd"), "art": &"wraith_king", "palette": true, "palette_group": &"king", "palette_order": 4},
	&"rhetorician_king": {"name": "Rhetorician King", "script": preload("res://scripts/pieces/rhetorician_king.gd"), "art": &"rhetorician_king", "palette": true, "palette_group": &"king", "palette_order": 5},
	&"cannon_king": {"name": "Cannon King", "script": preload("res://scripts/pieces/cannon_king.gd"), "art": &"cannon_king", "palette": true, "palette_group": &"king", "palette_order": 6},
	&"quarterly_initiative_king": {"name": "Quarterly Initiative King", "script": preload("res://scripts/pieces/quarterly_initiative_king.gd"), "art": &"quarterly_initiative_king", "palette": true, "palette_group": &"king", "palette_order": 7},
	&"archer_king": {"name": "Archer King", "script": preload("res://scripts/pieces/archer_king.gd"), "art": &"archer_king", "palette": true, "palette_group": &"king", "palette_order": 8},
	&"slime_king": {"name": "Slime King", "script": preload("res://scripts/pieces/slime_king.gd"), "art": &"slime_king", "palette": true, "palette_group": &"king", "palette_order": 9},
	&"leviathan_king": {"name": "Leviathan King", "script": preload("res://scripts/pieces/leviathan_king.gd"), "art": &"leviathan_king", "palette": true, "palette_group": &"king", "palette_order": 10},
	&"bone_pawn": {"name": "Bone Pawn", "script": preload("res://scripts/pieces/bone_pawn.gd"), "art": &"bone_pawn", "palette": false, "palette_group": &"hidden", "palette_order": 0},
	&"slime_pawn": {"name": "Slime Pawn", "script": preload("res://scripts/pieces/slime_pawn.gd"), "art": &"slime_pawn", "palette": false, "palette_group": &"hidden", "palette_order": 1},
}

static func footprint(type_id: StringName, anchor: Vector2i) -> Array[Vector2i]:
	if type_id == &"leviathan_king":
		return [anchor, anchor + Vector2i.RIGHT, anchor + Vector2i.DOWN, anchor + Vector2i.ONE]
	return [anchor]


static func normalize_type_id(type_id: StringName) -> StringName:
	return &"classic_king" if type_id == &"king" else type_id

static func has_type(type_id: StringName) -> bool:
	return DEFINITIONS.has(normalize_type_id(type_id))

static func get_definition(type_id: StringName) -> Dictionary:
	return DEFINITIONS.get(normalize_type_id(type_id), {}).duplicate()

static func get_type_ids(include_hidden := false) -> Array[StringName]:
	var result: Array[StringName] = []
	for type_id in DEFINITIONS:
		if include_hidden or DEFINITIONS[type_id]["palette"]:
			result.append(type_id)
	result.sort()
	return result

static func get_palette_type_ids(group: StringName) -> Array[StringName]:
	var result: Array[StringName] = []
	for type_id in DEFINITIONS:
		var definition: Dictionary = DEFINITIONS[type_id]
		if definition.get("palette", false) and definition.get("palette_group", &"") == group:
			result.append(type_id)
	result.sort_custom(func(a: StringName, b: StringName): return int(DEFINITIONS[a].get("palette_order", 0)) < int(DEFINITIONS[b].get("palette_order", 0)))
	return result

## Army choices include Fool even though its army has no royal board piece.
static func get_army_type_ids() -> Array[StringName]:
	var choices := get_palette_type_ids(&"king")
	choices.append(FOOL_ARMY)
	return choices

static func army_name(type_id: StringName) -> String:
	return "Fool’s King" if type_id == FOOL_ARMY else String(DEFINITIONS[type_id]["name"])

static func create_palette_preview(type_id: StringName, color: String) -> ModelPiece:
	var preview := create_piece(&"checker" if type_id == FOOL_ARMY else type_id, color, Vector2i.ZERO)
	if type_id == FOOL_ARMY and preview is CheckerPiece:
		preview.crowned = true
	return preview

static func create_piece(type_id: StringName, color: String, coordinate: Vector2i) -> ModelPiece:
	var normalized := normalize_type_id(type_id)
	if not DEFINITIONS.has(normalized) or color not in ["white", "black"]:
		return null
	var script: Script = DEFINITIONS[normalized]["script"]
	var piece: ModelPiece = script.new(color, coordinate)
	return piece
