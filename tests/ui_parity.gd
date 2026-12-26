extends SceneTree
# This baseline comes from v1.1.0 at 66ef307. Only headless tests use GDScript.
var app
var groups = {}
var failed = 0
var count = 0
var baseline = OS.get_cmdline_user_args().has("baseline")
var raw = OS.get_cmdline_user_args().has("raw")
var record_file
func _initialize():
	call_deferred("exercise")

func collect(node, out):
	var row = [node.get_class(), node.get_child_count()]
	if node is Label or node is RichTextLabel or node is Button or node is LineEdit or node is TextEdit:
		var content = node.text
		if content.begins_with("地牢图鉴  1."): content="地牢图鉴"
		row.append(content)
	if node is Button: row.append(node.disabled)
	if node is OptionButton:
		var options = []
		for i in node.item_count: options.append(node.get_item_text(i))
		row.append([node.selected,options])
	if node is LineEdit or node is TextEdit: row.append(node.placeholder_text)
	if node is TextureRect and node.texture is AtlasTexture: row.append(str(node.texture.region))
	if node is HSlider or node is ProgressBar: row.append([node.min_value,node.max_value,node.value])
	out.append(row)
	for child in node.get_children(): collect(child,out)

func capture(id, params={}):
	app.page = {"id":id}
	app.page.merge(params)
	app.repaint()
	var rows = []
	collect(app.body, rows)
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
				push_error("Visible control regression " + group)
		if digests.size() != reference.size(): failed += 1
	if not failed: print("UI_PARITY ", count, " scenes OK")
	quit(1 if failed else 0)
