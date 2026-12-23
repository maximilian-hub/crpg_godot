extends "res://tools/dupre_native/wraith/display/controls.gd"
## Align frame intervals with the worker and the later presentation. Include
## gaps that straddle either end of a decision in its timing envelope.
var traces := []
var origin := 0


func begin(key: String) -> void:
	super.begin(key)
	origin = previous
	traces.append({"id":key,"offset":metrics[key].size(),"events":[]})


func mark(kind: String) -> void:
	if not phase.is_empty():
		traces.back().events.append([kind,Time.get_ticks_usec()-origin])


func exercise() -> void:
	for cpu in box.workers.values():
		cpu.thinking_changed.connect(func(active): mark("thinking" if active else "returned"))
	box.model.primary_action_committed.connect(func(_action): mark("commit"))
	box.model.settled_action_completed.connect(func(): mark("settled"))
	await super.exercise()
	results.append({"id":"trace","runs":traces})
