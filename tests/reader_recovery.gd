extends SceneTree

# Only run in a fresh, isolated XDG_DATA_HOME ending in /reader-recovery.
const FILE = "user://reader.json"
const BACKUP = FILE + ".bak"
const STAGE = FILE + ".tmp"
const FIRST = {
	"stars":["t/topic13-1","i/Longsword"],
	"recent":["m/Skeleton","i/Longsword"],
	"notes":{"t/topic13-1":"首领\n两阶段","i/Longsword":"长剑＋3"},
}
const BROKEN = '{"stars":["i/Longsword"],"recent":'
var app
var checks = 0
var issues = 0

func _initialize():
	call_deferred("exercise")

func check(condition, label):
	checks += 1
	if not condition:
		issues += 1
		push_error("READER_RECOVERY " + label)

func put(path, value):
	var file = FileAccess.open(path, FileAccess.WRITE)
	file.store_string(value)
	file.close()

func get_text(path):
	return FileAccess.get_file_as_string(path)

func reload_reader():
	app.load_record()
	app.refresh_reader_notice()

func exercise():
	var base = OS.get_environment("XDG_DATA_HOME").simplify_path()
	var target = ProjectSettings.globalize_path(FILE).simplify_path()
	if OS.get_name() != "Linux" or not base.ends_with("/reader-recovery") or not target.begins_with(base + "/godot/app_userdata/"):
		push_error("Use a dedicated Linux XDG_DATA_HOME ending in /reader-recovery")
		quit(1)
		return
	for name in DirAccess.get_files_at("user://"):
		if name.begins_with("reader.json"):
			push_error("Existing reader data found. Use a fresh test directory.")
			quit(1)
			return

	app = load("res://main.tscn").instantiate()
	root.add_child(app)
	await process_frame
	check(not app.reader_locked(), "empty storage is writable")
	app.record = FIRST.duplicate(true)
	check(app.save_data(), "first save")
	var initial = get_text(FILE)
	check(get_text(BACKUP) == initial and JSON.parse_string(initial) == FIRST, "initial backup")
	app.record.notes["m/Skeleton"] = "骨片伤害"
	check(app.save_data() and app.save_data(), "save and duplicate flush")
	check(get_text(BACKUP) == initial, "duplicate flush preserves rollback")
	reload_reader()
	check(app.record.notes.keys() == ["t/topic13-1","i/Longsword","m/Skeleton"], "note order")

	# A failed atomic commit leaves the current record readable and allows a retry.
	var before = get_text(FILE)
	check(DirAccess.make_dir_absolute(STAGE) == OK, "create staging obstruction")
	app.record.notes["m/Skeleton"] = "更新"
	check(not app.save_data() and app.reader_notice.visible, "disk error surfaced")
	check(get_text(FILE) == before, "disk error preserved primary")
	check(DirAccess.remove_absolute(STAGE) == OK, "remove staging obstruction")
	check(app.save_data() and not app.reader_notice.visible, "successful retry")
	check(not FileAccess.file_exists(STAGE), "staging cleaned up")

	put(FILE, BROKEN)
	reload_reader()
	check(app.record == JSON.parse_string(before) and app.reader_notice.visible, "recover from backup")
	check(get_text(FILE) == BROKEN and not app.reader_locked(), "read leaves corrupt file in place")
	check(app.save_data() and get_text(FILE) == before, "restore on save")
	check(get_text(BACKUP) == before, "backup survives restore")
	var archived = false
	for name in DirAccess.get_files_at("user://"):
		if name.begins_with("reader.json.corrupt-") and get_text("user://" + name) == BROKEN:
			archived = true
	check(archived, "corrupt primary retained")

	put(FILE, initial)
	app.record.notes["m/Skeleton"] = "跨进程修改"
	check(not app.save_data() and app.reader_locked(), "reject external change")
	check(get_text(FILE) == initial, "external change preserved")

	var malformed = '{"stars":[],"recent":[],"notes":{"i/Longsword":42}}'
	put(FILE, malformed)
	put(BACKUP, BROKEN)
	reload_reader()
	check(app.reader_locked() and app.reader_notice.visible, "invalid fields trigger read-only")
	app.go("i/Longsword")
	await process_frame
	check(not app.note_editor.editable, "read-only notes")
	app.toggle_star()
	check(app.record.stars.is_empty(), "read-only favorites")
	app.notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	check(get_text(FILE) == malformed and get_text(BACKUP) == BROKEN, "pause preserves both files")
	if issues == 0:
		print("READER_RECOVERY ", checks, " OK")
	quit(1 if issues else 0)
