extends "res://tools/dupre_depth_ladder.gd"
## Read-only observer. super.visit is ALWAYS called; nothing here returns a
## cached value, reorders a move, or influences a search window.
var keyed := false
var ids := {}
var rows := []
var key_us := 0
var intern_us := 0
var key_bytes := 0
var unique_bytes := 0

# Encode typed values, not JSON numbers, object addresses or a truncated hash.
# Array order (including piece/effect order) and nested dictionary insertion
# order are retained conservatively. The lookup indexes are derived from the
# ordered primary records; perf counters and analysis memoization are not rules.
static func state_bytes(s: ChessCoreState) -> PackedByteArray:
	var pcs:=[]; var effects:=[]; var entities:=[]
	for p in s.pieces:
		pcs.append([p.type_id,p.piece_id,p.color,p.coordinate,p.max_hp,p.current_hp,p.attack_power,
			p.has_moved,p.stunned,p.stun_timer,p.current_cooldown,p.cooldown_reset_pending,
			p.initial_cooldown_turn_pending,p.granted_movement_types,p.custom_state])
	for e in s.tile_effects:
		effects.append([e.effect_id,e.type_id,e.coordinate,e.owner_color,e.source_piece_id,e.custom_state])
	for e in s.autonomous_entities:
		entities.append([e.entity_id,e.type_id,e.coordinate,e.owner_color,e.source_piece_id,e.target_piece_id,e.custom_state])
	var choice:=[]; var queue:=[]
	if s.pending_choice!=null:
		var c:=s.pending_choice
		choice=[c.kind,c.piece_id,c.target_piece_id,c.action_type,c.sequence,c.event_coordinate,
			c.options,c.remaining_selections,c.previous_split_square]
	for r in s.reaction_queue:
		queue.append([r.calling_piece_id,r.action_type,r.priority,r.sequence,r.event_coordinate])
	return var_to_bytes([s.board_size,s.board_type,pcs,effects,entities,s.current_turn,s.last_move,
		s.battle_over,s.battle_result,s.defeated_king_colors,s.random_states,s.lunacy_by_color,
		s.socratic_turns_by_color,s.global_turn_number,s.consecutive_forced_passes,s.next_state_id,
		choice,queue,s.next_reaction_sequence,s.resolution_context,s.active_ability_cooldowns_disabled,
		s.socratic_resolution_color])

func visit(s: ChessCoreState, left: int, alpha: float, beta: float, ply: int, first: String, on_hint: bool, siblings: Variant=null) -> Dictionary:
	var sid:=-1
	if keyed:
		var start:=Time.get_ticks_usec()
		var bytes:=state_bytes(s)
		var mid:=Time.get_ticks_usec()
		key_us+=mid-start
		key_bytes+=bytes.size()
		sid=ids.get(bytes,-1)
		if sid<0:
			sid=ids.size()
			ids[bytes]=sid
			unique_bytes+=bytes.size()
		intern_us+=Time.get_ticks_usec()-mid
	var index:=rows.size()
	rows.append(null)
	var before:=resolutions
	var start:=Time.get_ticks_usec()
	var result:=super.visit(s,left,alpha,beta,ply,first,on_hint,siblings)
	var elapsed:=Time.get_ticks_usec()-start
	# The parent has ALREADY resolved the incoming edge by entry. Only count
	# transitions below this node. Row intervals are half-open DFS preorder.
	rows[index]=[sid,ply,left,rows.size(),resolutions-before,elapsed,
		null if is_inf(alpha) else alpha,null if is_inf(beta) else beta,
		result.get("value"),left==0 or s.battle_over]
	return result
