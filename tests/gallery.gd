extends SceneTree
# Exercise the same Debug adapter as the UI tests. The fixtures stay in the
# isolated test process and never enter the Android build or a real bookshelf.
const PAGES := [
	["01-home", {"id": "home"}],
	["02-items", {"id": "items"}],
	["03-longsword", {"id": "i/Longsword", "level": 3}],
	["04-skeleton", {"id": "m/Skeleton"}],
	["05-chapter", {"id": "c/6"}],
	["06-compare", {"id": "compare"}],
	["07-armor", {"id": "sim"}],
	["08-search", {"id": "search", "query": "剑"}],
	["09-bookshelf", {"id": "mine"}],
	["10-mobs", {"id": "mobs"}],
	["11-recipes", {"id": "recipes"}],
	["12-heroes", {"id": "heroes"}],
	["13-warrior", {"id": "hero/WARRIOR"}],
	["14-mage-talents", {"id": "hero/MAGE", "part": 2}],
	["15-talent", {"id": "talent/HEARTY_MEAL"}],
	["16-subclass", {"id": "sub/GLADIATOR"}],
	["17-ability", {"id": "ability/HEROIC_LEAP"}],
	["18-challenges", {"id": "index", "kind": "challenge"}],
	["19-encounters", {"id": "index", "kind": "encounter"}],
	["20-traps", {"id": "index", "kind": "trap"}],
	["21-terrain", {"id": "terrain/HIGH_GRASS"}],
	["22-alchemy", {"id": "index", "kind": "formula"}],
	["23-talents", {"id": "index", "kind": "talent", "filter": "牧师", "tier": 2}],
	["24-rare", {"id": "encounter/Albino"}],
	["25-status", {"id":"index", "kind":"buff", "compact":true}],
	["26-burning", {"id":"buff/Burning"}],
	["27-rooms", {"id":"index", "kind":"room"}],
	["28-sewers", {"id":"room/GuideSewers"}],
	["29-crystal", {"id":"room/CrystalChoiceRoom"}],
	["30-debuff", {"id":"index", "kind":"buff", "filter":"减益"}],
	["31-badges", {"id":"index", "kind":"badge"}],
	["32-diamond", {"id":"index", "kind":"badge", "filter":"钻石", "list":true}],
	["33-unlock", {"id":"badge/UNLOCK_MAGE"}],
	["34-classes", {"id":"badge/BOSS_SLAIN_1_ALL_CLASSES"}],
	["35-subclasses", {"id":"badge/BOSS_SLAIN_3_ALL_SUBCLASSES"}],
	["36-causes", {"id":"badge/DEATH_FROM_ALL"}],
	["37-plants", {"id":"index","kind":"plant"}],
	["38-warden", {"id":"index","kind":"plant","warden":true}],
	["39-sungrass", {"id":"plant/Sungrass"}],
	["40-quests", {"id":"index","kind":"quest"}],
	["41-reforge", {"id":"quest/Reforge"}],
	["42-vault", {"id":"quest/VaultScore"}],
	["43-scoring", {"id":"index","kind":"score"}],
	["44-million", {"id":"score/Million"}],
	["45-planner", {"id":"planner","progress":"50000","treasure":"18000","explore":"15000",
		"bosses":"14000","quests":"8000","ending":2,"challenges":6}],
	["46-details", {"id":"planner","details":true,"level":"30","depth":"26","gold":"11500","held":"9500",
		"full":"16","one":"2","two":"2","ending":2,"challenges":7,"goo":"1000","yog":"8500","smith":"3000"}],
	["47-journal", {"id":"journal"}],
	["48-rare-log", {"id":"journal","section":"RARE","view":1}],
	["49-hazards", {"id":"index","kind":"hazard"}],
	["50-fire", {"id":"hazard/Fire"}],
	["51-contents", {"id":"guide"}],
	["52-champions", {"id":"index","kind":"effect","filter":"精英词缀"}],
	["53-giant", {"id":"effect/Giant"}],
	["54-stories", {"id":"index","kind":"lore"}],
	["55-epilogue", {"id":"lore/HALLS_KING"}],
	["56-loot", {"id":"loot"}],
	["57-bandit", {"id":"loot","target":"encounter/Bandit"}],
	["58-drops", {"id":"loot","query":"肉"}],
	["59-goo", {"id":"bosses","boss":0,"phase":1,"hard":true,"move":1,"armor":"MailArmor","level":3}],
	["60-tengu", {"id":"bosses","boss":1,"phase":1}],
	["61-dm300", {"id":"bosses","boss":2,"phase":1}],
	["62-king", {"id":"bosses","boss":3,"phase":1,"hard":true}],
	["63-yog", {"id":"bosses","boss":4,"phase":4,"hard":true}],
	["64-transfer", {"id":"transfer"}],
	["65-legacy", {"id":"transfer","manual":true}],
	["66-hermit", {"id":"encounter/HermitCrab"}],
]
const EARNED := ["badge/UNLOCK_MAGE", "badge/UNLOCK_HUNTRESS", "badge/UNLOCK_CLERIC",
	"badge/DEATH_FROM_FIRE", "badge/BOSS_CHALLENGE_5", "badge/MONSTERS_SLAIN_1"]
