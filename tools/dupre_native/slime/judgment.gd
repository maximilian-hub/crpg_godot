extends "res://tools/dupre_native/judgment_oracle.gd"
## The older judgment probe does not restore the first Split square or
## whether the king has the next move. Recompute those choices in context.
func _grade(item: Dictionary) -> Dictionary:
	var result := super._grade(item)
	var state: Dictionary = item.state
	if state.choice == null or state.choice.kind not in ["split", "engulf_release"]: return result
	var s := _decode(state.position)
	s.pieces.assign(state.piece_order.map(func(id): return s.piece_by_id(id)))
	s.resolution_context = state.context
	var c := ChessCoreChoice.new()
	c.kind = StringName(state.choice.kind)
	c.piece_id = state.choice.piece_id
	c.remaining_selections = int(state.choice.remaining)
	c.previous_split_square = _option(state.choice.previous_split_square)
	for option in state.choice.options: c.options.append(_option(option))
	s.pending_choice = c
	var before := immutable(s)
	var option = Backend.policy_option(s,c)
	result.policy = plain(option)
	_require(option in c.options and immutable(s) == before, "invalid Slime choice")
	return result
