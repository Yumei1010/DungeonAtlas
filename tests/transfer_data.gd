extends "res://tests/field_driver.gd"

const EMPTY = {"stars": [], "recent": [], "notes": {}}
const HERE = {
	"stars": ["i/Longsword", "m/Skeleton"],
	"recent": ["m/Skeleton", "i/Longsword"],
	"notes": {"i/Longsword": "铁匠，锁门", "m/Skeleton": "保留\n原文"},
	"badges": ["badge/UNLOCK_MAGE"],
	"badgeSteps": ["badge/BOSS_SLAIN_1_ALL_CLASSES:hero/MAGE"],
	"journalSeen": ["i/Longsword", "lore/INTROS.Sewers"]
}
const THERE = {
	"stars": ["m/Skeleton", "plant/Sungrass"],
	"recent": ["i/Longsword", "lore/INTROS"],
	"notes": {"i/Longsword": "门", "m/Skeleton": "保留\n原文", "lore/INTROS": "读到「地牢」\n⚔️🌿\t\"完成\""},
	"badges": ["badge/UNLOCK_MAGE", "badge/UNLOCK_ROGUE"],
	"badgeSteps": ["badge/VICTORY_ALL_CLASSES:hero/MAGE", "badge/BOSS_SLAIN_3_ALL_SUBCLASSES:sub/GLADIATOR"],
	"journalSeen": ["i/Longsword", "lore/INTROS.Dungeon", "i/Sungrass.Seed", "journal/ADVENTURERS_GUIDE_Intro"]
}

func preview(here, text):
	return app.atlas_bridge.PreviewReader(here, text)

func encode(shelf):
	var result = app.atlas_bridge.ExportReader(shelf)
	check(result.error.is_empty(), "export " + result.error)
	return result.content

func reject(text, reason):
	var result = preview(HERE, text)
	check(result.error != "" and not result.changed and not result.has("merged"), "reject " + reason)

func invalid():
	for malformed in ["", "{", "null", "[]", "{}", '{"stars":[],"notes":{}}',
			'{"stars":[],"stars":[],"recent":[],"notes":{}}',
			'{"stars":[],"recent":[],"notes":{"m/Rat":"A","m/Rat":"B"}}',
			'{"stars":[],"recent":[],"notes":{"m/Rat":"\\u0000"}}',
			'{"stars":[],"recent":[],"notes":{"m/Rat":"\\uD800"}}']:
		reject(malformed, "malformed input")
	for field in ["stars", "notes", "recent", "journalSeen", "badges", "badgeSteps"]:
		var wrong = HERE.duplicate(true)
		wrong[field] = 1
		reject(JSON.stringify(wrong), "invalid " + field)
	for patch in [
			{"stars":["m/Rat", "m/Rat"]}, {"stars":["i/Unknown"]}, {"recent":[1]},
			{"recent":["../reader.json"]}, {"notes":{"m/Rat":42}}, {"notes":{"i/Missing":"X"}},
			{"badges":["i/Longsword"]}, {"badges":["badge/UNKNOWN"]},
			{"badgeSteps":["badge/UNLOCK_MAGE:hero/MAGE"]},
			{"badgeSteps":["badge/VICTORY_ALL_CLASSES:sub/GLADIATOR"]},
			{"journalSeen":["lore/INTROS"]}, {"journalSeen":["lore/INTROS.Unknown"]},
			{"journalSeen":["m/Rat","m/Rat"]}, {"stars":["i/Longsword", 3]}, {"unexpected":true}]:
		var wrong = EMPTY.duplicate(true)
		wrong.merge(patch, true)
		reject(JSON.stringify(wrong), str(patch.keys()))
		check(not app.atlas_bridge.ExportReader(wrong).error.is_empty(), "decline malformed export")
	var wrapper = {"format":"DungeonAtlas/reader", "version":1, "reader":THERE}
	for patch in [{"format":"other"}, {"version":0}, {"version":2}, {"version":"1"},
			{"reader":[]}, {"reader":wrapper}, {"extra":"field"}]:
		var wrong = wrapper.duplicate(true)
		wrong.merge(patch, true)
		reject(JSON.stringify(wrong), "wrong envelope")
	reject("界".repeat(1398102), "UTF-8 byte limit")
	var near = EMPTY.duplicate(true)
	near.notes = {"i/Longsword":"书".repeat(710000)}
	var other = EMPTY.duplicate(true)
	other.notes = {"m/Skeleton":"架".repeat(710000)}
	var too_large = preview(near, encode(other))
	check(too_large.error.contains("4 MiB") and not too_large.has("merged"), "merged backup size")

