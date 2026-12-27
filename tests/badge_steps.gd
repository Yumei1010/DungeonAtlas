extends "res://tests/field_driver.gd"

const FIRST := "badge/BOSS_SLAIN_1_ALL_CLASSES"
const THIRD := "badge/BOSS_SLAIN_3_ALL_SUBCLASSES"
const WIN := "badge/VICTORY_ALL_CLASSES"
const CAUSES := "badge/DEATH_FROM_ALL"
const FIRE := "badge/DEATH_FROM_FIRE"
const MAGE := "hero/MAGE"

func progress(done, total):
	var bars = app.body.find_children("*", "ProgressBar", true, false)
	check(bars.size() == 1 and bars[0].value == done and bars[0].max_value == total
			and label(app.body, "%d / %d" % [done, total]) != null, "checklist count " + app.page.id)

func open_detail(id):
	app.go(id)
	await settle()
	check(app.page.id == id and app.note_editor != null, "detail " + id)

func class_goals():
	await open_detail(FIRST)
	progress(0, 6)
	app.note_editor.insert_text_at_caret("战士先通关，法师已过粘咕")
	await tap("法师", FIRST, app.body)
	progress(1, 6)
	check(app.is_step_done(FIRST, MAGE) and not app.is_earned(FIRST), "manual milestones")
	check(app.note_editor.text == "战士先通关，法师已过粘咕", "preserve draft on tick")
	await open_detail(WIN)
	progress(0, 6)
	await tap("法师", WIN, app.body)
	await tap("✓ 法师", WIN, app.body)
	progress(0, 6)
	check(not app.is_step_done(WIN, MAGE) and app.is_step_done(FIRST, MAGE), "same class, independent goals")
	await open_detail(THIRD)
	progress(0, 12)
	for target in app.extras[THIRD].steps:
		await tap(app.entries[target].name, THIRD, app.body)
		if failed: return
		check(app.is_step_done(THIRD, target), "record " + target)
	progress(12, 12)
	check(not app.is_earned(THIRD), "checklist leaves award manual")
	await tap("标记为已获得", THIRD, app.body)
	progress(12, 12)
	app.queue_free()
	await settle()
	await launch()
	await open_detail(THIRD)
	progress(12, 12)
	check(app.is_earned(THIRD) and app.is_step_done(FIRST, MAGE), "both goals survive restart")
	await tap("已获得 · 撤销", THIRD, app.body)
	await tap("✓ 角斗士", THIRD, app.body)
	progress(11, 12)
	check(not app.is_earned(THIRD) and not app.is_step_done(THIRD, "sub/GLADIATOR"), "individual undo")

func death_summary():
	await open_detail(CAUSES)
	progress(0, 9)
	await tap(app.entries[FIRE].name, FIRE, app.body)
	await tap("标记为已获得", FIRE, app.body)
	await tap("‹ 返回", CAUSES)
	progress(1, 9)
	check(not app.is_earned(CAUSES), "partial summary stays pending")

func exercise():
	if not isolated(["ui-badge_steps"]): return
	await launch()
	await class_goals()
	if not failed: await death_summary()
	if not failed: await close_app()
	if not failed: print("BADGE_STEPS ", checks, " OK")
	quit(1 if failed else 0)
