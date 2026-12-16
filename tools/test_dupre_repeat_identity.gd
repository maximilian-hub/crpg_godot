extends SceneTree
## Offline schema guard: adding authoritative script fields should make the
## census fail visibly instead of letting a stale identity look reusable.
const Census := preload("res://tools/dupre_repeat_census.gd")
var errors := []
var checks := 0

func check(ok: bool, label: String) -> void:
	checks+=1
	if not ok: errors.append(label)

func sensitivity(s: ChessCoreState, obj: Object, skip: Array) -> void:
	for p in obj.get_property_list():
		if not (p.usage & PROPERTY_USAGE_SCRIPT_VARIABLE) or p.name in skip: continue
		var name:String=p.name
		var old=obj.get(name)
		var alt
		match typeof(old):
			TYPE_BOOL: alt=not old
			TYPE_INT: alt=old+1
			TYPE_STRING: alt=old+"x"
			TYPE_STRING_NAME: alt=StringName(String(old)+"x")
			TYPE_VECTOR2I: alt=old+Vector2i.ONE
			TYPE_DICTIONARY:
				alt=old.duplicate(true)
				alt["test_extra"]=9223372036854775806
			TYPE_ARRAY:
				alt=old.duplicate()
				if not alt.is_empty(): alt.remove_at(0)
				else:
					errors.append("seed nonempty array before testing "+name)
					continue
			TYPE_OBJECT: alt=null
			_:
				errors.append("uncovered script property type: "+name)
				continue
		var before:=Census.state_bytes(s)
		obj.set(name,alt)
		check(Census.state_bytes(s)!=before,"omitted: "+name)
		obj.set(name,old)
		check(Census.state_bytes(s)==before,"restore: "+name)

func _initialize() -> void:
	var s:=ChessCoreState.new()
	var p:=ChessCorePiece.new()
	p.piece_id="a"
	p.granted_movement_types.append(&"knight")
	s.add_piece(p)
	var e:=ChessCoreTileEffect.new(); s.add_effect(e)
	var a:=ChessCoreAutonomousEntity.new(); s.add_entity(a)
	s.defeated_king_colors.append("black")
	s.pending_choice=ChessCoreChoice.new(); s.pending_choice.options.append(Vector2i.ONE)
	s.reaction_queue.append(ChessCoreReaction.new())
	for obj in [p,e,a,s.pending_choice,s.reaction_queue[0]]: sensitivity(s,obj,[])
	sensitivity(s,s,["occupancy","pieces_by_id","entities_by_id","effects_by_id","analysis_cache","performance_metrics"])
	s.random_states[&"lunacy"]=9223372036854775806
	p.custom_state={"nested":[{"value":0}]}
	var bytes:=Census.state_bytes(s)
	var clone:=s.copy()
	clone.analysis_cache["derived"]=123
	clone.performance_metrics=ChessCorePerformanceMetrics.new()
	check(bytes==Census.state_bytes(clone),"clone equality despite derived caches")
	var lookup:={}; lookup[bytes]=1
	check(lookup.get(Census.state_bytes(clone))==1,"independent byte buffer dictionary equality")
	clone.random_states[&"lunacy"]+=1
	check(bytes!=Census.state_bytes(clone),"adjacent full-width RNG values")
	s.pieces[0].custom_state.nested[0].value=1
	check(bytes!=Census.state_bytes(s),"nested custom state")
	var q:=p.copy(); q.piece_id="b"; q.coordinate=Vector2i.ONE; s.add_piece(q)
	bytes=Census.state_bytes(s); s.pieces.reverse()
	check(bytes!=Census.state_bytes(s),"preserve piece enumeration order")
	print("Identity checks: ",checks,"; failures: ",errors)
	quit(0 if errors.is_empty() else 1)
