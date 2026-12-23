extends RefCounted
## Only the opt-in Slime scene reads this versioned development cache.
const CACHE := "res://.cache/dupre_slime/"
const MISSING := {"error":"Preview library missing."}
const MISMATCH := {"error":"Preview build mismatch."}


static func load_local() -> Dictionary:
	if not OS.has_feature("editor") or OS.get_name()!="macOS" or Engine.get_architecture_name()!="x86_64":
		return {"error":"Requires the Intel Mac Godot editor build."}
	var active := CACHE+"active"
	if not FileAccess.file_exists(active): return MISSING
	var release := FileAccess.get_file_as_string(active).strip_edges()
	if release.is_empty(): return MISSING
	if release.length()!=64 or not release.is_valid_hex_number(): return MISMATCH
	var path := ProjectSettings.globalize_path(CACHE+release+"/")
	var config := path+"worker.gdextension"
	var library := path+"libdupre_worker.dylib"
	var manifest := path+"build.json"
	for file in [manifest,config,library]:
		if not FileAccess.file_exists(file): return MISSING
	if FileAccess.get_sha256(manifest)!=release: return MISMATCH
	var build = JSON.parse_string(FileAccess.get_file_as_string(manifest))
	if not build is Dictionary or build.get("version")!="slime-1" or not build.get("inputs") is Dictionary or \
			not build.inputs.has("tools/dupre_preview/slime/preview.gd") or \
			not build.inputs.has("tools/dupre_native/handoff/cpu.gd") or \
			build.get("build")!=FileAccess.get_sha256(library) or build.get("config")!=FileAccess.get_sha256(config) or \
			not build.has("rules") or not build.get("godot","").ends_with(Engine.get_version_info().hash.left(9)):
		return MISMATCH
	for source in build.inputs:
		if not FileAccess.file_exists("res://"+source) or FileAccess.get_sha256("res://"+source)!=build.inputs[source]:
			return {"error":"Preview rules changed."}
	if not GDExtensionManager.is_extension_loaded(config):
		if ClassDB.class_exists(&"DupreWorkerProbe"): return {"error":"Restart preview to update."}
		if GDExtensionManager.load_extension(config)!=GDExtensionManager.LOAD_STATUS_OK:
			return {"error":"Could not load preview."}
	if not ClassDB.class_exists(&"DupreWorkerProbe"): return {"error":"Worker unavailable."}
	return {"study":"development","build":build.build,"rules":build.rules,"release":release}
