extends RefCounted
## Independent Godot reference. Use the same base values as the ordinary
## on-board count, without giving off-board pieces an attack or mobility.
static func stored(s: ChessCoreState, perspective: String) -> int:
	if s.battle_over: return 0
	var total := 0
	for p in s.pieces:
		if p.type_id != &"slime_king": continue
		var held := SlimeCoreRules.engulfed_snapshot(p)
		if held.is_empty(): continue
		var value := int(DupreClassicCoreBackend.MATERIAL_VALUES[StringName(held.type)]) * 10
		total += value if held.color == perspective else -value
	return total
