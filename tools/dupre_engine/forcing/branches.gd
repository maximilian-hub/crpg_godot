extends "res://tools/dupre_engine/proofs/proof.gd"
## Reuse a completed proof only inside this question. Every other branch,
## including all moves on the last turn, follows the full game referee.
var completed := {}
var references := 0


func _state(s: ChessCoreState, remaining: int) -> PackedByteArray:
	var exact := s.copy()
	# The core only consults history for en passant. Preserve every
	# two-rank move and keep the actual history when generating children.
	if not exact.last_move.is_empty():
		var origin: Vector2i = exact.last_move.from
		var dest: Vector2i = exact.last_move.to
		if absi(origin.x-dest.x)!=2: exact.last_move = {}
	return var_to_bytes([remaining,immutable(exact)])


func visit(s: ChessCoreState,remaining: int,ply: int,commands: int) -> bool:
	if remaining<2 or s.battle_over or s.pending_choice!=null:
		return super.visit(s,remaining,ply,commands)
	var key := _state(s,remaining)
	if cursor<tokens.size() and typeof(tokens[cursor]) in [TYPE_INT,TYPE_FLOAT] and tokens[cursor]==0:
		if not completed.has(key): return reject("unproved reference")
		cursor += 1
		references += 1
		return true
	if not super.visit(s,remaining,ply,commands): return false
	completed[key] = true
	return true


func _grade(item: Dictionary) -> Dictionary:
	completed = {}
	references = 0
	var row := super._grade(item)
	if row.has("summary"):
		row.summary.references = references
		row.summary.distinct = completed.size()
	completed.clear()
	return row
