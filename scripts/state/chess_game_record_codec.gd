extends RefCounted
class_name ChessGameRecordCodec

const RecordScript = preload("res://scripts/state/chess_game_record.gd")
const PerformanceTelemetry = preload("res://scripts/state/chess_ai_performance_telemetry.gd")
const MAX_FRAMES := 10000
const REPORT_FIELDS := ["category", "urgency", "observed", "expected", "reasoning"]


static func _encode_report(index: int, note: String, details: Dictionary) -> Dictionary:
	var entry := {"flagged_frame": index, "note": note}
	for field in REPORT_FIELDS:
		entry[field] = String(details.get(field, ""))
	return entry


static func to_dictionary(record) -> Dictionary:
	var reports: Array[Dictionary] = []
	for index in record.flagged_frames():
		var entry: Dictionary = record.frame_reports[index]
		reports.append(_encode_report(index, entry.note, entry.details))
	# Old readers see the earliest flag, unless the original game had a
	# standalone note. Keep that note separate from any later frame comments.
	var primary := _encode_report(-1, record.game_report.note, record.game_report.details)
	if not reports.is_empty() and not record.has_game_report():
		primary = reports.front().duplicate()
	var encoded_frames: Array[Dictionary] = []
	for index in range(record.frames.size()):
		var frame: Dictionary = record.frames[index]
		var position: ChessPosition = frame.get("position")
		encoded_frames.append({
			"index": index,
			"kind": String(frame.get("kind", &"gameplay")),
			"label": String(frame.get("label", "")),
			"position": ChessPositionCodec.to_dictionary(position),
			"action": _json_safe(frame.get("action", {})),
			"transition": String(frame.get("transition", &"action" if not frame.get("action", {}).is_empty() else &"snapshot")),
			"selections": _json_safe(frame.get("selections", [])),
			"ai": _json_safe(frame.get("ai", {})),
			"context": _json_safe(frame.get("context", {})),
		})
	return {
		"schema": "crpg_chess_record",
		"version": RecordScript.CURRENT_SCHEMA_VERSION,
		"record_id": record.record_id,
		"created_utc": record.created_utc,
		"build": {"id": record.build_id, "engine": record.engine_version, "platform": record.platform},
		"report": primary,
		"reports": reports,
		"provenance": _json_safe(record.provenance),
		"performance_summary": PerformanceTelemetry.summarize_frames(record.frames),
		"frames": encoded_frames,
	}


static func to_json(record, pretty := true) -> String:
	return JSON.stringify(to_dictionary(record), "  " if pretty else "")


static func from_json(text: String) -> Dictionary:
	var json := JSON.new()
	var error := json.parse(text)
	if error != OK:
		return {"record": null, "errors": ["JSON parse error at line %s: %s" % [json.get_error_line(), json.get_error_message()]], "warnings": []}
	if not json.data is Dictionary:
		return {"record": null, "errors": ["Game record JSON must contain an object."], "warnings": []}
	return from_dictionary(json.data)


static func from_dictionary(data: Dictionary) -> Dictionary:
	var errors: Array[String] = []
	var warnings: Array[String] = []
	if data.get("schema", "") != "crpg_chess_record": errors.append("Unknown game record schema.")
	var input_version := int(data.get("version", -1))
	if input_version not in [1, RecordScript.CURRENT_SCHEMA_VERSION]: errors.append("Unsupported game record version.")
	var raw_frames = data.get("frames", [])
	if not raw_frames is Array or raw_frames.is_empty():
		errors.append("Game record must contain at least one frame.")
		raw_frames = []
	if raw_frames.size() > MAX_FRAMES: errors.append("Game record exceeds the %d-frame limit." % MAX_FRAMES)
	var record = RecordScript.new()
	record.record_id = String(data.get("record_id", record.record_id))
	record.created_utc = String(data.get("created_utc", ""))
	var build = data.get("build", {})
	if build is Dictionary:
		record.build_id = String(build.get("id", "unknown"))
		record.engine_version = String(build.get("engine", "unknown"))
		record.platform = String(build.get("platform", "unknown"))
	var current_build := String(ProjectSettings.get_setting("application/config/version", "dev"))
	if record.build_id != current_build:
		warnings.append("Recording build '%s' differs from current build '%s'; historical reproduction is not guaranteed." % [record.build_id, current_build])
	_decode_reports(record, data, raw_frames.size(), errors)
	var provenance = data.get("provenance", {})
	record.provenance = provenance.duplicate(true) if provenance is Dictionary else {}
	for index in range(raw_frames.size()):
		var raw = raw_frames[index]
		if not raw is Dictionary:
			errors.append("Frame %d must be an object." % index)
			continue
		var decoded := ChessPositionCodec.from_dictionary(raw.get("position", {}))
		if decoded.position == null:
			for message in decoded.errors: errors.append("Frame %d: %s" % [index, message])
			continue
		record.frames.append({
			"kind": StringName(raw.get("kind", "gameplay")),
			"label": String(raw.get("label", "")),
			"position": decoded.position,
			"action": _dictionary_or_empty(raw.get("action", {})),
			"transition": StringName(raw.get("transition", "action" if not raw.get("action", {}).is_empty() else "snapshot")),
			"selections": _array_or_empty(raw.get("selections", [])),
			"ai": _dictionary_or_empty(raw.get("ai", {})),
			"context": _dictionary_or_empty(raw.get("context", {})),
		})
	_migrate_legacy_allocator_states(record, raw_frames)
	return {"record": record if errors.is_empty() else null, "errors": errors, "warnings": warnings}


