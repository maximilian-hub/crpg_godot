extends "res://tools/dupre_native/wraith/timed/observer.gd"
## One active search at a time across four headless processes. Wait outside
## the measured turn, then create a fresh board and CPU for each observation.

func _play(item: Dictionary) -> Dictionary:
	var gate := String(item.gate)
	var index := int(item.index)
	var limit := Time.get_ticks_msec() + 60000
	while not FileAccess.file_exists(gate+str(index)):
		if not _require(Time.get_ticks_msec() < limit, "waiting for previous board"): return {}
		OS.delay_msec(5)
	await process_frame
	var row := await super._play(item)
	if row.is_empty(): return {}
	var signal_file := FileAccess.open(gate+str(index+1),FileAccess.WRITE)
	if not _require(signal_file != null, "could not release next worker"): return {}
	signal_file.store_string(item.id)
	signal_file.close()
	return row
