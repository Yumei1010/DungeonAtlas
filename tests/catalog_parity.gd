extends SceneTree
# Exercise all indexed cards and recipe links against the bundled reference data.
var app
var failures = 0
var count = 0

func _initialize():
	call_deferred("run")

func expect(ok, label):
	count += 1
	if not ok:
		failures += 1
		if failures <= 6: push_error("Catalog mismatch " + str(label))

func normalize(text):
	return text.to_lower().replace(" ","").replace(".","").replace("-","").replace("·","").replace("_","").replace("　","")

func run():
	app = load("res://main.tscn").instantiate()
	root.add_child(app)
	await process_frame
	var source = app.nums.recipes
	var queries = ["", "血瓶", "M-e.A_T", "酒", "  　", "无此配方"]
	for i in source.size():
		var r = source[i]
		queries.append_array([r.key,r.name,r.materials])
		var ingredients = []
		for part in r.materials.split(" + "):
			for key in app.items:
				if app.items[key].name == part.get_slice(" ×",0): ingredients.append(key)
		expect(ingredients == Array(app.atlas_bridge.Ingredients(i)),r.key)
	for key in app.items:
		var expected = []
		for i in source.size():
			# The old substring check incorrectly matched 蜂蜜罐 in 破碎蜂蜜罐.
			var parts = source[i].materials.split(" + ")
			var matches = Array(parts).any(
				func(part): return part.begins_with(app.items[key].name+" ×"))
			if source[i].key == key or matches: expected.append(i)
		expect(expected == Array(app.atlas_bridge.RelatedRecipes(key)),key)
	for q in queries:
		var expected = []
		for i in source.size():
			var r = source[i]
			if not normalize(q) or normalize(q) in normalize(r.name+r.key+r.materials+app.aliases.get(r.key,"")): expected.append(i)
		expect(expected == Array(app.atlas_bridge.FindRecipes(q)),q)
	var c = app.read_json("categories")
	for id in app.entries:
		var e = app.entries[id]
		if app.extras.has(id):
			var record = app.extras[id]
			expect(e.name == record.name and e.sub == record.sub and e.art == record.art, id)
			continue
		var key = id.get_slice("/",1)
		if id.begins_with("i/"):
			var it = app.items[key]
			var sub = ("T%d  ·  "%it.tier if it.tier else "")+it.group
			expect(e.name==it.name and e.sub==sub and e.art==key,id)
		elif id.begins_with("m/"):
			var mob = app.mobs[key]
			var sub = c.REGIONS[int(mob.floor/5)]+"  ·  第 %d 层起"%mob.floor
			expect(e.name==mob.name and e.sub==sub and e.art==key,id)
		else:
			var t = app.topics[key]
			var sub = "第 %02d 章  ·  "%int(t.chapter)+app.book.chapters[int(t.chapter)-1].name
			var boss = int(key.get_slice("-",1))
			var art = c.BOSSES[boss-1] if int(t.chapter)==13 and boss<=5 else ""
			expect(e.name==t.name and e.sub==sub and e.art==art,id)
	expect(app.atlas_bridge.Ingredients(-1).is_empty(), "invalid recipe")
	if not failures: print("CATALOG_PARITY ",count," OK")
	quit(1 if failures else 0)
