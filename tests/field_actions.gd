extends SceneTree
# UI checks only. Run in an empty, disposable Linux XDG_DATA_HOME via tools/check.sh.
const CROSS_LINKS := {
	"challenge":["挑战与资源分配  ›", "t/topic10-4"],
	"trap":["查看地形", "index", "terrain"],
	"terrain":["查看陷阱", "index", "trap"],
	"encounter":["常规怪物", "mobs"],
	"formula":["固定配方", "recipes"]
}
const SAVE := "user://reader.json"
const WARRIOR := "hero/WARRIOR"
const MEAL := "talent/HEARTY_MEAL"
const NOTE := "丰盛一餐\n两级分别恢复 4 点和 6 点"
const ROSTER := {"战士":"WARRIOR", "法师":"MAGE", "盗贼":"ROGUE", "女猎手":"HUNTRESS", "决斗家":"DUELIST", "牧师":"CLERIC"}
const DIRECTORIES := {"九项挑战":"challenge", "陷阱图鉴":"trap", "地形图鉴":"terrain", "特殊生物":"encounter", "动态炼金":"formula"}
var app
var checks := 0
var failed := false

func _initialize():
	call_deferred("exercise")

func check(ok, message):
	checks += 1
	if not ok and not failed:
		failed = true
		push_error("FIELD_ACTIONS " + message)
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

func pick(caption):
	for option in app.body.find_children("*", "OptionButton", true, false):
		for i in option.item_count:
			if option.get_item_text(i) == caption:
				option.select(i)
				option.item_selected.emit(i)
				await settle()
				check(button(app.body, caption) != null, "filter restoration " + caption)
				return
	check(false, "no filter " + caption)

func query(value):
	app.search_field.text = value
	app.search_field.text_changed.emit(value)
	await settle()
	check(app.page.query == value and app.page.limit == 24, "search state " + value)

func roster():
	for title in ROSTER:
		var icon = button(app.body, title)
		if not check(icon and icon.icon is AtlasTexture, "avatar " + title): return
		await tap(title, "hero/" + ROSTER[title])
		check(label(app.body, "开局装备") != null, "starting kit " + title)
		await tap("‹ 返回", "home")
	await tap("英雄职业  ›", "heroes")
	for title in ROSTER:
		var portrait = button(app.body, title)
		if not check(portrait != null, "portrait " + title): return
		var images = portrait.find_children("*", "TextureRect", true, false)
		check(images.size() == 1 and images[0].texture.resource_path.ends_with("/" + ROSTER[title].to_lower() + ".jpg"), "splash " + title)
	await tap("战士", WARRIOR)
	for item in ["i/WornShortsword", "i/ScrollOfIdentify"]:
		await tap(app.entries[item].name, item, app.body)
		await tap("‹ 返回", WARRIOR)
		check(label(app.body, "开局装备") != null, "return to initial kit " + item)
	await tap("天赋", WARRIOR)
	check(app.page.get("part") == 2 and button(app.body, "上限 +2") != null, "talent tab")
	await tap("丰盛一餐", MEAL)
	for rank in ["+1", "+2"]:
		var heading = label(app.body, rank)
		if not check(heading != null, "missing rank " + rank): return
		var detail = heading.get_parent().get_child(1)
		check(detail.text.contains("恢复4点生命" if rank == "+1" else "恢复6点生命"), "paired value " + rank)
	check(label(app.body, "+3") == null, "two-rank talent")
	await tap("☆ 收藏", MEAL)
	app.note_editor.insert_text_at_caret(NOTE)
	await tap("‹ 返回", WARRIOR)
	check(app.page.get("part") == 2 and app.record.notes.get(MEAL) == NOTE, "note on navigation")
	await tap("英勇之跃  ›", "ability/HEROIC_LEAP")
	await tap("‹ 返回", WARRIOR)
	check(app.page.get("part") == 2 and app.scroller.scroll_vertical > 0, "talent branch scroll restored")
	await tap("专精", WARRIOR)
	await tap("狂战士", "sub/BERSERKER")
	await tap("洪荒之怒", "talent/ENDLESS_RAGE")
	check(label(app.body, "+3") != null, "subclass ranks")
	await tap("‹ 返回", "sub/BERSERKER")
	await tap("‹ 返回", WARRIOR)
	check(app.page.get("part") == 1, "subclass tab restored")
	await tap("护甲技", WARRIOR)
	await tap("英勇之跃", "ability/HEROIC_LEAP")
	await tap("二段跳跃", "talent/DOUBLE_JUMP")
	check(label(app.body, "+4") != null, "ability ranks")
	await tap("‹ 返回", "ability/HEROIC_LEAP")
	await tap("‹ 返回", WARRIOR)
	check(app.page.get("part") == 3, "armor tab restored")
	await tap("鼠化术", "ability/RATMOGRIFY")
	check(button(app.body, "阴勇能量") != null and button(app.body, "外交鼠段") != null, "rat branch")
	await tap("阴勇能量", "talent/HEROIC_ENERGY")
	check(label(app.body, "阴勇能量") != null, "shared talent keeps rat title")
	await tap("首页", "home")

