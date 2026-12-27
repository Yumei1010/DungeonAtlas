extends SceneTree

const FILE = "user://reader.json"
const STAGE = FILE + ".tmp"
const BACKUP = FILE + ".bak"
const MAGE = "badge/UNLOCK_MAGE"
const ROGUE = "badge/UNLOCK_ROGUE"
const GOO = "badge/BOSS_SLAIN_1_ALL_CLASSES"
const WIN = "badge/VICTORY_ALL_CLASSES"
const DM = "badge/BOSS_SLAIN_3_ALL_SUBCLASSES"
const HERO = "hero/MAGE"
const SUB = "sub/GLADIATOR"
const STEP = GOO + ":" + HERO
const LEGACY = {
	"stars": ["i/Longsword"],
	"recent": ["m/Skeleton"],
	"notes": {"i/Longsword": "长剑 +3\n下次试验 +4"},
}
var checks = 0
var issues = 0

func _initialize():
	call_deferred("exercise")

func check(condition, label):
	checks += 1
	if not condition:
		issues += 1
		push_error("BADGE_SAVE " + label)

func put(path, value):
	var file = FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(value))
	file.close()

func disk():
	return JSON.parse_string(FileAccess.get_file_as_string(FILE))

func exercise():
	var base = OS.get_environment("XDG_DATA_HOME").simplify_path()
	var target = ProjectSettings.globalize_path(FILE).simplify_path()
	if OS.get_name() != "Linux" or not base.ends_with("/ui-badge_save") or not target.begins_with(base + "/godot/app_userdata/"):
		push_error("Use an isolated Linux XDG_DATA_HOME ending in /ui-badge_save")
		quit(1)
		return
	for name in DirAccess.get_files_at("user://"):
		if name.begins_with("reader.json"):
			push_error("Use a fresh test directory for badge progress")
			quit(1)
			return

	var app = load("res://main.tscn").instantiate()
	root.add_child(app)
	await process_frame
	# An unsuccessful first write must not leave a recoverable copy of the mark.
	check(DirAccess.make_dir_absolute(STAGE) == OK, "block new shelf")
	check(not app.toggle_badge(MAGE) and not app.record.has("badges"), "new shelf rollback")
	check(DirAccess.remove_absolute(STAGE) == OK, "unblock new shelf")
	app.load_record()
	check(not app.is_earned(MAGE) and not FileAccess.file_exists(FILE) and not FileAccess.file_exists(BACKUP), "no phantom mark on reload")

	# Once the primary is durable, failure to create its first backup is a warning.
	check(DirAccess.make_dir_absolute(BACKUP + ".tmp") == OK, "block initial backup")
	check(app.toggle_badge(MAGE) and disk().badges == [MAGE], "primary committed before backup")
	app.refresh_reader_notice()
	check(app.reader_notice.visible and app.is_earned(MAGE), "initial backup warning keeps mark")
	check(DirAccess.remove_absolute(BACKUP + ".tmp") == OK, "unblock initial backup")
	app.load_record()
	check(app.is_earned(MAGE), "committed mark survives reload without backup")

	put(FILE, LEGACY)
	app.load_record()
	check(app.record == LEGACY and not app.is_earned(MAGE), "legacy file remains intact")
	check(not app.toggle_badge("i/Longsword") and not app.toggle_badge("badge/UNKNOWN"), "only known badges")
	check(app.record == LEGACY and disk() == LEGACY, "ignored requests do not write")

	check(DirAccess.make_dir_absolute(STAGE) == OK, "block first write")
	check(not app.toggle_badge(MAGE) and app.record == LEGACY and disk() == LEGACY, "rollback new field")
	check(DirAccess.remove_absolute(STAGE) == OK, "unblock first write")
	check(app.toggle_badge(MAGE) and app.is_earned(MAGE), "mark a badge")
	var expected = LEGACY.duplicate(true)
	expected.badges = [MAGE]
	check(disk() == expected, "progress immediately saved separately from legacy fields")
	check(app.toggle_badge(ROGUE) and app.toggle_badge(MAGE), "add another and remove the first")
	expected.badges = [ROGUE]
	app.load_record()
	check(not app.is_earned(MAGE) and app.is_earned(ROGUE) and app.record == expected, "reload independent marks")

	check(DirAccess.make_dir_absolute(STAGE) == OK, "block update")
	check(not app.toggle_badge(ROGUE) and app.is_earned(ROGUE) and disk() == expected, "rollback previous marks")
	check(DirAccess.remove_absolute(STAGE) == OK, "unblock update")
	check(app.toggle_badge(ROGUE) and disk().badges == [], "remove final mark")

	# Invalid progress should use the same recovery and read-only paths as invalid notes.
	var broken = LEGACY.duplicate(true)
	broken.badges = [MAGE, MAGE]
	put(FILE, broken)
	app.load_record()
	check(not app.reader_locked() and app.record == expected and disk() == broken, "duplicate IDs use backup")
	check(app.toggle_badge(MAGE) and disk().badges == [ROGUE, MAGE], "mark after recovery preserves restored progress")
	check(JSON.parse_string(FileAccess.get_file_as_string(BACKUP)) == expected, "good backup survives recovery")

	# Preserve marks from a different catalogue while only toggling known entries.
	expected.badges = ["badge/FUTURE", MAGE]
	put(FILE, expected)
	app.load_record()
	check(not app.reader_locked() and not app.is_earned("badge/FUTURE"), "unknown IDs stay out of progress")
	check(app.toggle_badge(MAGE) and disk().badges == ["badge/FUTURE"], "unknown IDs survive known mark edits")

	# A checklist belongs to its badge and remains independent of the overall mark.
	put(FILE, LEGACY)
	app.load_record()
	for pair in [[MAGE, HERO], [GOO, SUB], [DM, HERO], [GOO, "hero/UNKNOWN"], ["badge/FUTURE", HERO]]:
		check(not app.toggle_badge_step(pair[0], pair[1]) and not app.is_step_done(pair[0], pair[1]), "reject unrelated target " + str(pair))
	check(disk() == LEGACY and app.record == LEGACY, "rejected targets leave old shelf unchanged")
	check(DirAccess.make_dir_absolute(STAGE) == OK, "block first step")
	check(not app.toggle_badge_step(GOO, HERO) and app.record == LEGACY and disk() == LEGACY, "rollback new checklist")
	check(DirAccess.remove_absolute(STAGE) == OK, "unblock first step")
	check(app.toggle_badge_step(GOO, HERO) and app.is_step_done(GOO, HERO), "record hero")
	check(not app.is_step_done(WIN, HERO) and not app.record.has("badges"), "shared hero has separate progress")
	check(app.toggle_badge_step(DM, SUB) and app.toggle_badge(GOO), "record subclass and main badge")
	expected = LEGACY.duplicate(true)
	expected.badgeSteps = [STEP, DM + ":" + SUB]
	expected.badges = [GOO]
	app.load_record()
	check(app.record == expected and app.is_step_done(DM, SUB) and app.is_earned(GOO), "persist independent fields")
	check(DirAccess.make_dir_absolute(STAGE) == OK, "block step removal")
	check(not app.toggle_badge_step(GOO, HERO) and app.record == expected and disk() == expected, "rollback step removal")
	check(DirAccess.remove_absolute(STAGE) == OK, "unblock step removal")
	check(app.toggle_badge_step(GOO, HERO) and app.is_earned(GOO) and not app.is_step_done(GOO, HERO), "removing a step leaves the badge")
	check(app.toggle_badge(GOO) and app.is_step_done(DM, SUB), "removing a badge preserves checklists")

	put(BACKUP, broken)
	for invalid in [[42], ["i/Longsword"], ["badge/"], [STEP], "badges"]:
		broken.badges = invalid
		put(FILE, broken)
		app.load_record()
		check(app.reader_locked() and not app.toggle_badge(MAGE) and FileAccess.get_file_as_string(FILE) == JSON.stringify(broken), "damaged progress stays read-only")
	broken = LEGACY.duplicate(true)
	for invalid in [[42], [GOO], [STEP, STEP], [GOO + ":hero/"], [GOO + ":i/Longsword"], [STEP + ":" + SUB], "steps"]:
		broken.badgeSteps = invalid
		put(FILE, broken)
		app.load_record()
		check(app.reader_locked() and not app.toggle_badge_step(GOO, HERO) and FileAccess.get_file_as_string(FILE) == JSON.stringify(broken), "damaged checklist stays read-only")
	broken = LEGACY.duplicate(true)
	for invalid in [[42], ["i/"], ["x/one/two"], ["m/Rat", "m/Rat"], "items"]:
		broken.journalSeen = invalid
		put(FILE, broken)
		app.load_record()
		check(app.reader_locked() and FileAccess.get_file_as_string(FILE) == JSON.stringify(broken), "damaged discovery list stays read-only")
	if issues == 0:
		print("BADGE_SAVE ", checks, " OK")
	quit(1 if issues else 0)
