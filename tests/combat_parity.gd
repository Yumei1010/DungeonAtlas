extends SceneTree
# Capture -- baseline only from the unmodified v1.0.0 scene with standard Godot.
# Replays real controls, independent of the type chosen for JSON integers by C#.
var app
var bridge
var baseline = false
var failed = 0
var gear_count = 0
var comparisons = 0
var simulations = 0
var digests = {}

func _initialize():
	call_deferred("exercise")

func check(ok, detail):
	if not ok:
		failed += 1
		if failed <= 8:
			push_error("Combat parity: " + str(detail))

func record(section, row):
	if not digests.has(section):
		var digest = HashingContext.new()
		digest.start(HashingContext.HASH_SHA256)
		digests[section] = digest
	digests[section].update((JSON.stringify(row) + "\n").to_utf8_buffer())

func capture(node, output):
	if node is Label:
		output.append(node.text)
	elif node is OptionButton:
		output.append([node.selected, node.text, node.item_count])
	elif node is Button:
		output.append([node.text, node.disabled])
	elif node is ProgressBar or node is HSlider:
		output.append([node.min_value, node.max_value, node.value])
	for child in node.get_children():
		capture(child, output)

func screen_values():
	var result = []
	capture(app.body, result)
	return result

func verify_stats(key, level, gear):
	var row = gear.levels[level]
	var block = gear.block[level] if gear.block else [null, null]
	var expected = {
		"min":row[0], "max":row[1], "strength":row[2], "surprise":row[3],
		"midpoint":(row[0]+row[1])*0.5, "block_min":block[0], "block_max":block[1],
		"rate":1.0/gear.delay if gear.delay else null,
	}
	for key_name in ["acc","delay","reach","uses","skill","note"]:
		expected[key_name] = gear[key_name]
	if key in ["Flail","Dagger"]:
		expected.can_ambush = key != "Flail"
	var actual = bridge.GearStats(key, level)
	for field in expected:
		check(actual.has(field) and is_same_value(actual[field], expected[field]),
			"%s +%d %s" % [key, level, field])

func is_same_value(value, expected):
	if expected is int or expected is float:
		return (value is int or value is float) and absf(value - expected) < 0.0000001
	return typeof(value) == typeof(expected) and value == expected

func exercise_gear(data):
	for key in data.gear:
		var gear = data.gear[key]
		var start = 1 if key == "SpiritBow" else 0
		var last = gear.levels.size() - 1
		var armor = app.items.has(key) and app.items[key].group == "护甲"
		var caps = []
		if not baseline:
			caps = Array(bridge.GrowthCaps(key))
			check(caps.size() == last+1 and bridge.HasGear(key), "growth " + key)
			check(Array(bridge.GearLimits(key)) == [start, last], "limits " + key)
			check(bridge.GearStats(key, start-1).is_empty(), "below range " + key)
			check(bridge.GearStats(key, last+1).is_empty(), "above range " + key)
		app.wipe(app.body)
		app.page = {"id":"i/"+key,"level":start}
		app.gear_panel(key, armor)
		var slider = app.body.find_children("*", "HSlider", true, false)[0]
		for level in range(start, last+1):
			slider.value = level
			check(app.page.level == level, "slider " + key)
			record("gear/"+key, [level,screen_values()])
			gear_count += 1
			if not baseline:
				verify_stats(key, level, gear)
				check(caps[level] == gear.levels[level][1], "%s +%d cap"%[key,level])
			if not armor and key != "SpiritBow":
				var cells = []
				for value in app.tc_data(key, level):
					cells.append(app.tc_num(value))
				record("comparison/"+key, [level,cells])
				comparisons += 1
		await process_frame

func exercise_compare():
	app.page = {"id":"compare"}
	for pair in [["Longsword","RunicBlade",5],["Longsword","RunicBlade",6],
			["TippedDart","Crossbow",20],["Flail","Dagger",0],["Greatshield","Shuriken",11],
			["Dart","MagesStaff",1],["Gloves","Spear",3],["SpiritBow","MailArmor",21]]:
		app.wipe(app.body)
		app.tc_left = pair[0]
		app.tc_right = pair[1]
		app.tc_level = pair[2]
		app.compare_page()
		record("compare-page", [pair, screen_values()])
		await process_frame

