extends RefCounted
## Development preview only. Resolve the immutable release containing this
## scene, including when starting it directly in a fresh Godot process.
const MISSING := {"error":"Preview library missing."}
const MISMATCH := {"error":"Preview build mismatch."}
const CHANGED := {"error":"Preview rules changed."}
const FILES := ["preview.tscn","preview.gd","host.gd","runtime.gd","ordered/base.gd",
	"ordered/guard.gd","ordered/slime.gd","ordered/ticket.gd","worker.gdextension",
	"libdupre_worker.dylib","cJSON-LICENSE.txt"]


func load_local() -> Dictionary:
	if not OS.has_feature("editor") or OS.get_name()!="macOS" or Engine.get_architecture_name()!="x86_64":
		return {"error":"Requires the Intel Mac Godot editor build."}
	var folder: String = get_script().resource_path.get_base_dir()
	var release := folder.get_file()
	var path := ProjectSettings.globalize_path(folder+"/")
	var manifest := path+"build.json"
	if not FileAccess.file_exists(manifest): return MISSING
	if FileAccess.get_sha256(manifest)!=release: return MISMATCH
	var data = JSON.parse_string(FileAccess.get_file_as_string(manifest))
	if not data is Dictionary or data.get("version")!="dupre-lab-1" or not data.get("inputs") is Dictionary or \
			not data.get("files") is Dictionary or not data.has("rules"): return MISMATCH
	var v := Engine.get_version_info()
	var engine := "%d.%d.%d.%s.%s.%s" % [v.major,v.minor,v.patch,v.status,v.build,v.hash.left(9)]
	if data.get("godot")!=engine or data.files.size()!=FILES.size(): return MISMATCH
	for name in FILES:
		if not FileAccess.file_exists(path+name): return MISSING
		if FileAccess.get_sha256(path+name)!=data.files.get(name): return MISMATCH
	if not data.inputs.has("scripts/core/pure/classic_chess_core.gd") or \
			not data.inputs.has("scripts/sandbox/board_sandbox.gd"): return MISMATCH
	for name in data.inputs:
		var source: String = "res://"+name
		if not FileAccess.file_exists(source) or FileAccess.get_sha256(source)!=data.inputs[name]:
			return CHANGED
	var config := path+"worker.gdextension"
	if not GDExtensionManager.is_extension_loaded(config):
		if ClassDB.class_exists(&"DupreWorkerProbe"): return {"error":"Restart preview to update."}
		if GDExtensionManager.load_extension(config)!=GDExtensionManager.LOAD_STATUS_OK:
			return {"error":"Could not load preview."}
	if not ClassDB.class_exists(&"DupreWorkerProbe"): return {"error":"Worker unavailable."}
	return {"study":"development","build":data.files["libdupre_worker.dylib"],"rules":data.rules,"release":release}
