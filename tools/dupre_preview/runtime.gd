extends RefCounted
## The optional library is outside the resource scan. Load it only for this
## scene, only after checking its inputs against the local verified build.
const CACHE := "res://.cache/dupre_preview/"
const PROBE := &"DupreWorkerProbe"


static func load_local() -> Dictionary:
	if not OS.has_feature("editor") or OS.get_name()!="macOS" or Engine.get_architecture_name()!="x86_64":
		return {"error":"Requires the Intel Mac Godot editor build."}
	var path := ProjectSettings.globalize_path(CACHE)
	var config := path+"worker.gdextension"
	var library := path+"libdupre_worker.dylib"
	for file in [config,library,path+"build.json"]:
		if not FileAccess.file_exists(file): return {"error":"Preview library missing."}
	var build = JSON.parse_string(FileAccess.get_file_as_string(path+"build.json"))
	if not build is Dictionary or not build.get("inputs") is Dictionary or build.inputs.is_empty() or \
			build.get("build")!=FileAccess.get_sha256(library) or build.get("config")!=FileAccess.get_sha256(config) or \
			not build.has("rules") or not build.get("godot","").ends_with(Engine.get_version_info().hash.left(9)):
		return {"error":"Preview build mismatch."}
	for source in build.inputs:
		if not FileAccess.file_exists("res://"+source) or FileAccess.get_sha256("res://"+source)!=build.inputs[source]:
			return {"error":"Preview rules changed."}
	if not GDExtensionManager.is_extension_loaded(config):
		if GDExtensionManager.load_extension(config)!=GDExtensionManager.LOAD_STATUS_OK:
			return {"error":"Could not load preview."}
	if not ClassDB.class_exists(PROBE): return {"error":"Worker unavailable."}
	return {"study":"development","build":build.build,"rules":build.rules}
