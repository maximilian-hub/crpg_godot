extends SceneTree
const Trade:=preload("res://tools/dupre_compensation_probe.gd")
const Audit:=preload("res://tools/dupre_previous_defense_audit.gd")
const Desc:=preload("res://tools/dupre_last_defense_audit.gd")
const Census:=preload("res://tools/dupre_repeat_census.gd")
var errors:=[]
var checks:=0

func check(ok:bool,label:String) -> void:
	checks+=1
	if not ok: errors.append(label)

func match_action(s:ChessCoreState,d:Dictionary) -> ChessCoreAction:
	for a in ClassicChessCore.legal_actions(s,s.current_turn):
		if Audit.matches(d,Desc.descriptor(a)): return a
	errors.append("missing archived legal action")
	return null

func new_probe(own:String) -> Trade:
	var e:=Trade.new()
	e.terminal_distance=true; e.perspective=own; e.order="tactical"; e.sibling_first=true
	return e

func _initialize() -> void:
	var dir:=OS.get_cmdline_user_args()[0]
	var old=JSON.parse_string(FileAccess.get_file_as_string("res://tools/dupre_trade_results.json"))
	for c in old.controls:
		var s:ChessCoreState=ClassicChessCore.import_position(ChessPositionCodec.from_dictionary(c.position).position).state
		var bytes:=Census.state_bytes(s)
		var e:=new_probe(s.current_turn)
		e.exact_roots=true
		var r:=e.run(s)
		var matched:=false
		for row in r.root_rows:
			if Audit.matches(c.hit,row.action):
				matched=true
				check(row.bound=="exact" and row.value==c.exact_hit,"known queen hit score")
		check(matched and r.depth==3 and (r.value==999997 if c.hp==2 else absf(r.value)<999000),"true win preserved; extra HP not called terminal")
		check(Census.state_bytes(s)==bytes,"control mutated")
	var doc=JSON.parse_string(FileAccess.get_file_as_string(dir.path_join("wraith42.json")))
	var root:ChessCoreState=ClassicChessCore.import_position(ChessPositionCodec.from_dictionary(doc.position).position).state
	var bytes:=Census.state_bytes(root)
	var s:=root
	var hit:ChessCoreState; var taken:ChessCoreState
	var line:Array=old.accepted_prefix.duplicate()
	line.append(line[0]) # repeating the bishop hit is legal because it bounces
	for i in line.size():
		s=Audit.step(s,match_action(s,line[i]))
		if i==0: hit=s
		if i==1: taken=s
	var probe:=new_probe(root.current_turn)
	probe.origin=root; probe.entry=hit; probe.accepted=taken
	var got:=probe.visit(s,0,-INF,INF,3,JSON.stringify(line[0]),false)
	check(got.has("leaf_note") and got.value==probe.score(s,3)-10,"only one pawn of pressure discounted")
	check(probe.spent<=probe.PROBE_CAP and probe.cancels==1,"bounded work")
	if got.has("leaf_note"):
		var t:=Audit.step(s,match_action(s,got.leaf_note.evidence.defense))
		var replies:=ClassicChessCore.legal_actions(t,t.current_turn)
		check(replies.size()==got.leaf_note.evidence.answers,"all replies counted")
		for a in replies:
			var u:=Audit.step(t,a)
			check(u!=null and not (u.battle_over and u.battle_result==probe.perspective) and probe.balance(root)-probe.balance(u)>=5,"escape must withstand reply")
	for fault in ["clock","work","invalid"]:
		var e:=new_probe(root.current_turn)
		e.origin=root; e.entry=hit; e.accepted=taken
		if fault=="work": e.work_limit=1
		if fault=="invalid": e.after_step=func(_e,r): r.status=ChessCoreStepResult.Status.REJECTED
		if fault=="clock": e.after_step=func(w,_r): w.deadline=Time.get_ticks_usec()-1
		check(e.visit(s,0,-INF,INF,3,JSON.stringify(line[0]),false).is_empty() and e.cancels==0 and not e.stop.is_empty(),"aborted evidence unpublished: "+fault)
	check(Census.state_bytes(root)==bytes,"Wraith root mutated")
	if errors: printerr(errors)
	print("Compensation controls: ",checks," checks, ",errors.size()," failures")
	quit(1 if errors else 0)
