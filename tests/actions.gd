extends SceneTree
# 在独立的本地数据目录运行此脚本。模拟导航和读档，退出前还原记录。
var app
var issues=0
func _initialize():
	call_deferred("exercise")

func ck(ok,title):
	if not ok:
		issues+=1
		push_error(title)
	else: print("OK ",title)

func settle():
	for i in 5: await process_frame

func exercise():
	var screen=Control.new()
	screen.size=Vector2(390,844)
	root.add_child(screen)
	app=load("res://main.tscn").instantiate()
	screen.add_child(app)
	await settle()
	var old=app.record.duplicate(true)
	app.record={"stars":[],"recent":[],"notes":{}}
	ck(app.body.size.x==354 and app.body.size.y>750,"home layout")
	app.body.get_child(1).pressed.emit()
	await settle()
	ck(app.page.id=="search" and app.search_field.has_focus(),"open search")
	app.search_field.text="长剑"
	app.search_field.text_changed.emit("长剑")
	await settle()
	app.matches_box.get_child(1).pressed.emit()
	await settle()
	ck(app.page.id=="i/Longsword","open weapon")
	app.adjust_level(1)
	await settle()
	app.adjust_level(1)
	await settle()
	app.adjust_level(1)
	await settle()
	ck(app.page.level==3 and app.tc_data("Longsword",app.page.level)[0]=="7～40","upgrade to +3")
	app.toggle_star()
	await settle()
	app.note_editor.text="核对强化后的上限"
	app.note_editor.text_changed.emit()
	app.use_gear("Longsword",false)
	await settle()
	ck(app.page.id=="compare" and app.tc_level==3,"compare link")
	app.back()
	await settle()
	ck(app.note_editor.text=="核对强化后的上限" and app.page.level==3,"note and level")
	app.back()
	await settle()
	ck(app.search_field.text=="长剑" and app.page.id=="search","restore search")
	app.switch_tab("mobs")
	await settle()
	app.go("m/Skeleton")
	await settle()
	app.face_mob("Skeleton")
	await settle()
	ck(app.page.id=="sim" and app.tc_enemy=="Skeleton","simulation")
	app.go("i/MailArmor",{"level":5})
	await settle()
	app.use_gear("MailArmor",true)
	await settle()
	ck(app.tc_sim_level==3 and app.page.requested==5,"simulation supported level")
	app.go("t/topic13-1")
	await settle()
	var guide = app.body.find_children("*","RichTextLabel",false,false)
	ck(guide.size()==1 and guide[0].get_parsed_text().length()>80 and app.art.has("Goo"),"boss guide")
	app.switch_tab("mine")
	await settle()
	ck(app.record.stars==["i/Longsword"],"favorites")
	app.save_data()
	var record=JSON.parse_string(FileAccess.get_file_as_string("user://reader.json"))
	ck(record.notes["i/Longsword"]=="核对强化后的上限" and record.stars.size()==1 and record.recent.size()>=4,"save to disk")
	app.record=old
	app.save_data()
	print("ACTIONS complete, problems ",issues)
	quit(1 if issues else 0)
