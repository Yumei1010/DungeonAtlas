extends "res://tests/field_driver.gd"

func jump(where, args = {}):
	app.go(where, args)
	await settle()

func topics():
	# The logical caption can still be found by tap() when its last glyph is clipped.
	var shortcut = button(app.body, "日志查漏")
	if not check(shortcut != null, "journal shortcut"): return
	var caption_width = shortcut.get_theme_font("font").get_string_size(
		shortcut.text, HORIZONTAL_ALIGNMENT_LEFT, -1, shortcut.get_theme_font_size("font_size")).x
	var chrome = shortcut.get_theme_stylebox("normal").get_minimum_size().x
	var art = shortcut.get_theme_constant("icon_max_width") + shortcut.get_theme_constant("h_separation")
	check(shortcut.size.x >= caption_width + chrome + art, "journal shortcut caption fits")
	await tap("植物图鉴", "index")
	check(app.page.kind == "plant" and app.find_results().size() == 20, "plant catalog")
	await tap("守望者速查", "index")
	await query("Sungrass")
	check(app.page.warden and app.find_results().has("plant/Sungrass"), "warden search")
	await tap("详情", "plant/Sungrass", app.matches_box)
	await tap(app.entries["i/Sungrass.Seed"].name, "i/Sungrass.Seed", app.body)
	await tap("‹ 返回", "plant/Sungrass")
	await tap("‹ 返回", "index")
	check(app.page.warden and app.search_field.text == "Sungrass", "warden mode retained")
	await tap("‹ 返回", "home")
	await tap("任务攻略", "index")
	check(app.page.kind == "quest" and app.find_results().size() == 24, "quest catalog")
	await query("Reforge")
	await tap(app.entries["quest/Reforge"].name, "quest/Reforge", app.matches_box)
	await tap("‹ 返回", "index")
	await tap("任务计分", "index")
	check(app.page.kind == "score" and app.find_results().size() == 4, "quest score breakdown")
	await tap("‹ 返回", "index")
	check(app.search_field.text == "Reforge", "quest search restored")
	await tap("机制", "guide")
	await tap("环境效果", "index")
	check(app.page.kind == "hazard" and app.find_results().size() == 23, "environment catalog")
	await query("ToxicGas")
	await tap(app.entries["hazard/ToxicGas"].name, "hazard/ToxicGas", app.matches_box)
	await tap("‹ 返回", "index")
	await tap("‹ 返回", "guide")
	await tap("状态机制", "index")
	check(app.page.kind == "effect" and app.find_results().size() == 20, "effect rules")
	await tap("精英强敌", "challenge/CHAMPION_ENEMIES", app.body)
	await tap("查看六种精英词缀", "index")
	check(app.find_results().size() == 6 and app.find_results().has("effect/Growing"), "champions")
	await tap("机制", "guide")
	await tap("计分规则", "index")
	check(app.page.kind == "score" and app.find_results().size() == 18, "scoring catalog")
	await tap("得分试算", "planner")
	await tap("首页", "home")

func option(index, item):
	var pick = app.body.find_children("*", "OptionButton", true, false)[index]
	pick.select(item)
	pick.item_selected.emit(item)

func number_fields():
	# Each OptionButton also owns a hidden LineEdit in its popup.
	return app.body.find_children("*", "LineEdit", true, false).filter(func(node): return node.is_visible_in_tree())

func fill(index, value):
	var input = number_fields()[index]
	input.text = str(value)
	input.text_changed.emit(input.text)

func has_text(text):
	return label(app.body, text) != null

func digits(value):
	var result = str(value)
	for i in range(result.length()-3, 0, -3):
		result = result.insert(i, ",")
	return result

