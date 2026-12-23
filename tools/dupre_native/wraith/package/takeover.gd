extends "res://tools/dupre_native/wraith/display/automatic.gd"
## Keep the clock trace alongside the normal takeover record. Both come
## from the same run of the packaged controller.
func exercise() -> void:
	await super.exercise()
	var trace: Dictionary = results.pop_back()
	if not check(trace.id=="trace","No Auto trace"): return
	var file := FileAccess.open(folder+"/trace.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(trace.runs))
	file.close()
