extends RefCounted
## Independent, untimed board verdicts. No calls from the timed ordering path.
const Cert := preload("res://tools/dupre_king_net_check.gd")
const Audit := preload("res://tools/dupre_previous_defense_audit.gd")

static func run(pos: ChessPosition, requests: Dictionary) -> Dictionary:
	var imported := ClassicChessCore.import_position(pos)
	if not imported.ok: return {"error":"invalid input position"}
	var initial: ChessCoreState = imported.state
	var side := initial.current_turn
	var result := []
	for nomination in requests.nominations:
		var root := Cert.find_action(initial, nomination.root)
		if root == null: return {"error":"missing legal root/path"}
		var child := Audit.step(initial, root)
		if child == null or child.battle_over or child.current_turn == side: return {"error":"unsettled parent"}
		for alternative in nomination.contenders:
			var setup := Cert.find_action(child, alternative.action)
			if setup == null: return {"error":"missing legal setup/path"}
			var leaf := Audit.step(child, setup)
			if leaf == null: return {"error":"unsettled nomination"}
			var has_attack := false
			for p in leaf.pieces:
				if not p.is_king() or p.color != side: continue
				var moved := leaf.piece_by_id(setup.piece_id)
				if moved != null and moved.color != p.color and moved.attack_power >= p.current_hp:
					for sq in ChessPieceCatalog.footprint(p.type_id, p.coordinate):
						if ClassicChessCore.directly_attacks_square(leaf, moved, sq): has_attack = true
			var oracle := Audit.escape(leaf, side)
			result.append({"root":nomination.root,"setup":alternative.action,"actual_direct_threat":has_attack,
				"promoted":Audit.matches(alternative.action, nomination.setup),"original_rank":alternative.rank,
				"priority":alternative.score,"status":oracle.status,"defense":oracle.get("defense", {})})
	var checked := 0
	for proof in requests.losses:
		var leaf := initial
		for d in [proof.root, proof.setup]:
			var a := Cert.find_action(leaf, d)
			if a == null: return {"error":"illegal proof path"}
			leaf = Audit.step(leaf, a)
			if leaf == null: return {"error":"invalid proof step"}
		if proof.status != "loss" or not Cert.verify(leaf, proof, side):
			return {"error":"failed independent certificate replay"}
		checked += 1
	return {"rows":result,"checked_losses":checked}