const STEPS := ["badge/BOSS_SLAIN_1_ALL_CLASSES:hero/WARRIOR", "badge/BOSS_SLAIN_1_ALL_CLASSES:hero/CLERIC",
	"badge/BOSS_SLAIN_3_ALL_SUBCLASSES:sub/GLADIATOR", "badge/BOSS_SLAIN_3_ALL_SUBCLASSES:sub/BATTLEMAGE",
	"badge/BOSS_SLAIN_3_ALL_SUBCLASSES:sub/WARDEN", "badge/BOSS_SLAIN_3_ALL_SUBCLASSES:sub/PALADIN"]
const STARS := ["i/Longsword", "m/Skeleton", "i/MailArmor", "i/RunicBlade", "t/topic13-1"]
const TABS := ["Torch", "LostBackpack", "Skeleton", "Guidebook", "@chest"]
const TOOLS := ["RunicBlade", "RoundShield", "SkeletonKey", "AlchemistsToolkit", "Goo", "GoldenKey"]
const DECOR := {
	"@chest": Rect2(80, 32, 16, 14), "PotionOfHealing": Rect2(0, 352, 12, 14),
	"ScrollOfUpgrade": Rect2(32, 304, 15, 14), "RingOfHaste": Rect2(32, 224, 8, 10)
}
var regions := {}

func _initialize():
	call_deferred("capture")

func fail(message: String):
	push_error("Gallery: " + message)
	quit(1)

func shown(parent: Node, kind: String) -> Array:
	return parent.find_children("*", kind, true, false).filter(
		func(node): return node.is_visible_in_tree() and not node.is_queued_for_deletion())

func index_regions(art: Dictionary):
	regions["res://images/items/items.png"] = DECOR.values()
	for pair in art.values():
		var path: String = "res://images/" + pair[0]
		if not regions.has(path):
			regions[path] = []
		regions[path].append(pair[1])

func matches_art(app, texture, key: String) -> bool:
	if not texture is AtlasTexture or not texture.atlas:
		return false
	var art = ["items/items.png", DECOR[key]] if DECOR.has(key) else app.art[key]
	return texture.atlas.resource_path == "res://images/" + art[0] and texture.region == art[1]

func portrait(app, card: Control, key: String) -> bool:
	var images := shown(card, "TextureRect")
	return images.size() == 1 and images[0].size.x > 0 and images[0].size.y > 0 \
		and matches_art(app, images[0].texture, key)

