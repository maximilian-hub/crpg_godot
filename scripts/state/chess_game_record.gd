extends RefCounted
class_name ChessGameRecord

const CURRENT_SCHEMA_VERSION := 2

var record_id := ""
var created_utc := ""
var build_id := "dev"
var engine_version := ""
var platform := ""
var frames: Array[Dictionary] = []
## Entries use zero-based timeline indices, independent of the current cursor.
var frame_reports: Dictionary = {}
var game_report := {"note": "", "details": {}}
var provenance: Dictionary = {}

# Single-report clients see the first marked frame. Some old records have
# free text with no frame, which must not be assigned to an arbitrary move.
var flagged_frame: int:
	get: return -1 if frame_reports.is_empty() else int(frame_reports.keys().min())
	set(value):
		if value < 0: clear_issue_report()
		elif not frame_reports.has(value): set_frame_report(value)

var issue_note: String:
	get: return _first_report().note
	set(value): _first_report().note = value

var issue_report: Dictionary:
	get: return _first_report().details
	set(value): _first_report().details = value


func has_game_report() -> bool:
	return not game_report.note.is_empty() or not game_report.details.is_empty()


func _first_report() -> Dictionary:
	return frame_reports.get(flagged_frame, game_report)


func set_frame_report(index: int, details := {}, note := "") -> void:
	frame_reports[index] = {"note": note, "details": details.duplicate(true)}


func flagged_frames() -> Array:
	var indices := frame_reports.keys()
	indices.sort()
	return indices


func discard_reports_after(index: int) -> void:
	for frame in frame_reports.keys():
		if frame > index: frame_reports.erase(frame)


func needs_diagnostics(index: int) -> bool:
	return frame_reports.has(index) or frame_reports.has(index - 1) or frame_reports.has(index + 1)


func _init() -> void:
	if record_id.is_empty():
		record_id = "%s-%s" % [Time.get_unix_time_from_system(), randi()]
	created_utc = Time.get_datetime_string_from_system(true)
	engine_version = Engine.get_version_info().get("string", "unknown")
	platform = OS.get_name()
	build_id = String(ProjectSettings.get_setting("application/config/version", "dev"))


func copy():
	var result = get_script().new()
	result.record_id = record_id
	result.created_utc = created_utc
	result.build_id = build_id
	result.engine_version = engine_version
	result.platform = platform
	result.frames = frames.duplicate(true)
	result.frame_reports = frame_reports.duplicate(true)
	result.game_report = game_report.duplicate(true)
	result.provenance = provenance.duplicate(true)
	return result


func clear_issue_report() -> void:
	frame_reports.clear()
	game_report = {"note": "", "details": {}}
