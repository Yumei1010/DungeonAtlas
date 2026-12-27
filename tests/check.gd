extends SceneTree
var app
var checked=0
var issues=0
func _initialize():
	call_deferred("exercise")

func check(ok,what):
	if not ok:
		issues+=1
		push_error(str(what))
	checked+=1

func show(id,params={}):
	app.page={"id":id}
	app.page.merge(params)
	app.repaint()
	for i in 4: await process_frame
	check(app.body.get_child_count()>1,id+" empty")
	check(app.body.size.x<=app.size.x-27 and app.body.size.x>=260,"%s body %s root %s"%[id,app.body.size,app.size])
	if not id.begins_with("i/") and not id.begins_with("m/") and not id.begins_with("t/"):
		print(id," body ",app.body.size, " view ",app.scroller.size)
	if id=="home":
		for n in app.body.get_children(): print(n.get_class()," ",n.position," ",n.size)
		for tile in app.body.find_children("*", "GridContainer", true, false)[0].get_children():
			var wrapper=tile.get_child(0)
			check(wrapper.size.y<=tile.size.y+1,"tile height")
			check(wrapper.size.x<=tile.size.x+1,"tile width")
	if id.begins_with("t/"):
		# Boss chapters have an extra shortcut ahead of the article.
		var article = app.body.find_children("*","RichTextLabel",false,false)
		check(article.size()==1 and article[0].size.y>30,id+" guide text invisible")
		check(article.size()==1 and article[0].get_parsed_text().length()>20,"guide missing "+id)
	if id.begins_with("i/") or id.begins_with("m/"):
		check(app.body.get_child(0).size.y>60,id+" header missing")

func exercise():
	app=load("res://main.tscn").instantiate()
	var screen=Control.new()
	screen.size=Vector2(390,844)
	root.add_child(screen)
	screen.add_child(app)
	for i in 4: await process_frame
	print("Viewport ",app.size,"; DS ",DisplayServer.get_name())
	check(app.items.size()==344,"items")
	check(app.mobs.size()==24,"mobs")
	check(app.topics.size()==74,"topics")
	check(app.art.size()==323 + app.read_json("field-art").size() + app.read_json("encounter-art").size(), "sprite count")
	check(app.entries.size()==442 + app.extras.size(), "entries")
	check(app.nums.sim.size()==690,"sim")
	for key in app.art:
		app.sprite(app.body,key)
		check(app.cached_texture(key).atlas!=null,key)
		check(Rect2(Vector2.ZERO,app.cached_texture(key).atlas.get_size()).encloses(app.art[key][1]),key+" bounds")
	for id in ["home","items","mobs","guide","mine","search","compare","sim","planner","journal","transfer","loot","bosses","floors","recipes","about","license/godot","license/OFL","license/dejavu","license/shattered","license/items","license/monsters","license/field","license/badges","heroes"]:
		await show(id)
		if id=="recipes": check(app.matches_box.get_child_count()==26,"all fixed recipes")
		if id=="search":
			for q in ["血瓶","Skeleton","长剑","伏击","DM-300","治疗药剂","食尸鬼"]:
				app.query_changed(q)
				var results=app.find_results()
				check(results.size()>0,q)
				print(q," -> ",results.slice(0,2))
		if id=="items":
			var total=0
			for i in 12:
				app.page.shelf=i+1
				total+=app.find_results().size()
			check(total==344,"categories "+str(total))
		if id=="mobs": check(app.find_results().size()==29,"monsters + bosses")
	for kind in ["talent","sub","ability","challenge","encounter","trap","terrain","formula","buff","room","badge","plant","quest","score","hazard","effect","lore"]:
		await show("index",{"kind":kind})
		check(app.find_results().size() > 0, "empty index " + kind)
	for n in range(1,15): await show("c/"+str(n))
	for id in app.entries:
		if checked%30<3: print("Checking ",id)
		await show(id)
		if id=="i/Longsword":
			app.adjust_level(1)
			check(app.page.level==1,"level")
			app.use_gear("Longsword",false)
			check(app.page.id=="compare" and app.tc_level==1,"compare link")
			app.back()
			check(app.page.id=="i/Longsword","history")
	for k in app.nums.gear:
		if app.items.has(k): await show("i/"+k,{"level":app.nums.gear[k].levels.size()-1})
	for ix in app.nums.floors.size(): await show("floors",{"floor":ix})
	for id in ["i/Sungrass.Seed","i/Longsword","i/PotionOfHealing","m/Skeleton"]:
		await show(id,{"sources":true})
	check(app.tc_data("Longsword",3)[0]=="7～40","Longsword")
	check(app.tc_data("RunicBlade",3)[0]=="7～38","RunicBlade")
	print("RESULT ",checked," checks, ",issues," issues")
	quit(1 if issues else 0)
