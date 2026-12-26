extends SceneTree
# 在同名应用副本中分三次启动。Linux 的 XDG_DATA_HOME 指向新建的 reader-compat 目录。
# godot --headless --fixed-fps 60 --script res://tests/reader_compat.gd -- seed
# 在待测版本依次以 upgrade、verify 重复上面的命令，沿用相同 XDG_DATA_HOME。
const FILE := "user://reader.json"
const ITEM := "i/Longsword"
const MOB := "m/Skeleton"
const TOPIC := "t/topic13-1"
const OLD_NOTE := "长剑 +3\n伤害 7～40，保留「换行」。"
const KEEP_NOTE := "首领攻略\n第二阶段"
const NEW_NOTE := OLD_NOTE + "\n再核对力量需求。"
const EXTRA_NOTE := "骷髅\n注意死亡爆炸。"
const BEFORE := {
	"stars": [TOPIC, ITEM],
	"recent": [TOPIC, MOB, ITEM],
	"notes": {ITEM: OLD_NOTE, TOPIC: KEEP_NOTE},
}
const AFTER := {
	"stars": [MOB, TOPIC, ITEM],
	"recent": [MOB, ITEM, TOPIC],
	"notes": {ITEM: NEW_NOTE, TOPIC: KEEP_NOTE, MOB: EXTRA_NOTE},
}
var app

func _initialize():
	call_deferred("exercise")

func fail(reason: String):
	push_error("READER_COMPAT " + reason)
	quit(1)

func disk_matches(expected: Dictionary) -> bool:
	return FileAccess.file_exists(FILE) and JSON.parse_string(FileAccess.get_file_as_string(FILE)) == expected

func open_entry(id: String):
	app.go(id)
	for i in 4:
		await process_frame

func edit_note(value: String):
	app.note_editor.text = value
	app.note_editor.text_changed.emit()

func exercise():
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or args[0] not in ["seed", "upgrade", "verify"]:
		return fail("expected one of seed, upgrade, verify")
	var phase := args[0]
	var base := OS.get_environment("XDG_DATA_HOME").simplify_path()
	var expected_path := base.path_join("godot/app_userdata/地牢图鉴/reader.json")
	if OS.get_name() != "Linux" or not base.ends_with("/reader-compat") or ProjectSettings.globalize_path(FILE).simplify_path() != expected_path:
		return fail("use an isolated Linux XDG_DATA_HOME ending in /reader-compat")
	if phase == "seed" and FileAccess.file_exists(FILE):
		return fail("seed requires an empty test directory")
	var expected := AFTER if phase == "verify" else BEFORE
	if phase != "seed" and not disk_matches(expected):
		return fail("unexpected data on disk before " + phase)
	var screen := Control.new()
	screen.size = Vector2(390, 844)
	root.add_child(screen)
	app = load("res://main.tscn").instantiate()
	screen.add_child(app)
	for i in 4:
		await process_frame
	if phase != "seed" and app.record != expected:
		return fail("cold start did not restore all three fields")
	match phase:
		"seed":
			await open_entry(ITEM)
			app.toggle_star()
			edit_note(OLD_NOTE)
			await open_entry(MOB)
			await open_entry(TOPIC)
			app.toggle_star()
			edit_note(KEEP_NOTE)
			app.switch_tab("mine")
		"upgrade":
			await open_entry(ITEM)
			if app.note_editor.text != OLD_NOTE:
				return fail("multiline note missing from editor")
			edit_note(NEW_NOTE)
			await create_timer(0.65).timeout
			var intermediate := BEFORE.duplicate(true)
			intermediate.recent = [ITEM, TOPIC, MOB]
			intermediate.notes[ITEM] = NEW_NOTE
			if not disk_matches(intermediate):
				return fail("autosave did not persist the edited note")
			await open_entry(MOB)
			app.toggle_star()
			edit_note(EXTRA_NOTE)
			app.notification(Node.NOTIFICATION_APPLICATION_PAUSED)
			expected = AFTER
		"verify":
			await open_entry(MOB)
			if app.note_editor.text != EXTRA_NOTE:
				return fail("new note missing after restart")
	if app.record != expected or not disk_matches(expected):
		return fail("record or file mismatch after " + phase)
	print("READER_COMPAT ", phase, " OK · ", expected.stars.size(), " stars · ", expected.recent.size(), " recent · ", expected.notes.size(), " notes")
	quit(0)