func filters():
	await tap("天赋", "index")
	check(app.page.kind == "talent" and app.find_results().size() == 160, "talent total")
	await pick("战士")
	check(app.find_results().size() == 30, "warrior and universal talents")
	await pick("四阶")
	check(app.find_results().size() == 13 and app.find_results().has("talent/HEROIC_ENERGY"), "universal tier four")
	await pick("一阶")
	check(app.find_results().size() == 4 and app.find_results().has(MEAL), "warrior tier one")
	await query("丰盛一餐")
	check(app.find_results() == [MEAL], "title search")
	await tap("丰盛一餐", MEAL)
	await tap("‹ 返回", "index")
	check(app.search_field.text == "丰盛一餐" and app.page.filter == "战士" and app.page.tier == 1, "restored filters and query")
	await pick("二阶")
	check(app.find_results().is_empty(), "tier excludes prior hit")
	await query("IRON_STOMACH")
	check(app.find_results() == ["talent/IRON_STOMACH"], "enum name search")
	await tap("搜索", "search")
	await query("阳炎射线")
	var hits = app.find_results()
	if not check(not hits.is_empty() and hits[0] == "talent/SUNRAY", "talent beats body matches"): return
	await tap("阳炎射线", "talent/SUNRAY", app.matches_box)
	check(label(app.body, "蜕变效果") != null, "metamorphosis")

func directories():
	await tap("机制", "guide")
	for caption in DIRECTORIES:
		var kind = DIRECTORIES[caption]
		await tap(caption, "index", app.body)
		if not check(app.page.kind == kind, "directory " + kind): return
		var ids = app.find_results()
		if not check(not ids.is_empty() and ids.all(func(id): return id.begins_with(kind + "/")), "results " + kind): return
		if kind == "challenge": check(ids.size() == 9, "all challenges")
		if kind == "formula":
			await tap("合成规则", "index", app.body)
			var rules = app.find_results()
			check(rules.size() == 14 and rules == ids.slice(0, 14), "recipe families first")
			await tap("逐项转化", "index", app.body)
			var variants = app.find_results()
			check(variants.size() == 70 and variants == ids.slice(14), "conversions")
			await tap("全部", "index", app.body)
			check(app.find_results() == ids, "combined recipe list")
		await tap(app.entries[ids[0]].name, ids[0], app.matches_box)
		check(app.note_editor != null, "annotatable " + kind)
		await tap("‹ 返回", "index")
		check(app.page.kind == kind, "restored directory " + kind)
		var cross = CROSS_LINKS[kind]
		await tap(cross[0], cross[1], app.body)
		if cross.size() > 2: check(app.page.kind == cross[2], "paired directory " + kind)
		await tap("‹ 返回", "index")
		check(app.page.kind == kind, "back from cross-link " + kind)
		await tap("‹ 返回", "guide")