func exercise_sim(data):
	var enemies = []
	var armors = []
	var levels = []
	var series = {}
	for row in data.sim:
		if row[0] not in enemies: enemies.append(row[0])
		if row[1] not in armors: armors.append(row[1])
		if int(row[2]) not in levels: levels.append(int(row[2]))
	if not baseline:
		check(Array(bridge.SimulationEnemies()) == enemies, "enemy order")
		check(Array(bridge.SimulationArmors()) == armors, "armor order")
		check(Array(bridge.SimulationLevels()) == levels, "level order")
		check(bridge.ArmorSeries("Necromancer","MailArmor").is_empty(), "unsupported enemy")
		check(bridge.ArmorSeries("Rat","Longsword").is_empty(), "unsupported armor")
		var nearest = 0
		for level in range(21):
			if level in levels: nearest = level
			check(bridge.ArmorLevel(level) == nearest, "armor level %d"%level)
	app.page = {"id":"sim"}
	for row in data.sim:
		var group = row[0]+"/"+row[1]
		var level = int(row[2])
		if not baseline:
			if not series.has(group):
				series[group] = bridge.ArmorSeries(row[0],row[1])
				check(series[group].size() == levels.size(), group)
			var values = series[group].get(level, [])
			check(values.size() == 3, group + " metrics")
			for i in range(3):
				check(i < values.size() and is_same_value(values[i],row[3+i]),
					"%s +%d metric %d" % [group, level, i])
		app.wipe(app.body)
		app.tc_enemy = row[0]
		app.tc_armor = row[1]
		app.tc_sim_level = level
		app.sim_page()
		record("sim/"+row[0], [row[1],level,screen_values()])
		simulations += 1
		if simulations % 12 == 0:
			await process_frame
	app.page = {"id":"i/MailArmor", "level":5}
	app.tc_enemy = "Skeleton"
	app.use_gear("MailArmor",true)
	check(app.tc_sim_level == 3 and app.page.get("requested") == 5, "armor fallback")
	record("sim/fallback", screen_values())
	await process_frame
	await process_frame

func exercise():
	baseline = OS.get_cmdline_user_args().has("baseline")
	if baseline and ClassDB.class_exists("CSharpScript"):
		push_error("Capture the reference on the standard engine only")
		quit(1)
		return
	app = load("res://main.tscn").instantiate()
	root.add_child(app)
	await process_frame
	# Read a fresh copy instead of trusting cached or transformed application data.
	var data = JSON.parse_string(FileAccess.get_file_as_string("res://data/numbers.json"))
	if not baseline:
		bridge = app.atlas_bridge
		var choices = []
		for tier in range(1,6):
			for key in data.gear:
				if key == "SpiritBow" or not app.items.has(key): continue
				var item = app.items[key]
				if item.group != "护甲" and int(item.tier) == tier:
					choices.append(key)
		choices.append("TippedDart")
		check(Array(bridge.WeaponChoices(app.items)) == choices, "weapon order")
		check(bridge.GearLimits("Unknown").is_empty(), "missing gear limits")
		check(bridge.GearStats("Unknown",0).is_empty(), "missing gear stats")
	# Exercise controls without spending time drawing every intermediate layout.
	app.body.visible = false
	await exercise_gear(data)
	await exercise_compare()
	await exercise_sim(data)
	check(gear_count == 1185 and comparisons == 1050 and simulations == 690, "case count")
	var result = {}
	for key in digests:
		result[key] = digests[key].finish().hex_encode()
	if baseline and failed == 0:
		print("BASELINE ",JSON.stringify(result))
	elif not baseline:
		var reference = JSON.parse_string(FileAccess.get_file_as_string("res://tests/combat_reference.json"))
		check(reference.size() == result.size(), "reference groups")
		for key in reference:
			check(reference[key] == result.get(key), key + " differs from v1.0.0")
	if failed:
		push_error("Combat regression count: %d" % failed)
		quit(1)
		return
	print("COMBAT_PARITY ",gear_count," gear levels, ",comparisons," comparisons, ",simulations," simulations OK")
	quit(0)