func planner():
	await tap("得分试算", "planner")
	await tap("六挑战示例", "planner")
	check(has_text("997,500") and has_text("距「宗师角逐者」还差 2,500 分"), "preset")
	check(number_fields().size() == 5, "five score subtotals")
	fill(0, "50,000")
	fill(4, "8263")
	# Verify int truncation after two single-precision multiplies for all outcomes.
	var expected = [
		[105263,131578,163157,205262,257894,321052,399999,499999,626314,784209],
		[210526,263157,326315,410525,515788,642104,799998,999998,1252629,1568418],
		[263157,328946,407894,513157,644735,802630,999998,1249998,1565787,1960523]]
	for outcome in 3:
		option(1, outcome)
		for n in 10:
			option(2, n)
			check(has_text(digits(expected[outcome][n])), "score %d/%d, state %s" % [outcome, n, app.page])
	option(2, 6)
	check(has_text("999,998") and has_text("保持当前基础分和结局，至少需要 7 项挑战。"), "threshold below")
	fill(4, 8264)
	check(has_text("1,000,008") and has_text("保持当前基础分和结局，至少需要 6 项挑战。"), "threshold above")
	await tap("看徽章", "badge/HIGH_SCORE_5")
	check(not app.is_earned("badge/HIGH_SCORE_5"), "planner independent of journal")
	await tap("‹ 返回", "planner")
	check(has_text("1,000,008"), "score retained")
	for bad in ["-2", "0.3", "1e4", "10001", "9999999999999999999999"]:
		fill(4, bad)
		check(has_text("待核对"), "invalid subtotal " + bad)
	await tap("清空分项", "planner")
	check(has_text("0"), "clear")
	await tap("明细估算", "planner")
	check(number_fields().size() == 17, "seventeen score details")
	var last = number_fields()[-1]
	last.grab_focus()
	await settle()
	app.simulate_keyboard(340)
	await settle()
	check(app.scroller.get_global_rect().encloses(last.get_global_rect()), "numeric keyboard avoids last input")
	last.release_focus()
	app.simulate_keyboard(0)
	await settle()
	var values = [30,26,99999,300,16,2,1,1,1000,2000,3000,4000,10000,1000,2000,3000,4000]
	for i in values.size():
		fill(i, values[i])
	check(has_text("1,113,400"), "progress and gold caps, 17,200 exploration, 20,000 boss points")
	fill(1, 10)
	check(has_text("普通层合计超过 8 层"), "depth bound")
	fill(1, 26)
	fill(7, 2)
	check(has_text("普通层合计超过 20 层") and button(app.body, "将明细填入小计").disabled, "inconsistent exploration")
	for i in range(4,8): fill(i, 20 if i == 4 else 0)
	option(2, 9)
	check(has_text("2,235,000"), "nine challenges maximum")
	await tap("将明细填入小计", "planner")
	check(has_text("2,235,000") and app.page.explore == "20000", "apply detail")
	var old = number_fields()[0]
	old.grab_focus()
	old.text = "12345"
	app.go("badge/HIGH_SCORE_1")
	old.text_changed.emit("123")
	await settle()
	check(not app.page.has("progress"), "stale edit ignored")
	await tap("‹ 返回", "planner")
	check(app.page.progress == "12345", "same-frame edit is kept on blur")
	await jump("badge/HIGH_SCORE_1")
	await tap("试算这枚徽章", "planner")
	check(app.page.target == 0 and has_text("距「新晋角逐者」还差 5,000 分"), "badge to planner")