func check_visuals(app) -> String:
	# Inspect mounted controls only. The shared cache also retains prior pages.
	for control in shown(app, "Button") + shown(app, "TextureRect"):
		var texture = control.icon if control is Button else control.texture
		if texture is AtlasTexture:
			if not texture.atlas or not texture.region.has_area() \
					or texture.region not in regions.get(texture.atlas.resource_path, []) \
					or not Rect2(Vector2.ZERO, texture.atlas.get_size()).encloses(texture.region):
				return "invalid atlas region %s on %s" % [texture.region, control.get_path()]

	var nav := shown(app.scroller.get_parent().get_child(-1), "Button")
	if nav.size() != TABS.size():
		return "expected five visible navigation buttons"
	var right := 0.0
	for i in TABS.size():
		var rect: Rect2 = nav[i].get_global_rect()
		if rect.size.x < 48 or rect.size.y < 48 or rect.position.x < right \
				or not app.get_global_rect().encloses(rect):
			return "navigation button %s at %s" % [TABS[i], rect]
		right = rect.end.x
		if not matches_art(app, nav[i].icon, TABS[i]):
			return "navigation icon " + TABS[i]

	match app.page.id:
		"home":
			var grids := shown(app.body, "GridContainer")
			if grids.size() < 2:
				return "missing home grids"
			var tiles := shown(grids[0], "Button")
			var tools := shown(grids[1], "Button")
			if tiles.size() != 12 or tools.size() != TOOLS.size():
				return "expected twelve categories and six tools"
			for i in tiles.size():
				var key: String = app.SHELVES[i][1]
				if key == "DriedRose": key = "TimekeepersHourglass"
				if not portrait(app, tiles[i], key):
					return "category icon " + app.SHELVES[i][0]
			for i in tools.size():
				if not matches_art(app, tools[i].icon, TOOLS[i]):
					return "tool icon " + TOOLS[i]
		"index":
			if app.page.kind == "badge":
				var bars := shown(app.body, "ProgressBar")
				var ids = app.find_results()
				var tiles := shown(app.matches_box, "Button")
				var marked = ids.filter(func(id): return id in EARNED)
				if bars.size() != 1 or bars[0].value != marked.size() or bars[0].max_value != ids.size():
					return "badge progress"
				if tiles.size() != ids.size(): return "badge directory"
				for i in ids.size():
					if not portrait(app, tiles[i], app.extras[ids[i]].art):
						return "badge " + ids[i]
					if not app.page.get("list", false):
						var stack = tiles[i].get_child(0)
						if not tiles[i].get_global_rect().encloses(stack.get_global_rect()):
							return "badge tile overflow " + ids[i]
		"badge/BOSS_SLAIN_1_ALL_CLASSES", "badge/BOSS_SLAIN_3_ALL_SUBCLASSES", "badge/DEATH_FROM_ALL":
			var bars := shown(app.body, "ProgressBar")
			var goals := {"badge/BOSS_SLAIN_1_ALL_CLASSES":[2, 6], "badge/BOSS_SLAIN_3_ALL_SUBCLASSES":[4, 12],
				"badge/DEATH_FROM_ALL":[1, 9]}
			var goal = goals[app.page.id]
			if bars.size() != 1 or bars[0].value != goal[0] or bars[0].max_value != goal[1]:
				return "badge checklist " + app.page.id
		"heroes":
			var paintings := shown(app.body, "TextureRect")
			if paintings.size() != 6:
				return "hero paintings"
			for node in paintings:
				if not node.texture or not node.texture.resource_path.ends_with(".jpg"):
					return "missing original splash"
		"room/GuideSewers":
			var splash = app.body.get_child(0)
			if not splash is TextureRect or not splash.texture.resource_path.ends_with("/sewers.jpg"):
				return "missing sewers illustration"
		"effect/Giant", "lore/HALLS_KING", "hazard/Fire", "plant/Sungrass", "quest/Reforge", "quest/VaultScore", "score/Million", "badge/UNLOCK_MAGE", "buff/Burning", "room/CrystalChoiceRoom", "talent/HEARTY_MEAL", "sub/GLADIATOR", "ability/HEROIC_LEAP":
			if not portrait(app, app.body.get_child(0), app.extras[app.page.id].art):
				return "original skill icon"
		"i/Longsword", "m/Skeleton":
			if not portrait(app, app.body.get_child(0), app.page.id.get_slice("/", 1)):
				return "detail portrait"
		"c/6":
			var cards := shown(app.body, "Button")
			if cards.size() != 7:
				return "expected seven chapter topics"
			var keys := ["StoneOfIntuition", "Sungrass.Seed", "StoneOfBlink", "Pasty", "EnergyCrystal", "Bomb", "AlchemyPage"]
			for i in cards.size():
				if not portrait(app, cards[i], keys[i]):
					return "chapter topic portrait"
		"recipes":
			var sample := shown(app.matches_box.get_child(1), "TextureRect")
			if sample.size() != 3 or not matches_art(app, sample[0].texture, "StewedMeat") \
					or not matches_art(app, sample[1].texture, "MysteryMeat") \
					or not matches_art(app, sample[2].texture, "EnergyCrystal"):
				return "recipe output, ingredient and energy illustrations"
		"mine":
			var images := shown(app.body, "TextureRect")
			if images.size() != STARS.size() or not matches_art(app, images[0].texture, "Longsword") \
					or not matches_art(app, images[1].texture, "Skeleton"):
				return "bookshelf portraits"
	return ""

