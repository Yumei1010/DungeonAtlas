extends SceneTree
# Only times find_results on an existing index. UI painting and engine startup are excluded.
const QUERIES = ["剑", "血瓶", "伤害", "DM-300", "SkEleTon", "长剑", "伏击", "僵尸", "护甲", "potion_of_healing", "治疗药剂", "不存在的条目"]
const ROUNDS = 10

func _initialize():
	call_deferred("run")

func run():
	var app = load("res://main.tscn").instantiate()
	root.add_child(app)
	await process_frame
	app.page = {"id":"search"}
	var times = []
	var matches = 0
	for batch in range(6):
		var start = Time.get_ticks_usec()
		matches = 0
		for rep in range(ROUNDS):
			for word in QUERIES:
				app.page.query = word
				matches += app.find_results().size()
		if batch > 0:
			times.append((Time.get_ticks_usec()-start)/float(QUERIES.size()*ROUNDS))
	times.sort()
	print("QUERY_US median=%.1f samples=%s hits=%s"%[times[2], times, matches])
	quit(0)