func journal():
	await tap("首页", "home")
	await tap("日志查漏", "journal")
	check(has_text("调查员  ·  0 / 508"), "fresh checklist")
	await tap("故事页收集  ›", "index")
	check(has_text("0 / 36"), "story total")
	await tap(app.entries["lore/HALLS_KING"].name, "lore/HALLS_KING", app.matches_box)
	var title = app.extras["lore/HALLS_KING"].pages[5][1]
	check("lore/HALLS_KING" in app.atlas_bridge.FindSection("lore", title, "", 0), "story title search")
	app.note_editor.insert_text_at_caret("最后一页")
	await tap("6  ·  " + title, "lore/HALLS_KING")
	check(has_text("1 / 6") and app.note_editor.text == "最后一页", "final page and note")
	await tap("‹ 返回", "index")
	check(has_text("1 / 36"), "story marked")
	await tap("‹ 返回", "journal")
	check(has_text("调查员  ·  0 / 508"), "lore excluded")
	await tap("故事页收集  ›", "index")
	await tap(app.entries["lore/HALLS_KING"].name, "lore/HALLS_KING", app.matches_box)
	await tap("✓ 6  ·  " + title, "lore/HALLS_KING")
	await tap("‹ 返回", "index")
	await tap("‹ 返回", "journal")
	await query("Sungrass.Seed")
	check(has_text("符合条件 1 项"), "seed key")
	await tap("标记", "journal", app.matches_box)
	check(app.record.journalSeen == ["i/Sungrass.Seed"] and has_text("调查员  ·  1 / 508"), "check")
	await tap("未发现", "journal")
	check(has_text("符合条件 0 项"), "hide known")
	await tap("已发现", "journal")
	await tap(app.entries["i/Sungrass.Seed"].name, "i/Sungrass.Seed", app.matches_box)
	await tap("‹ 返回", "journal")
	check(app.page.view == 2 and app.search_field.text == "Sungrass.Seed", "journal back")
	check(DirAccess.make_dir_absolute(SAVE + ".tmp") == OK, "block update")
	await tap("✓ 已见", "journal", app.matches_box)
	check(app.record.journalSeen == ["i/Sungrass.Seed"], "failed uncheck rolls back")
	check(DirAccess.remove_absolute(SAVE + ".tmp") == OK, "unblock update")
	app.load_record()
	check(app.record.journalSeen == ["i/Sungrass.Seed"], "durable mark")
	await tap("✓ 已见", "journal", app.matches_box)
	check(app.record.journalSeen.is_empty() and has_text("符合条件 0 项"), "uncheck")
	await tap("王牌猎人 0/10", "badge/ALL_RARE_ENEMIES")
	await tap("查看稀有生物清单", "journal")
	check(app.page.section == "RARE" and has_text("符合条件 15 项"), "rare badge")
	await tap("未发现", "journal")
	for i in 10: await tap("标记", "journal", app.matches_box)
	check(has_text("符合条件 5 项") and button(app.body, "王牌猎人 10/10") != null, "ten distinct rare enemies")
	check(not app.is_earned("badge/ALL_RARE_ENEMIES"), "rare discovery and badge independent")
	await tap("百武精通 0/8", "badge/CATALOG_ONE_EQUIPMENT")
	await tap("查看装备清单", "journal")
	check(app.page.scope == "装备" and has_text("符合条件 171 项"), "equipment scope")
	await tap("标记", "journal", app.matches_box)
	check(button(app.body, "百武精通 1/8") != null, "one gear type")
	await jump("journal", {"scope":"指南"})
	await query("基础介绍")
	await tap("基础介绍", "i/Guidebook", app.matches_box)
	await tap("‹ 返回", "journal")
	var old = button(app.matches_box, "标记")
	app.go("guide")
	old.pressed.emit()
	await settle()
	check(app.record.journalSeen.size() == 11, "stale discovery ignored")
	var source = JSON.parse_string(FileAccess.get_file_as_string("res://data/journal.json"))
	var every = []
	for section in source:
		for pair in section.rows: every.append(pair[0])
	app.record.journalSeen = every
	check(app.save_data(), "full shelf with dotted and hyphenated ids")
	app.load_record()
	await jump("journal", {"view":1})
	check(has_text("日志已集齐") and has_text("符合条件 0 项"), "complete after reload")
	check(button(app.body, "百武精通 8/8") != null, "equipment badge")

func exercise():
	if not isolated(["ui-guide_actions"]): return
	await launch()
	await topics()
	if not failed: await planner()
	if not failed: await journal()
	if not failed: await close_app()
	if not failed: print("GUIDE_ACTIONS ", checks, " OK")
	quit(1 if failed else 0)
