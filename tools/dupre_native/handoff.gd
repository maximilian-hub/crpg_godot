extends "res://tools/dupre_native/player.gd"
## Negative controls. Inject changes only after the native decision returns.
var fault := ""


class BrokenPath extends Native:
	func run(s: ChessCoreState) -> Dictionary:
		var r := super.run(s)
		r.line[0].path = [[-1,-1]]
		return r


func _new_search() -> PromotionLadder:
	if fault == "route": return BrokenPath.new()
	return super._new_search()


func _play(item: Dictionary) -> Dictionary:
	fault = item.fault
	return await super._play(item)


func _turn(item: Dictionary,cpu: ChessCpuPlayer,_other: ChessCpuPlayer,_start: ChessCoreState) -> Dictionary:
	var before := cpu.model.capture_position()
	var thought: ChessAiThought = await cpu.think()
	_require(active.engine is Native and active.engine.calls==1,"expected native search")
	if fault == "route":
		_require(thought==null,"accepted a fabricated path")
	else:
		if not _require(thought!=null,"missing decision"): return {}
		if item.promotion:
			_require(cpu is PromotionCpu and cpu.planned.get("promotion")=="knight","missing underpromotion")
		match fault:
			"stale":
				_require(cpu.model.load_position(before) and cpu.model.position_revision!=thought.model_revision,
					"failed to change revision")
			"cancel":
				cpu.cancel_pending_schedule()
				_require(cpu.last_thought==null and cpu.planned.is_empty(),"kept cancelled plan")
			"revalidate": thought.path.append(Vector2i(-1,-1))
			_: _require(false,"unknown fault")
	_require(not await cpu.execute_thought(),"executed invalidated thought")
	_require(ChessPositionCodec.to_dictionary(before)==ChessPositionCodec.to_dictionary(cpu.model.capture_position()),
		"board changed")
	return {"id":item.id,"blocked":true,"search":{}}