func full_shelf():
	var full = EMPTY.duplicate(true)
	full.stars = app.entries.keys()
	full.recent = full.stars.slice(0, 40)
	full.badges = []
	full.badgeSteps = []
	full.journalSeen = []
	for section in JSON.parse_string(FileAccess.get_file_as_string("res://data/journal.json")):
		for pair in section.rows: full.journalSeen.append(pair[0])
	for id in app.extras:
		if id.begins_with("badge/"):
			full.badges.append(id)
			for target in app.extras[id].get("steps", []): full.badgeSteps.append(id + ":" + target)
		if id.begins_with("lore/"):
			for page in app.extras[id].pages: full.journalSeen.append(id + "." + page[0])
	check(full.journalSeen.size() == 544 and full.badgeSteps.size() == 24, "full progress fixture")
	var result = preview(EMPTY, encode(full))
	if not check(result.error == "" and result.changed, "full preview"): return
	check(result.merged == full, "all current ids accepted")
	check(result.summary.contains("日志 508") and result.summary.contains("故事页 36"), "separate progress")
	var more = EMPTY.duplicate(true)
	more.recent = full.stars.slice(39, 44)
	var capped = preview(full, encode(more))
	check(not capped.changed and capped.merged == full and capped.summary.contains("4 项"), "recent cap")
	more.recent = full.stars.slice(0, 41)
	reject(JSON.stringify(more), "oversized source history")

func exercise():
	if not isolated(["ui-transfer_data"]): return
	await launch()
	var legacy = {"stars":["m/Skeleton"], "recent":["t/topic13-1"], "notes":{"m/Skeleton":"换行\n第二行"}}
	var migrated = preview(EMPTY, "\uFEFF" + JSON.stringify(legacy))
	if not check(migrated.error.is_empty() and migrated.merged == legacy, "legacy and BOM"): return
	var backup = encode(THERE)
	var envelope = JSON.parse_string(backup)
	check(envelope.format == "DungeonAtlas/reader" and envelope.version == 1 and envelope.reader == THERE, "wire format")
	var result = preview(HERE, backup)
	if not check(result.error == "" and result.changed and result.conflicts == 1, "conflict preview"): return
	var combined = result.merged
	check(combined.stars == ["i/Longsword","m/Skeleton","plant/Sungrass"], "favorite order")
	check(combined.recent == ["m/Skeleton","i/Longsword","lore/INTROS"], "local recents first")
	check(combined.notes["i/Longsword"] == "铁匠，锁门\n\n—— 导入笔记 ——\n门", "preserve both notes")
	check(combined.notes["m/Skeleton"] == HERE.notes["m/Skeleton"], "same note once")
	check(combined.notes["lore/INTROS"] == THERE.notes["lore/INTROS"], "unicode note")
	check(combined.badges == THERE.badges and combined.badgeSteps == HERE.badgeSteps + THERE.badgeSteps, "badge union")
	check(combined.journalSeen == HERE.journalSeen + THERE.journalSeen.slice(1), "journal and pages")
	var exchanged = preview(THERE, encode(combined))
	check(exchanged.merged.notes["i/Longsword"] == "门\n\n—— 导入笔记 ——\n铁匠，锁门", "avoid echoing the local note")
	check(not preview(combined, encode(exchanged.merged)).changed, "exchanged notes are order independent")
	for source in [backup, encode(HERE), encode(combined)]:
		var repeat_import = preview(combined, source)
		check(repeat_import.merged == combined and not repeat_import.changed and repeat_import.conflicts == 0, "idempotent")
	var after_third = preview(combined, JSON.stringify({"stars":[],"recent":[],"notes":{"i/Longsword":"第三条"}}))
	check(not preview(after_third.merged, backup).changed, "same note in middle")
	invalid()
	full_shelf()
	check(app.record == EMPTY and not FileAccess.file_exists(SAVE), "all previews are read-only")
	app.record = combined
	check(app.save_data(), "save merged via normal writer")
	await close_app()
	await launch()
	check(app.record == combined, "relaunch keeps imported content")
	check(app.is_earned("badge/UNLOCK_ROGUE") and app.is_step_done("badge/VICTORY_ALL_CLASSES", "hero/MAGE"), "badge usability")
	check(not preview(app.record, backup).changed, "repeat after relaunch")
	await close_app()
	if not failed: print("TRANSFER_DATA ", checks, " OK")
	quit(1 if failed else 0)
