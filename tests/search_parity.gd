extends SceneTree
# Snapshot from Godot 4.8 standard. For positive tiers only, skip items with empty tiers.
# Each digest covers the query parameters and the complete, ordered list of IDs.
var app
var snapshots = {}
var total = 0

func _initialize():
	call_deferred("exercise")

func compare(section, params):
	app.page = params
	# Compare the original 442 records in their full original order. New
	# records can interleave; their exact search hits are checked below.
	var ids = app.find_results().filter(func(id): return not app.extras.has(id))
	if not snapshots.has(section):
		snapshots[section] = HashingContext.new()
		snapshots[section].start(HashingContext.HASH_SHA256)
	var line = JSON.stringify([params, ids]) + "\n"
	snapshots[section].update(line.to_utf8_buffer())
	total += 1

func exercise():
	app = load("res://main.tscn").instantiate()
	root.add_child(app)
	await process_frame
	for id in app.extras:
		for term in [app.extras[id].name, id.get_slice("/", 1)]:
			app.page = {"id":"search", "query":term}
			if not app.find_results().has(id):
				push_error("Missing global search hit " + id + " for " + term)
				quit(1)
				return
	for id in app.entries:
		if app.extras.has(id): continue
		compare("names", {"id":"search","query":app.entries[id].name})
		compare("keys", {"id":"search","query":id.get_slice("/", 1)})
	for key in app.aliases:
		for word in app.aliases[key].split(" ", false):
			compare("aliases", {"id":"search","query":word})
	for q in ["","血瓶","伏击","食尸鬼","强化","甲","镀金"," 首 领　","SkEleTon",
			"DM-300","D.M·3_00","potion_of.Healing","火","长剑","没这条资料","_·.　-"]:
		compare("text", {"id":"search","query":q})
	for shelf in range(app.SHELVES.size()+1):
		for tier in range(6):
			for q in ["","剑","甲","伤害","T2"]:
				compare("items" if tier == 0 else "tier-%02d"%shelf, {"id":"items","query":q,"shelf":shelf,"tier":tier})
	for region in range(app.REGIONS.size()+1):
		for q in ["","Goo","DM-300","骷髅","伤害","首领","矮人","天狗"]:
			compare("mobs-%d"%region, {"id":"mobs","query":q,"region":region})
	var result = {"cases":total}
	for key in snapshots:
		result[key] = snapshots[key].finish().hex_encode()
	if OS.get_cmdline_user_args().has("baseline"):
		if ClassDB.class_exists("CSharpScript"):
			push_error("Capture only in the standard Godot baseline")
			quit(1)
			return
		print("BASELINE ", JSON.stringify(result))
		quit(0)
		return
	var expected = JSON.parse_string(FileAccess.get_file_as_string("res://tests/search_reference.json"))
	# JSON numbers load as floating point, while Dictionary equality checks types.
	if expected is Dictionary and expected.has("cases"):
		expected.cases = int(expected.cases)
	if expected == null or result != expected:
		push_error("Search snapshot mismatch")
		for key in result:
			if expected == null or result[key] != expected.get(key):
				push_error("Search parity failed in " + key)
		quit(1)
		return
	print("SEARCH_PARITY ",total," ordered queries OK")
	quit(0)