func exploration():
	await tap("首页", "home")
	await tap("状态效果", "index", app.body)
	var ids = app.find_results()
	check(app.page.kind == "buff" and ids.has("buff/Burning"), "buff index")
	await tap("按图标找", "index", app.body)
	check(app.matches_box.find_children("*", "TextureRect", true, false).size() == ids.size(), "all icons displayed")
	await tap(app.entries["buff/Poison"].name, "buff/Poison", app.matches_box)
	await tap("‹ 返回", "index")
	check(app.page.compact, "preserve icon layout")
	await tap("状态列表", "index", app.body)
	var all_groups = 0
	for group in ["增益", "中性", "减益"]:
		await tap(group, "index", app.body)
		var effects = app.find_results()
		check(not effects.is_empty() and effects.all(func(k): return app.extras[k].group == group), "group " + group)
		all_groups += effects.size()
	check(all_groups == ids.size(), "partition of buffs")
	await query("Burning")
	var burning = "buff/Burning"
	check(app.find_results()[0] == burning, "exact English key")
	await tap(app.entries[burning].name, burning, app.matches_box)
	check(app.note_editor != null and app.extras[burning].art == "Buff_2", "burning icon and notes")
	await tap("‹ 返回", "index")
	check(app.page.filter == "减益" and app.page.query == "Burning", "buff navigation")
	await tap("首页", "home")
	await tap("房间图鉴", "index", app.body)
	check(app.page.kind == "room", "room index")
	for area in [["下水道", "Sewers"], ["监狱", "Prison"], ["矿洞", "Caves"], ["矮人城", "City"], ["恶魔大厅", "Halls"]]:
		await tap(area[0], "room/Guide" + area[1], app.body)
		var image = app.body.get_child(0)
		check(image is TextureRect and image.texture.resource_path.ends_with("/" + area[1].to_lower() + ".jpg"), "area art " + area[1])
		await tap("‹ 返回", "index")
	await tap("区域与事件", "index", app.body)
	check(app.find_results().all(func(k): return app.extras[k].group == "区域与事件"), "regional guide filter")
	await tap("查看全部房间", "index", app.body)
	await query("CrystalChoiceRoom")
	var crystal = "room/CrystalChoiceRoom"
	check(app.find_results()[0] == crystal, "room by Java class name")
	await tap(app.entries[crystal].name, crystal, app.matches_box)
	check(app.note_editor != null, "room detail")
	await tap("‹ 返回", "index")
	check(app.page.query == "CrystalChoiceRoom", "room navigation")
	await tap("首页", "home")
	await tap("区域事件", "index", app.body)
	check(app.page.kind == "room" and app.page.filter == "区域与事件", "home events shortcut")
	await tap("首页", "home")
	await tap("楼层轮换", "floors", app.body)
	await tap(app.entries["room/GuideSewers"].name, "room/GuideSewers", app.body)
	await tap("‹ 返回", "floors")

func reload_reader():
	check(FileAccess.file_exists(SAVE), "reader file created")
	app.queue_free()
	await settle()
	await launch()
	check(app.record.stars == [MEAL] and app.record.notes.get(MEAL) == NOTE, "disk restore")
	await tap("收藏", "mine")
	await tap("丰盛一餐", MEAL)
	check(app.note_editor.text == NOTE and button(app, "★ 已藏") != null, "saved entry")
	await tap("‹ 返回", "mine")
	await tap("笔记", "mine", app.body)
	await tap("丰盛一餐", MEAL)
	check(app.note_editor.text == NOTE, "note list")

func exercise():
	var base = OS.get_environment("XDG_DATA_HOME").simplify_path()
	var path = ProjectSettings.globalize_path(SAVE).simplify_path()
	if OS.get_name() != "Linux" or not base.get_file() in ["ui-field_actions", "ui-field"] \
			or not path.begins_with(base + "/godot/app_userdata/") \
			or Array(DirAccess.get_files_at(path.get_base_dir())).any(func(name): return name.begins_with("reader")):
		push_error("Run field_actions only with a fresh, isolated XDG_DATA_HOME ending in /ui-field_actions")
		quit(1)
		return
	await launch()
	await roster()
	await filters()
	await reload_reader()
	await directories()
	await exploration()
	if not failed: print("FIELD_ACTIONS ", checks, " OK")
	quit(1 if failed else 0)
