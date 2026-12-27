extends SceneTree
# Exercise actual TextEdit signals without manually emitting text_changed.
const FILE = "user://reader.json"
var failed = 0
var total = 0

func _initialize():
	call_deferred("exercise")

func expect(ok, message):
	total += 1
	if not ok:
		push_error("Lifecycle regression " + message)
		failed += 1

func note(key):
	return JSON.parse_string(FileAccess.get_file_as_string(FILE)).notes.get(key,"")

func exercise():
	var base = OS.get_environment("XDG_DATA_HOME").simplify_path()
	if OS.get_name()!="Linux" or not base.ends_with("/ui-lifecycle") or not ProjectSettings.globalize_path(FILE).simplify_path().begins_with(base+"/godot/app_userdata/") or FileAccess.file_exists(FILE):
		push_error("Use a fresh Linux test directory ending in /ui-lifecycle")
		quit(1)
		return
	var app = load("res://main.tscn").instantiate()
	root.add_child(app)
	await process_frame
	app.go("i/Longsword")
	for i in 4: await process_frame
	var first = app.note_editor
	first.insert_text_at_caret("长剑\n最后一字")
	app.go("m/Skeleton")
	expect(note("i/Longsword")=="长剑\n最后一字", "same-frame navigation")
	expect(note("m/Skeleton")=="", "notes stay with original entry")
	first.text_changed.emit()
	app.note_editor.insert_text_at_caret("骷髅笔记")
	app.notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	expect(note("m/Skeleton")=="骷髅笔记", "same-frame pause")
	expect(note("i/Longsword")=="长剑\n最后一字", "stale text callback")
	app.back()
	for i in 4: await process_frame
	expect(app.note_editor.text=="长剑\n最后一字", "back after pause")
	app.note_editor.select_all()
	app.note_editor.insert_text_at_caret("新内容")
	app.switch_tab("items")
	expect(note("i/Longsword")=="新内容", "tab switch during editing")
	var old_search = app.search_field
	app.go("search")
	old_search.text_changed.emit("上一个列表")
	expect(app.page.get("query","")=="", "stale search callback")
	app.switch_tab("mine")
	for i in 6: await process_frame
	expect(app.page.id=="mine" and app.search_field==null, "stale focus restoration")
	expect(not app.get_viewport().gui_get_focus_owner(), "dismiss focus")
	if not failed: print("UI_LIFECYCLE ",total," OK")
	quit(1 if failed else 0)
