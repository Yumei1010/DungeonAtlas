extends SceneTree
# Shared viewport input for the guide and progress suites. The scripts write
# reader.json, so verify a fresh, isolated Linux test directory before startup.
const SAVE := "user://reader.json"
var app
var checks := 0
var failed := false

func _initialize():
	call_deferred("exercise")

func check(ok, message):
	checks += 1
	if not ok and not failed:
		failed = true
		push_error(get_script().resource_path.get_file() + " " + message)
		quit(1)
	return ok

func settle():
	for i in 4: await process_frame
	if is_instance_valid(app):
		check(app.body.size.x > 0 and app.body.size.x <= app.size.x - 27, "body width " + app.page.id)

func launch():
	app = load("res://main.tscn").instantiate()
	root.add_child(app)
	await settle()
	check(app.page.id == "home" and not app.reader_locked(), "startup and reader")

func close_app():
	# Exercise normal tree exit and drain deferred frees before engine teardown.
	if is_instance_valid(app):
		app.queue_free()
		await settle()
		check(not is_instance_valid(app), "scene detached")
		# Never enter the tree, so the adapter creates no scene resources.
		var probe = load("res://main.tscn").instantiate()
		probe.drain_managed()
		probe.free()
		await settle()

func label(scope, caption):
	for child in scope.find_children("*", "Label", true, false):
		if child.is_visible_in_tree() and child.text == caption:
			return child
	return null

# Entry cards and hero portraits use a transparent button over a labelled layout.
func button(scope, caption):
	for child in scope.find_children("*", "Button", true, false):
		if child.is_visible_in_tree() and (child.text == caption or (child.text == "" and label(child, caption))):
			return child
	return null

func tap(caption, expected, scope = null):
	var target = button(app if scope == null else scope, caption)
	if not check(target != null and not target.disabled, "missing " + caption + " on " + app.page.id): return
	if app.body.is_ancestor_of(target):
		app.scroller.ensure_control_visible(target)
		await process_frame
	var point = target.get_global_rect().get_center()
	# Send both edges through the viewport so nested art must pass input to its button.
	for down in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = point
		event.global_position = point
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = down
		event.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
		root.push_input(event, true)
	await settle()
	check(app.page.id == expected, "%s -> %s, got %s" % [caption, expected, app.page.id])

func query(value):
	app.search_field.text = value
	app.search_field.text_changed.emit(value)
	await settle()
	check(app.page.query == value and app.page.limit == 24, "search state " + value)

func isolated(names):
	var base = OS.get_environment("XDG_DATA_HOME").simplify_path()
	var path = ProjectSettings.globalize_path(SAVE).simplify_path()
	if OS.get_name() != "Linux" or not base.get_file() in names \
			or not path.begins_with(base + "/godot/app_userdata/") \
			or Array(DirAccess.get_files_at(path.get_base_dir())).any(func(name): return name.begins_with("reader")):
		push_error("Use a fresh, isolated Linux XDG_DATA_HOME ending in /" + names[0])
		quit(1)
		return false
	return true