func capture():
	var state := OS.get_environment("XDG_DATA_HOME")
	var output := OS.get_environment("GALLERY_OUTPUT")
	if output.is_empty() or state.is_empty() or not OS.get_user_data_dir().begins_with(state + "/"):
		return fail("launch with bash tools/gallery.sh for isolated user data")
	var layout_only := OS.get_cmdline_user_args().has("--layout-only")
	if not layout_only and DisplayServer.get_name() == "headless":
		return fail("screenshots require a real display and an output directory")

	var size := Vector2i(360, 800) if OS.get_cmdline_user_args().has("--narrow") else Vector2i(390, 844)
	# Keep one logical pixel per physical pixel to stress small-width layouts.
	root.content_scale_size = size
	var screen := Control.new()
	screen.size = size
	root.add_child(screen)
	if not layout_only:
		Input.warp_mouse(Vector2(1, 1))
	var app = load("res://main.tscn").instantiate()
	screen.add_child(app)
	for i in 4:
		await process_frame
	index_regions(app.art)
	for entry in PAGES:
		var name: String = entry[0]
		app.page = entry[1].duplicate(true)
		if app.page.id == "mine":
			for id in STARS:
				if not app.entries.has(id):
					return fail("missing sample " + id)
			app.record = {"stars": STARS.duplicate(), "recent": [], "notes": {}}
		if app.page.get("kind") == "badge" or app.page.id.begins_with("badge/"):
			app.record = {"stars": [], "recent": [], "notes": {}, "badges": EARNED.duplicate(), "badgeSteps": STEPS.duplicate()}
		if app.page.id == "journal":
			app.record["journalSeen"] = ["encounter/Albino","m/Skeleton","i/Longsword","plant/Sungrass"]
		app.repaint()
		for i in 6:
			await process_frame
		if app.body.get_child_count() < 2 or app.body.size.x <= 0 or app.body.size.x > app.scroller.size.x + 1:
			return fail("%s invalid content %s in %s" % [name, app.body.size, app.scroller.size])
		if app.scroller.get_global_rect().end.x > size.x or app.scroller.size.y <= 0:
			return fail("%s viewport overflow at %s" % [name, size])
		if app.page.id == "search" and not app.find_results().has("i/Longsword"):
			return fail("missing search results")
		var visual_issue := check_visuals(app)
		if not visual_issue.is_empty():
			return fail("%s: %s" % [name, visual_issue])
		if layout_only:
			continue
		await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		if image == null or image.get_size() != size:
			return fail("%s expected viewport %s" % [name, size])
		var error := image.save_png(output.path_join(name + ".png"))
		if error != OK:
			return fail("%s: %s" % [name, error_string(error)])
		print("Saved ", name, " ", size)
	print("GALLERY ", PAGES.size(), " ", size.x, "x", size.y, " OK")
	quit(0)
