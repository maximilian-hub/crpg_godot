extends "res://tools/dupre_native/judgment_oracle.gd"
## The original oracle restores promotion and Raise Dead, both without a
## recipient. Rebuild the grant prompt with its target before asking the policy.
func _grade(item: Dictionary) -> Dictionary:
	var row := super._grade(item)
	var state: Dictionary = item.state
	if state.choice==null or state.choice.kind!="movement_type_grant": return row
	var s := _decode(state.position)
	s.pieces.assign(state.piece_order.map(func(id): return s.piece_by_id(id)))
	var c := ChessCoreChoice.new()
	c.piece_id = state.choice.piece_id
	c.target_piece_id = state.choice.target_piece_id
	c.kind = &"movement_type_grant"
	for raw in state.choice.options: c.options.append(_option(raw))
	s.pending_choice = c
	var before := immutable(s)
	row.policy = plain(Backend.policy_option(s,c))
	_require(row.policy in state.choice.options and immutable(s)==before,"invalid choice")
	return row
