extends "res://tests/field_driver.gd"
# Use viewport taps, including taps on the actual artwork and progress bar.
const COUNTS := {"青铜":24, "白银":26, "黄金":24, "铂金":16, "钻石":8}
const MAGE := "badge/UNLOCK_MAGE"
const TITLE := "解锁法师！"
const NOTE := "拿到升级卷轴\n使用一次"

func progress(done, total):
	var bars = app.body.find_children("*", "ProgressBar", true, false)
	check(bars.size() == 1 and bars[0].value == done and bars[0].max_value == total
			and label(app.body, "%d / %d" % [done, total]) != null, "progress on " + app.page.id)

func grid():
	progress(0, 98)
	await tap("徽章图鉴", "index", app.body)
	var ids = app.find_results()
	var tiles = app.matches_box.find_children("*", "Button", true, false)
	if not check(app.page.kind == "badge" and ids.size() == 98 and tiles.size() == 98, "full badge grid"): return
	var previous = -1
	for i in ids.size():
		var row = app.extras[ids[i]]
		var icon = int(row.icon)
		var images = tiles[i].find_children("*", "TextureRect", true, false)
		check(icon > previous and label(tiles[i], row.name) != null, "badge order " + ids[i])
		check(images.size() == 1 and images[0].texture is AtlasTexture
				and images[0].texture.atlas.resource_path == "res://images/world/badges.png"
				and images[0].texture.region == Rect2(icon % 8 * 16, floori(icon / 8.0) * 16, 16, 16),
				"badge image " + ids[i])
		previous = icon
	await tap("黄金斗士", "badge/CHAMPION_3", app.matches_box)
	await tap("‹ 返回", "index")
	check(app.scroller.scroll_vertical > 0, "grid scroll restored")
	for group in COUNTS:
		await tap(group, "index", app.body)
		var expected = ids.filter(func(id): return app.extras[id].group == group)
		check(expected.size() == COUNTS[group] and app.find_results() == expected, "tier " + group)
		progress(0, COUNTS[group])
	await tap("全部", "index", app.body)
	await tap("看列表", "index", app.body)
	check(app.matches_box.get_child_count() == 26, "24 cards plus count and more")
	await tap("继续显示  ·  还有 74 项", "index", app.matches_box)
	check(app.matches_box.get_child_count() == 50, "second page")
	await tap("看图标", "index", app.body)
	await tap("已获得", "index", app.body)
	check(app.find_results().is_empty() and label(app.matches_box,
			"当前分类还没有记录。打开徽章详情，点「标记为已获得」。") != null, "empty progress hint")

func mark():
	await tap("未获得", "index", app.body)
	await tap("青铜", "index", app.body)
	await query("仅拾取卷轴")
	check(app.find_results() == [MAGE], "search unlock rule")
	await tap(TITLE, MAGE, app.matches_box)
	await tap("法师", "hero/MAGE", app.body)
	await tap(TITLE, MAGE, app.body)
	check(app.note_editor != null, "hero backlink")
	await tap("‹ 返回", "hero/MAGE")
	await tap("‹ 返回", MAGE)
	app.note_editor.insert_text_at_caret(NOTE)
	await tap("标记为已获得", MAGE, app.body)
	check(app.record.badges == [MAGE] and app.record.stars.is_empty(), "mark without starring")
	check(app.note_editor.text == NOTE and app.record.notes.get(MAGE) == NOTE, "note survives mark")
	await tap("☆ 收藏", MAGE)
	await tap("‹ 返回", "index")
	check(app.page.filter == "青铜" and app.page.earned == 1 and app.search_field.text == "仅拾取卷轴"
			and app.find_results().is_empty(), "mark hides entry in restored unearned search")
	progress(1, 24)
	await query("")
	check(app.find_results().size() == 23, "remaining bronze")
	await tap("已获得", "index", app.body)
	check(app.find_results() == [MAGE] and label(app.matches_box, "✓") != null, "earned grid")
	await tap("白银", "index", app.body)
	check(app.find_results().is_empty(), "earned filter intersects tier")
	progress(0, 26)
	await tap("全部", "index", app.body)
	await tap("看列表", "index", app.body)
	check(label(app.matches_box, "已获得 · " + app.entries[MAGE].sub) != null, "earned list label")
	progress(1, 98)

func reopen():
	app.queue_free()
	await settle()
	await launch()
	progress(1, 98)
	await tap("机制", "guide")
	progress(1, 98)
	await tap("徽章图鉴", "index", app.body)
	await tap("搜索", "search")
	await query("Unlock-Mage")
	check(app.find_results()[0] == MAGE, "normalized global ID search")
	await tap(TITLE, MAGE, app.matches_box)
	check(app.note_editor.text == NOTE and button(app, "★ 已藏") != null, "restored badge note and star")
	await tap("已获得 · 撤销", MAGE, app.body)
	check(app.record.badges.is_empty() and app.record.stars == [MAGE] and app.note_editor.text == NOTE,
			"undo preserves note and star")
	await tap("全部徽章", "index", app.body)
	progress(0, 98)
	await tap("未获得", "index", app.body)
	check(app.find_results().size() == 98 and label(app.matches_box, "✓") == null, "all badges available")

func stale_controls():
	# Queued-for-deletion controls remain callable until the current frame ends.
	# Use two different badges that share a hero so the stale step is valid on both.
	var first = "badge/BOSS_SLAIN_1_ALL_CLASSES"
	var next = "badge/VICTORY_ALL_CLASSES"
	app.go(first)
	await settle()
	var old_mark = button(app.body, "标记为已获得")
	var old_step = button(app.body, "法师")
	if not check(old_mark != null and old_step != null and old_step.text == "法师", "old controls found"): return
	app.go(next)
	old_mark.pressed.emit()
	old_step.pressed.emit()
	await settle()
	check(app.page.id == next and not app.is_earned(first) and not app.is_earned(next), "stale award ignored")
	check(not app.is_step_done(first, "hero/MAGE") and not app.is_step_done(next, "hero/MAGE"), "stale step ignored")

func exercise():
	if not isolated(["ui-badge_actions"]): return
	await launch()
	await grid()
	if not failed: await mark()
	if not failed: await reopen()
	if not failed: await stale_controls()
	if not failed: await close_app()
	if not failed: print("BADGE_ACTIONS ", checks, " OK")
	quit(1 if failed else 0)
