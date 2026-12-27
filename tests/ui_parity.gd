extends SceneTree
# Semantic snapshots for both original and expanded routes. Regenerate in an
# isolated XDG directory and inspect the -- raw records before accepting changes.
var app
var groups = {}
var failed = 0
var count = 0
var baseline = OS.get_cmdline_user_args().has("baseline")
var raw = OS.get_cmdline_user_args().has("raw")
var record_file
func _initialize():
	call_deferred("exercise")

# Compare the reading order and button ownership independently of decorative
# sprites and container nesting. The harness hides body to avoid layout work.
func collect(node, out, shown = true):
	if node is CanvasItem and node != app.body:
		shown = shown and node.visible
	var row = [node.get_class(), shown]
	if node is Label or node is RichTextLabel or node is Button or node is LineEdit or node is TextEdit:
		var content = node.text.strip_edges()
		if content.begins_with("地牢图鉴  1."): content = "地牢图鉴"
		row.append(content)
		if node is Button: row.append(node.disabled)
		if node is OptionButton:
			var options = []
			for i in node.item_count:
				options.append([node.get_item_text(i).strip_edges(), node.is_item_disabled(i)])
			row.append([node.selected, options])
		if node is LineEdit or node is TextEdit:
			row.append([node.placeholder_text.strip_edges(), node.editable])
		# Old builds displayed these markers in place of missing artwork.
		if not (node is Label and content in ["§", "◇"]):
			out.append(row)
	elif node is HSlider or node is ProgressBar:
		row.append([node.min_value, node.max_value, node.value, node.step])
		out.append(row)
	for child in node.get_children(): collect(child, out, shown)
	if node is Button: out.append(["/Button"])

func capture(id, params={}):
	app.page = {"id":id}
	app.page.merge(params)
	app.repaint()
	var rows = []
	collect(app, rows)
	var key = id+JSON.stringify(params)
	var encoded = JSON.stringify(rows)
	if raw: record_file.store_line(JSON.stringify([key,rows]))
	var section = id.get_slice("/",0)
	if not groups.has(section): groups[section] = HashingContext.new(); groups[section].start(HashingContext.HASH_SHA256)
	groups[section].update((key+"\n"+encoded+"\n").to_utf8_buffer())
	count+=1
	if count%8 == 0: await process_frame

func exercise():
	if raw: record_file = FileAccess.open("user://ui-capture.jsonl", FileAccess.WRITE)
	app = load("res://main.tscn").instantiate()
	root.add_child(app)
	await process_frame
	app.body.visible = false
	for id in ["home","search","items","mobs","guide","mine","recipes","floors","compare","sim","about"]:
		await capture(id)
	await capture("heroes")
	for kind in ["sub","ability","talent","challenge","encounter","trap","terrain","formula","buff","room","badge","plant","quest","score","hazard","effect","lore"]:
		await capture("index",{"kind":kind})
	for group in ["青铜", "白银", "黄金", "铂金", "钻石"]:
		await capture("index",{"kind":"badge","filter":group})
	await capture("index",{"kind":"badge","list":true})
	await capture("index",{"kind":"badge","earned":2})
	await capture("index",{"kind":"badge","query":"UNLOCK_MAGE"})
	await capture("index",{"kind":"buff","compact":true})
	for group in ["增益","减益","中性"]:
		await capture("index",{"kind":"buff","filter":group})
	for group in ["区域与事件","特殊房间","隐藏房间"]:
		await capture("index",{"kind":"room","filter":group})
	await capture("index",{"kind":"buff","query":"Burning"})
	await capture("index",{"kind":"room","query":"CrystalChoiceRoom"})
	for id in app.extras:
		if id.begins_with("hero/"):
			for part in [1,2,3]: await capture(id,{"part":part})
	for ix in 14: await capture("c/"+str(ix+1))
	for id in app.entries: await capture(id)
	for ix in app.nums.floors.size(): await capture("floors",{"floor":ix})
	for q in ["血瓶","DM-300","长剑","伏击","找不到的条目"]:
		await capture("search",{"query":q})
	for i in 5: await capture("items",{"tier":i+1})
	for i in 5: await capture("mobs",{"region":i+1})
	await capture("recipes",{"query":"肉"})
	await capture("i/Longsword",{"sources":true,"level":3})
	await capture("m/Skeleton",{"sources":true})
	if raw: record_file.close()
	if count != 558 + app.extras.size():
		failed += 1
		push_error("Unexpected number of UI states " + str(count))
	var digests = {}
	for group in groups:
		digests[group] = groups[group].finish().hex_encode()
	if baseline:
		print("BASELINE ",JSON.stringify(digests))
	else:
		var reference = JSON.parse_string(FileAccess.get_file_as_string("res://tests/ui_reference.json"))
		for group in reference:
			if digests.get(group) != reference[group]:
				failed += 1
				push_error("UI content or control regression %s (actual %s)" % [group, digests.get(group, "missing")])
		if digests.size() != reference.size(): failed += 1
	if not failed: print("UI_PARITY ", count, " scenes OK")
	quit(1 if failed else 0)
