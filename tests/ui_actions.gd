extends SceneTree
# Exercise the real button and selector callbacks. Run in a fresh XDG_DATA_HOME.
var app
var checked := 0
var issues := 0

func _initialize():
	call_deferred("exercise")

func check(ok, description):
	checked += 1
	if not ok:
		issues += 1
		push_error("UI_ACTIONS " + description)
	return ok

func settle():
	for _frame in 4:
		await process_frame
	check(app.body.size.x > 0 and app.body.size.x <= app.size.x - 27, "body width " + app.page.id)

func button(caption, scope = null):
	if scope == null:
		scope = app
	for node in scope.find_children("*", "Button", true, false):
		if node.text == caption:
			return node
	return null

func tap(control, expected):
	if not check(control is Button and not control.disabled, "enabled button for " + expected):
		return false
	control.pressed.emit()
	await settle()
	return check(app.page.id == expected, "open %s, got %s" % [expected, app.page.id])

func select_filter(slot, index, key):
	# Changing a selector rebuilds this row. Always use the newly mounted controls.
	var picker = app.body.get_child(1).get_child(slot)
	picker.select(index)
	picker.item_selected.emit(index)
	await settle()
	var restored = app.body.get_child(1).get_child(slot)
	check(app.page.get(key, -1) == index and restored.selected == index, "filter %s = %d" % [key, index])
	check(restored.size.x > 0 and restored.position.x + restored.size.x <= app.body.size.x + 1, "filter width")

func type_text(value):
	app.search_field.text = value
	app.search_field.text_changed.emit(value)
	await settle()
	check(app.page.query == value and app.page.limit == 24, "reset paging after query")

func test_shelves():
	var tiles = app.body.find_children("*", "GridContainer", true, false)[0]
	check(tiles.columns == 4 and tiles.get_child_count() == 12, "home categories")
	for tile in tiles.get_children():
		check(tile.size.x > 0 and tile.position.x + tile.size.x <= tiles.size.x + 1, "category width")
	for sample in [[11, 56, "i/Amulet"], [0, 62, "i/Pickaxe"]]:
		var index = sample[0]
		if not await tap(app.body.find_children("*", "GridContainer", true, false)[0].get_child(index), "items"): return
		check(app.page.shelf == index + 1, "category callback %d" % index)
		var ids = app.find_results()
		check(ids.size() == sample[1] and ids[0] == sample[2], "category results %d" % index)
		if not await tap(button("‹ 返回"), "home"): return

func test_paging():
	if not await tap(button("物品"), "items"): return
	check(app.matches_box.get_child_count() == 26, "first 24 plus count and more")
	app.scroller.scroll_vertical = 160
	await settle()
	var scroll = app.scroller.scroll_vertical
	check(scroll > 0, "list scrollable")
	if not await tap(app.matches_box.get_child(-1), "items"): return
	check(app.page.limit == 48 and app.matches_box.get_child_count() == 50, "second 24")
	check(app.scroller.scroll_vertical == scroll, "pagination retains scroll")
	var target = app.find_results()[24]
	if not await tap(app.matches_box.get_child(25), target): return
	if not await tap(button("‹ 返回"), "items"): return
	check(app.page.limit == 48 and app.scroller.scroll_vertical == scroll, "return to expanded listing")
	await type_text("长剑")
	check(app.scroller.scroll_vertical == 0 and app.find_results()[0] == "i/Longsword", "search starts at top")
	await select_filter(0, 1, "shelf")
	await select_filter(1, 4, "tier")
	check(app.search_field.text == "长剑" and app.find_results()[0] == "i/Longsword", "query and T4 weapons")
	await select_filter(0, 3, "shelf")
	check(app.find_results().is_empty() and app.matches_box.get_child_count() == 2, "no T4 potion")
	await type_text("")
	await select_filter(0, 0, "shelf")
	check(app.find_results().size() == 11, "clear category, keep T4")
	await select_filter(1, 0, "tier")
	check(app.find_results().size() == 344 and app.matches_box.get_child_count() == 26, "clear all filters")

func test_recipes():
	if not await tap(button("首页"), "home"): return
	for route in [["装备对比", "compare"], ["护甲试算", "sim"], ["楼层轮换", "floors"]]:
		if not await tap(button(route[0]), route[1]): return
		if not await tap(button("‹ 返回"), "home"): return
	if not await tap(button("炼金配方"), "recipes"): return
	check(app.matches_box.get_child_count() == 26, "25 recipe cards")
	for index in [0, 24]:
		var card = app.matches_box.get_child(index + 1)
		var key = app.nums.recipes[index].key
		if not await tap(button("详情", card), "i/" + key): return
		if not await tap(button("‹ 返回"), "recipes"): return
	await type_text("邪能碎片")
	check(app.matches_box.get_child_count() == 4, "recipe material query")
	await type_text("")
	check(app.matches_box.get_child_count() == 26, "restore recipe cards")
	if not await tap(button("更多炼金规则与转化  ›"), "c/6"): return
	await tap(button("‹ 返回"), "recipes")

func test_regions():
	if not await tap(button("怪物"), "mobs"): return
	check(app.find_results().size() == 29, "24 monsters plus five bosses")
	for region in range(1, 6):
		await select_filter(0, region, "region")
		var ids = app.find_results()
		var boss = "t/topic13-%d" % region
		check(ids.size() == [7, 6, 6, 6, 4][region - 1] and ids[-1] == boss, "regional boss %d" % region)
		if not await tap(app.matches_box.get_child(-1), boss): return
		if not await tap(button("‹ 返回"), "mobs"): return
		check(app.page.region == region, "retain region after boss")
	if not await tap(button("按楼层查"), "floors"): return
	var levels = app.body.get_child(0)
	levels.select(19)
	levels.item_selected.emit(19)
	await settle()
	check(app.page.floor == 19 and app.body.get_child(0).selected == 19, "select last floor")
	if not await tap(button("‹ 返回"), "mobs"): return
	for route in [["机制", "guide"], ["收藏", "mine"], ["物品", "items"], ["首页", "home"]]:
		if not await tap(button(route[0]), route[1]): return

func exercise():
	var screen = Control.new()
	screen.size = Vector2(390, 844)
	root.add_child(screen)
	app = load("res://main.tscn").instantiate()
	screen.add_child(app)
	await settle()
	var old = app.record.duplicate(true)
	app.record = {"stars":[], "recent":[], "notes":{}}
	check(app.body.size.x == 354, "phone content width")
	await test_shelves()
	if issues == 0: await test_paging()
	if issues == 0: await test_recipes()
	if issues == 0: await test_regions()
	app.record = old
	app.save_data()
	if issues == 0: print("UI_ACTIONS ", checked, " OK")
	quit(0 if issues == 0 else 1)