static func _decode_reports(record, data: Dictionary, count: int, errors: Array[String]) -> void:
	var entries = data.get("reports", [])
	if not entries is Array or entries.size() > count:
		errors.append("Invalid frame report list.")
		return
	var primary = data.get("report")
	# A positive legacy index only mirrors a list entry in new files.
	var include_primary: bool = primary is Dictionary and (entries.is_empty() or primary.get("flagged_frame", -1) == -1)
	if include_primary: entries = [primary] + entries
	for i in range(entries.size()):
		var entry = entries[i]
		if not entry is Dictionary:
			errors.append("Each frame report must be an object.")
			return
		var index = entry.get("flagged_frame", -1)
		if not (index is int or index is float) or index != int(index) or index < (-1 if include_primary and i == 0 else 0) or index >= count:
			errors.append("Flagged frame is outside the timeline.")
			return
		if record.frame_reports.has(int(index)):
			errors.append("Duplicate report for frame %d." % (index + 1))
			return
		var details := {}
		for field in REPORT_FIELDS:
			if not entry.get(field, "") is String:
				errors.append("Invalid report field %s." % field)
				return
			details[field] = entry.get(field, "")
		if not entry.get("note", "") is String:
			errors.append("Invalid report note.")
			return
		var note: String = entry.get("note", "")
		if not entry.has("observed"): details.observed = note
		if details.values().all(func(value): return value.is_empty()): details.clear()
		if index < 0:
			record.game_report = {"note": note, "details": details}
		else:
			record.set_frame_report(int(index), details, note)


static func save_file(record, path: String) -> Error:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null: return FileAccess.get_open_error()
	file.store_string(to_json(record))
	return OK


static func load_file(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null: return {"record": null, "errors": ["Could not open %s." % path], "warnings": []}
	return from_json(file.get_as_text())


static func _dictionary_or_empty(value) -> Dictionary:
	return value.duplicate(true) if value is Dictionary else {}


static func _array_or_empty(value) -> Array:
	return value.duplicate(true) if value is Array else []


static func _migrate_legacy_allocator_states(record, raw_frames: Array) -> void:
	# Schema 4 positions did not retain the allocator high-water mark. For each
	# recorded transition, a newly appearing durable ID reveals the allocator
	# value that must have existed at the source frame. This preserves old replay
	# action IDs without pretending removed IDs were necessarily still reserved.
	for index in range(1, mini(record.frames.size(), raw_frames.size())):
		var raw_position = raw_frames[index - 1].get("position", {}) if raw_frames[index - 1] is Dictionary else {}
		if raw_position is Dictionary and int(raw_position.get("version", 0)) >= 5:
			continue
		var source: ChessPosition = record.frames[index - 1].position
		var target: ChessPosition = record.frames[index].position
		var source_ids := _position_state_ids(source)
		var first_new_suffix := -1
		for id in _position_state_ids(target):
			if id in source_ids:
				continue
			var suffix := id.get_slice("_", id.get_slice_count("_") - 1)
			if suffix.is_valid_int():
				var number := suffix.to_int()
				first_new_suffix = number if first_new_suffix < 0 else mini(first_new_suffix, number)
		if first_new_suffix >= 1:
			source.next_state_id = first_new_suffix


static func _position_state_ids(position: ChessPosition) -> Array[String]:
	var result: Array[String] = []
	for piece in position.pieces: result.append(piece.piece_id)
	for effect in position.tile_effects: result.append(effect.effect_id)
	for entity in position.autonomous_entities: result.append(entity.entity_id)
	return result


static func _json_safe(value):
	if value is Vector2i: return [value.x, value.y]
	if value is StringName: return String(value)
	if value is Dictionary:
		var result := {}
		for key in value: result[String(key)] = _json_safe(value[key])
		return result
	if value is Array:
		return value.map(func(item): return _json_safe(item))
	return value
