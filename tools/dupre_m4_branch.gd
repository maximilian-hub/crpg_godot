extends SceneTree
## Offline grader only. Materialize a legal challenge in the settled core so
## a NEW decision can be made without passing it the challenge or prior line.
const Audit := preload("res://tools/dupre_previous_defense_audit.gd")
const Desc := preload("res://tools/dupre_last_defense_audit.gd")
const Mortar := preload("res://scripts/core/pure/cannon_core_rules.gd")

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args:=OS.get_cmdline_user_args()
	var fixture=JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var req=JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	var s:ChessCoreState=ClassicChessCore.import_position(ChessPositionCodec.from_dictionary(fixture.position).position).state
	var actor:=s.current_turn
	var facts:=[]
	for m in req.prefix:
		var found:=false
		for a in ClassicChessCore.legal_actions(s,s.current_turn):
			if not Audit.matches(m,Desc.descriptor(a)): continue
			var mover:=s.piece_by_id(a.piece_id)
			var targets:=[]
			if mover.type_id==&"cannon_king" and a.kind==ChessCoreAction.Kind.ACTIVE_ABILITY:
				for p in s.pieces:
					if p.color!=mover.color and p.coordinate in Mortar.area(a.target):
						targets.append({"id":p.piece_id,"type":p.type_id})
			s=Audit.step(s,a)
			if s==null:
				quit(1)
				return
			var current:=s.piece_by_id(a.piece_id)
			facts.append({"shot_targets":targets,"type_before":mover.type_id,
				"type_at_target":s.occupant(a.target).type_id if s.occupant(a.target)!=null else "",
				"mover_survives":current!=null})
			found=true
			break
		if not found:
			quit(1)
			return
	var output:={"facts":facts,"terminal":s.battle_over}
	if req.get("immediate",false): output["immediate"]=Audit.immediate(s,actor)
	if req.has("challenge"):
		var best:ChessCoreState
		var chosen:={}
		var priority:=-1
		for a in ClassicChessCore.legal_actions(s,s.current_turn):
			var rank:=-1
			match String(req.challenge):
				"Qb8":
					if a.from==Vector2i(2,1) and a.target==Vector2i(0,1): rank=1
				"f2":
					if a.from==Vector2i(5,5) and a.target==Vector2i(6,5): rank=1
				"Kh7":
					if a.from==Vector2i(0,7) and a.target==Vector2i(1,7): rank=1
				"evade":
					# Move the queen or a valuable target clear of the actual
					# or intended shot. Never infer damage from range alone.
					var p:=s.piece_by_id(a.piece_id)
					var anchor:=Vector2i(int(req.anchor[0]),int(req.anchor[1]))
					if a.kind==ChessCoreAction.Kind.MOVE and a.from in Mortar.area(anchor):
						rank=10 if p.type_id==&"queen" else int(DupreClassicCoreBackend._material_value(p))
						if p.is_king(): rank=9
						if rank<3: rank=-1
			if rank<=priority: continue
			var next:=Audit.step(s,a)
			if next==null:
				quit(1)
				return
			if req.challenge=="evade":
				var moved:=next.piece_by_id(a.piece_id)
				if moved==null or moved.coordinate in Mortar.area(Vector2i(int(req.anchor[0]),int(req.anchor[1]))): continue
			best=next
			chosen=Desc.descriptor(a)
			priority=rank
		output["challenge"]=chosen
		if best!=null: output["position"]=ChessPositionCodec.to_dictionary(ClassicChessCore.export_position(best))
	print("BRANCH ",JSON.stringify(output))
	quit()
