extends "res://tools/dupre_promotion_probe.gd"
## Same player, model, public history and choice accounting in both arms.
## Only the candidate checks a potential win after the first iteration.
var verify := false


func _new_search() -> PromotionLadder:
	var engine := super._new_search()
	engine.verify_immediate = verify
	engine.charge_all_choices = true
	return engine


func _play(item: Dictionary) -> Dictionary:
	if not _require(item.arm in ["choices","combined"],"unknown combination"): return {}
	verify = item.arm=="combined"
	var request := item.duplicate()
	request.arm = "choices"
	return await super._play(request)


func _turn(item: Dictionary, cpu: ChessCpuPlayer, other: ChessCpuPlayer, start: ChessCoreState) -> Dictionary:
	var row := await super._turn(item,cpu,other,start)
	var model := cpu.model
	if row.is_empty() or not replay.is_empty() or model.battle_over or model.current_turn!=cpu.controlled_color:
		return row
	var first := active.engine
	var next := _decode(ChessPositionCodec.to_dictionary(model.capture_position()))
	var request := item.duplicate()
	request.id = item.id+".follow"
	# Only the settled state and history carry over. The first forecast
	# and its predicted second move never enter the next decision.
	row["follow"] = await super._turn(request,cpu,other,next)
	_require(cpu.brain==active and first!=active.engine,"expected one player and two searches")
	return row
