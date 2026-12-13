extends RefCounted
## Evidence for a narrow timeout choice, not a score or a new search. Only
## armed when a king step and an ordinary capture of the sole checker compete.

var checker := ""
var captures_checker := false
var capturer := ""
var capture_square := Vector2i(-1,-1)
var king_id := ""
var king_hp := 0
var majors: Array[String] = []
var initial_balance := 0
var minimum_loss := 0
var ready := false
var unsafe_reply := false
var major_at := {}
var witness := {}


func observe_child(pieces: Array) -> void:
	var checker_present := false
	var capture_landed := false
	var king_intact := false
	var present := 0
	for p in pieces:
		if p.piece_id == checker: checker_present = true
		if captures_checker and p.piece_id == capturer and p.coordinate == capture_square: capture_landed = true
		if p.piece_id == king_id: king_intact = p.current_hp >= king_hp
		if p.piece_id in majors:
			present += 1
			major_at[p.coordinate] = p.piece_id
	var expected_checker_state := (capture_landed and not checker_present) if captures_checker else checker_present
	ready = king_intact and present == majors.size() and expected_checker_state


## The caller supplies the actual settled leaf, not a quiescence continuation.
## Material is counted only if the checking piece demonstrably took a major.
func observe_reply(reply: Dictionary, lookup: Callable, balance: Callable, battle_over: bool, unfavorable: bool) -> void:
	if not ready: return
	if captures_checker:
		if unsafe_reply: return
		var king = lookup.call(king_id)
		if battle_over or king == null or king.current_hp < king_hp:
			unsafe_reply = true
			return
		for id in majors:
			if lookup.call(id) == null:
				unsafe_reply = true
				return
	elif witness.is_empty() and unfavorable and not battle_over and reply.kind == ChessPrimaryAction.Kind.MOVE and reply.piece_id == checker:
		var victim: String = major_at.get(reply.target, "")
		if victim.is_empty() or lookup.call(victim) != null: return
		var attacker = lookup.call(checker)
		if attacker == null or attacker.coordinate != reply.target: return # Do not infer a contact kill from a remote effect.
		var loss := initial_balance - int(balance.call())
		if loss < minimum_loss: return
		var from: Vector2i = reply.from
		var to: Vector2i = reply.target
		witness = {"checker": checker, "major": victim, "net_material_loss": loss,
			"from": [from.x, from.y], "target": [to.x, to.y],
			"path": reply.path.map(func(sq: Vector2i): return [sq.x, sq.y])}
