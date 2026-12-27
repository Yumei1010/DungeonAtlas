extends "res://tests/field_driver.gd"

func has(text):
	return label(app.body, text) != null

func picks():
	return app.body.find_children("*", "OptionButton", true, false).filter(func(b): return b.is_visible_in_tree())

func sliders():
	return app.body.find_children("*", "HSlider", true, false).filter(func(b): return b.is_visible_in_tree())

func select_item(index, item):
	var controls = picks()
	if not check(controls.size() > index and controls[index].item_count > item, "selector %d item %d" % [index, item]): return
	var target = controls[index]
	target.select(item)
	target.item_selected.emit(item)
	await settle()

func go_to(boss, phase, hard = false, attack = 0):
	app.page = {"id":"bosses", "boss":boss, "phase":phase, "hard":hard, "move":attack}
	app.repaint()
	await settle()

func inspect_tables():
	var rows = app.read_json("bosses").bosses
	var health = [[100,120], [200,250], [300,400], [300,450], [1000,1000]]
	var counts = [[2,2], [2,2], [5,7], [3,3], [7,7]]
	if not check(rows.size() == 5, "all five fights"): return
	for i in rows.size():
		var b = rows[i]
		check(app.art.has(b.id), "portrait " + b.id)
		for link in b.links: check(app.entries.has(link), "link " + link)
		for hard in 2:
			var mode = b.modes[hard]
			check(mode.hp == health[i][hard] and mode.stages.size() == counts[i][hard], "phase count " + b.id)
			var expected = mode.hp
			for phase in mode.stages.size():
				var stage = mode.stages[phase]
				check(stage.high == expected and stage.low <= stage.high, "health gate " + stage.name)
				if stage.rule != "guard": expected = stage.low - 1
				await go_to(i, phase, hard == 1)
				var controls = picks()
				if not check(controls.size() >= 3, "missing controls " + b.id): return
				check(controls[0].selected == i and controls[1].selected == phase, "selectors " + stage.name)
				check(controls[2].item_count == stage.moves.size(), "attacks " + stage.name)
				check(has(stage.note), "phase note " + stage.name)
				check(has("本体免伤  ·  直接扣血 0 点") == (stage.rule == "guard"), "damage immunity " + stage.name)
			check(expected == 0, "full health coverage " + b.id)

func controls_and_history():
	await go_to(0, 0)
	check(has("平均扣血 0.095 点") and has("94.3417%"), "normal Goo vs mail +3")
	var old = picks()[0]
	button(app.body, "绝命头目").pressed.emit()
	old.item_selected.emit(3)
	await settle()
	check(app.page.boss == 0 and app.page.hard, "challenge")
	await select_item(1, 1)
	await select_item(2, 1)
	check(has("平均扣血 10.7376 点") and has("55.1115%"), "charged hit vs mail +3")
	check(has("命中 30  ·  减伤 3～15  ·  力量需求 12"), "enraged stats")
	await select_item(3, 4)
	await select_item(4, 20)
	check(has("平均扣血 0.0198 点"), "charged hit vs plate +20")
	check(app.page.armor == "PlateArmor" and app.page.level == 20, "armor choices")
	await tap("粘咕的蓄力扣分", "score/Goo", app.body)
	await tap("‹ 返回", "bosses")
	check(app.page.phase == 1 and app.page.move == 1 and picks()[4].selected == 20, "return to choices")
	await select_item(0, 1)
	check(app.page.boss == 1 and app.page.phase == 0 and not app.page.has("move"), "reset when boss changes")

func combat():
	await go_to(1, 0)
	sliders()[1].value = 120
	check(has("命中后剩余生命 176 点"), "Tengu cannot skip a bracket")
	sliders()[0].value = 110
	check(has("命中后剩余生命 100 点"), "Tengu arena floor")
	await go_to(1, 1, true, 2)
	check(has("平均扣血 13.5 点"), "bomb checks armor")
	await select_item(2, 3)
	check(picks().size() == 3 and has("平均扣血 12 点"), "electricity bypasses armor")

	await go_to(2, 0)
	sliders()[1].value = 120
	check(has("命中后剩余生命 200 点"), "first pylon")
	await select_item(1, 1)
	check(has("能量塔压缩后承伤 20 点"), "tower damage curve")
	sliders()[0].value = 15
	check(has("能量塔压缩后承伤 15 点"), "tower breakpoint")
	await select_item(1, 4)
	await tap("绝命头目", "bosses")
	check(app.page.phase == 6 and picks()[1].item_count == 7, "DM final stage retained")
	await go_to(3, 1, true)
	sliders()[0].value = 11
	check(has("剩余护盾 175 点  ·  还需 7 个标记"), "king shield reduction")
	await select_item(1, 2)
	check(has("本次即时扣血 0 点。延迟池原本为空时，首跳 2～3 点。"), "king deferred damage")
	await go_to(4, 0, true)
	check(has("平均扣血 40 点") and picks().size() == 3, "challenge beam")
	sliders()[0].value = 710
	check(has("命中后剩余生命 700 点"), "fist threshold")
	await select_item(1, 1)
	check(has("本体免伤  ·  直接扣血 0 点") and sliders().is_empty(), "fist immunity")
	await select_item(1, 6)
	sliders()[1].value = 120
	check(has("命中后剩余生命 0 点"), "last 100")

func exercise():
	if not isolated(["ui-boss_actions"]): return
	await launch()
	await inspect_tables()
	if not failed: await controls_and_history()
	if not failed: await combat()
	if not failed: await close_app()
	if not failed: print("BOSS_ACTIONS ", checks, " OK")
	quit(1 if failed else 0)
