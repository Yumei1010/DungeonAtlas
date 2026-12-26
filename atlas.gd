extends Control
# 独立离线图鉴。所有查询只读打包数据，用户记录写入应用私有目录。
const INK = Color("#f0f1f6")
const MUTED = Color("#abb8cd")
const MINT = Color("#82dec9")
const GOLD = Color("#ffd187")
const BG = Color("#0c111b")
const TILE = Color("#182333")
const EDGE = Color("#28384b")
const ACTIVE = Color("#20403e")
const ROOT_URL = "https://github.com/00-Evan/shattered-pixel-dungeon/"
const SHELVES = [
	["武器","Greatsword",["近战武器","投掷武器","专属武器","飞镖"]],
	["护甲","PlateArmor",["护甲"]],
	["药剂","PotionOfHealing",["基础药剂","合剂","魔药","秘药"]],
	["卷轴","ScrollOfUpgrade",["基础卷轴","秘卷"]],
	["法杖","WandOfFrost",["法杖"]],
	["戒指","RingOfHaste",["戒指"]],
	["神器","DriedRose",["神器与相关类"]],
	["种子","Sungrass.Seed",["种子与植物"]],
	["词条","StoneOfEnchantment",["护甲诅咒","武器诅咒","武器附魔","护甲刻印"]],
	["饰品","MimicTooth",["饰品"]],
	["炼金","Bomb",["法术结晶","符石","炸弹"]],
	["其他","Food",["主线与工具","食物","任务物品","遗物","容器","日志","钥匙"]]
]
const REGIONS = ["下水道","监狱","矿洞","矮人城","恶魔大厅"]
const BOSSES = ["Goo","Tengu","DM300","DwarfKing","YogDzewa"]
const TABS = {"home":"首页","items":"物品","mobs":"怪物","guide":"机制","mine":"收藏"}
const TITLES = {"home":"地牢图鉴","items":"物品图鉴","mobs":"怪物图鉴","guide":"机制手册","mine":"我的书架","compare":"装备对比","sim":"护甲试算","floors":"楼层轮换","recipes":"炼金配方","about":"关于图鉴","search":"全局搜索","i":"物品详情","m":"怪物详情","t":"机制详解","c":"章节目录","license":"开源许可"}
# 保持 Noto 字体原始字节，仓库里分成两段。加载完成后由 FontFile 持有。
func load_chinese_font():
	var font=FontFile.new()
	var data=FileAccess.get_file_as_bytes("res://fonts/noto.1.bin")
	data.append_array(FileAccess.get_file_as_bytes("res://fonts/noto.2.bin"))
	font.data=data
	return font

var ui_font=load_chinese_font()
var items = {}
var mobs = {}
var nums = {}
var book = {}
var topics = {}
var tips = {}
var entries = {}
var art = {}
var icons = {}
var textures = {}
var aliases = {}
var record = {"stars":[],"recent":[],"notes":{}}
var history = []
var page = {"id":"home"}
var frame
var scroller
var body
var shell
var nav
var top
var search_field
var matches_box
var note_editor
var save_timer
var safe_y = 0
var safe_b = 0
var pagesize = 24
var last_keyboard = 0

func read_json(path):
	return JSON.parse_string(FileAccess.get_file_as_string("res://data/"+path+".json"))

func norm(s):
	return str(s).to_lower().replace(" ","").replace(".","").replace("-","").replace("·","").replace("_","").replace("　","")

func register(id, key, title, sub, extra, picture):
	var match_name = norm(title+" "+key+" "+aliases.get(key,""))
	entries[id] = {"name":title,"sub":sub,"art":picture,"quick":match_name,"full":norm(sub+" "+extra)}

func prepare():
	nums = read_json("numbers")
	book = read_json("guide")
	tips = read_json("wiki-mobs")
	aliases = read_json("aliases")
	icons = read_json("icons")
	for pair in [["items-art","items/items.png"],["icons","items/icons.png"],["monsters-art",""]]:
		var atlas = read_json(pair[0])
		for k in atlas:
			var p = atlas[k].duplicate()
			var filename = pair[1] if pair[1] else "monsters/"+p.pop_front()
			art[k] = [filename, Rect2(p[0],p[1],p[2],p[3])]
	for it in read_json("items"):
		var k = it.key
		items[k] = it
		var sub = ("T%d  ·  "%it.tier if it.tier else "")+it.group
		var s = it.desc + " " + " ".join(it.recipe)
		for ext in book.more.get(k,[]): s += ext.plain
		for shelf in SHELVES:
			if it.group in shelf[2]: s += shelf[0]
		register("i/"+k,k,it.name,sub,s,k)
	for mob in nums.mobs:
		var k = mob.key
		mobs[k] = mob
		register("m/"+k,k,mob.name,REGIONS[int(mob.floor/5)]+"  ·  第 %d 层起"%mob.floor,mob.loot+tips[k].tip+tips[k].rule,k)
	for t in book.topics:
		var k = t.id
		topics[k] = t
		var ix = int(t.chapter)-1
		var a = BOSSES[int(k.get_slice("-",1))-1] if ix==12 and int(k.get_slice("-",1))<=5 else ""
		register("t/"+k,k,t.name,"第 %02d 章  ·  "%int(t.chapter)+book.chapters[ix].name,t.plain,a)
	if FileAccess.file_exists("user://reader.json"):
		var r = JSON.parse_string(FileAccess.get_file_as_string("user://reader.json"))
		if r is Dictionary and r.get("stars") is Array and r.get("recent") is Array and r.get("notes") is Dictionary:
			record = r

func save_data():
	var f = FileAccess.open("user://reader.json",FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(record))
		f.close()

func wipe(node):
	for ch in node.get_children():
		node.remove_child(ch)
		ch.queue_free()

func shape(bg, border=EDGE, radius=12, px=12, py=10):
	var sb = StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(radius)
	sb.content_margin_left = px
	sb.content_margin_right = px
	sb.content_margin_top = py
	sb.content_margin_bottom = py
	return sb

func flex(node):
	node.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return node

func col(parent, sep=9):
	var n = VBoxContainer.new()
	n.add_theme_constant_override("separation",sep)
	parent.add_child(n)
	return n

func row(parent, sep=8):
	var n = HBoxContainer.new()
	n.add_theme_constant_override("separation",sep)
	parent.add_child(n)
	return n

func grid(parent,n):
	var g = GridContainer.new()
	g.columns=n
	g.add_theme_constant_override("h_separation",8)
	g.add_theme_constant_override("v_separation",8)
	parent.add_child(g)
	return g

func box(parent,bg=TILE):
	var panel = PanelContainer.new()
	panel.add_theme_stylebox_override("panel",shape(bg))
	parent.add_child(panel)
	return col(panel,7)

func lab(parent,txt,size_px=15,colour=INK):
	var l = Label.new()
	l.text = str(txt)
	l.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override("font_size",size_px)
	l.add_theme_color_override("font_color",colour)
	l.add_theme_constant_override("line_spacing",3)
	parent.add_child(l)
	return flex(l)

func heading(txt,parent=body):
	var m = MarginContainer.new()
	parent.add_child(m)
	m.add_theme_constant_override("margin_top",7)
	return lab(m,txt,17,GOLD)

func theme_button(b,on=false):
	b.add_theme_stylebox_override("normal",shape(ACTIVE if on else TILE,Color("#467e76") if on else EDGE,11,7,7))
	b.add_theme_stylebox_override("pressed",shape(Color("#2c5552"),MINT,11,7,7))
	b.add_theme_stylebox_override("hover",shape(Color("#25394b"),Color("#426074"),11,7,7))
	b.add_theme_stylebox_override("focus",StyleBoxEmpty.new())
	b.add_theme_color_override("font_color",MINT if on else INK)
	b.add_theme_color_override("font_hover_color",INK)
	b.add_theme_color_override("font_pressed_color",MINT)
	b.add_theme_font_size_override("font_size",15)
	b.custom_minimum_size.y=45
	b.focus_mode=Control.FOCUS_NONE
	b.clip_text=true
	b.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS
	return flex(b)

func btn(parent,txt,callback,on=false):
	var b = Button.new()
	parent.add_child(b)
	b.text=txt
	b.pressed.connect(callback)
	return theme_button(b,on)

func pick(parent,labels:Array,index:int,callback:Callable):
	var b = OptionButton.new()
	b.fit_to_longest_item=false
	for s in labels: b.add_item(str(s))
	parent.add_child(b)
	theme_button(b)
	b.select(index)
	b.item_selected.connect(callback)
	b.get_popup().add_theme_font_size_override("font_size",16)
	b.get_popup().add_theme_constant_override("v_separation",18)
	return b

func open_src(url):
	if str(url).begins_with(ROOT_URL):
		OS.shell_open(str(url))

func rich(parent,bb):
	var t = RichTextLabel.new()
	t.bbcode_enabled=true
	t.fit_content=true
	t.scroll_active=false
	t.selection_enabled=false
	t.mouse_filter=Control.MOUSE_FILTER_PASS
	for f in ["normal","bold","italics","bold_italics","mono"]:
		t.add_theme_font_override(f+"_font",ui_font)
		t.add_theme_font_size_override(f+"_font_size",16)
	t.add_theme_color_override("default_color",INK)
	t.add_theme_constant_override("line_separation",5)
	t.text=bb
	t.meta_clicked.connect(open_src)
	parent.add_child(t)
	return t

func sprite(parent,key,side=42):
	if not art.has(key):
		var marker = Label.new()
		marker.text = "◇" if key else "§"
		marker.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
		marker.add_theme_font_size_override("font_size",22)
		marker.add_theme_color_override("font_color",GOLD)
		marker.custom_minimum_size=Vector2(side,side)
		parent.add_child(marker)
		return
	if not textures.has(key):
		var a = AtlasTexture.new()
		a.atlas = load("res://images/"+art[key][0])
		a.region = art[key][1]
		a.filter_clip = true
		textures[key] = a
	var v=TextureRect.new()
	v.texture=textures[key]
	v.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	v.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	v.texture_filter=CanvasItem.TEXTURE_FILTER_NEAREST
	v.size_flags_vertical=Control.SIZE_SHRINK_CENTER
	v.custom_minimum_size=Vector2(side,side)
	parent.add_child(v)

func passive(n):
	n.mouse_filter=Control.MOUSE_FILTER_IGNORE
	for x in n.get_children(): passive(x)

func inset(b,px=12,py=8):
	var r=row(b,11)
	r.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	r.offset_left=px
	r.offset_right=-px
	r.offset_top=py
	r.offset_bottom=-py
	return r

func entry(parent,id,detail=""):
	if not entries.has(id): return
	var e=entries[id]
	var b=btn(parent,"",go.bind(id))
	var r=inset(b)
	sprite(r,e.art,36)
	var lines=flex(col(r,1))
	lines.alignment=BoxContainer.ALIGNMENT_CENTER
	var main=lab(lines,e.name,16)
	main.max_lines_visible=2
	main.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS
	var sub=lab(lines,detail if detail else e.sub,12,MUTED)
	sub.max_lines_visible=1
	sub.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS
	if id in record.stars:
		var star=Label.new()
		star.text="★"
		star.add_theme_color_override("font_color",GOLD)
		r.add_child(star)
	b.custom_minimum_size.y=92 if id.begins_with("t/") and e.name.length()>14 else 67
	passive(r)

func stats(parent,pairs):
	var rows=grid(parent,2)
	for p in pairs:
		if p[1]==null or str(p[1])=="—": continue
		var c=flex(col(rows,0))
		lab(c,p[0],12,MUTED)
		lab(c,p[1],17,INK)

func _ready():
	ui_font.fallbacks=[preload("res://fonts/symbols.ttf")]
	theme=Theme.new()
	theme.default_font=ui_font
	theme.default_font_size=15
	get_tree().quit_on_go_back=false
	prepare()
	save_timer = Timer.new()
	save_timer.one_shot=true
	save_timer.wait_time=0.4
	save_timer.timeout.connect(save_data)
	add_child(save_timer)
	frame=MarginContainer.new()
	add_child(frame)
	frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	frame.add_theme_constant_override("margin_left",14)
	frame.add_theme_constant_override("margin_right",14)
	shell=col(frame,8)
	top=row(shell,6)
	scroller=ScrollContainer.new()
	shell.add_child(scroller)
	scroller.size_flags_vertical=Control.SIZE_EXPAND_FILL
	scroller.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
	scroller.scroll_deadzone=8
	scroller.get_v_scroll_bar().custom_minimum_size.x=3
	body=flex(col(scroller,9))
	nav=row(shell,4)
	resized.connect(safe_layout)
	safe_layout()
	repaint()

func safe_layout():
	if OS.get_name()=="Android":
		var a=DisplayServer.get_display_safe_area()
		var screen=DisplayServer.screen_get_size()
		var factor=size.y/maxf(1,screen.y)
		safe_y=int(a.position.y*factor)
		safe_b=int(maxi(0,screen.y-a.end.y)*factor)
	frame.add_theme_constant_override("margin_top",safe_y+7)
	frame.add_theme_constant_override("margin_bottom",maxi(last_keyboard,safe_b)+9)

func _process(_delta):
	if OS.get_name()=="Android" and is_instance_valid(nav):
		var k = roundi(DisplayServer.virtual_keyboard_get_height()*size.y/maxf(1,DisplayServer.screen_get_size().y))
		if k != last_keyboard:
			last_keyboard=k
			nav.visible=k<=0
			safe_layout()
			if k>0 and is_instance_valid(note_editor) and note_editor.has_focus(): scroller.ensure_control_visible.call_deferred(note_editor)

func _notification(what):
	if what==NOTIFICATION_WM_GO_BACK_REQUEST: back()
	if what==NOTIFICATION_APPLICATION_PAUSED or what==NOTIFICATION_WM_CLOSE_REQUEST:
		if is_instance_valid(save_timer): save_data()

func _unhandled_key_input(event):
	if event.is_action_pressed("ui_cancel"): back()

func go(id,params={}):
	if page.id==id and params.is_empty(): return
	page.scroll=scroller.scroll_vertical
	history.append(page)
	if history.size()>40: history.pop_front()
	page={"id":id}
	page.merge(params)
	if entries.has(id):
		record.recent.erase(id)
		record.recent.push_front(id)
		if record.recent.size()>40: record.recent.pop_back()
		save_data()
	repaint()

func switch_tab(id):
	history=[] if id=="home" else [{"id":"home"}]
	page={"id":id}
	repaint()

func back():
	if last_keyboard>0:
		DisplayServer.virtual_keyboard_hide()
		get_viewport().gui_release_focus()
	elif history.size()>0:
		page=history.pop_back()
		repaint()
	elif page.id!="home": switch_tab("home")
	else:
		save_data()
		get_tree().quit()

func change(k,value):
	page[k]=value
	page.scroll=0
	repaint()

func small_button(parent,txt,action,active=false,w=54):
	var b=btn(parent,txt,action,active)
	b.size_flags_horizontal=Control.SIZE_SHRINK_CENTER
	b.custom_minimum_size.x=w
	b.add_theme_font_size_override("font_size",14)
	return b

var draw_index=0
func repaint():
	if is_instance_valid(note_editor):
		save_data()
		note_editor=null
	if get_viewport().gui_get_focus_owner(): get_viewport().gui_release_focus()
	if OS.get_name()=="Android": DisplayServer.virtual_keyboard_hide()
	search_field=null
	draw_index+=1
	var rev=draw_index
	for n in [top,body,nav]: wipe(n)
	var id=page.id
	var mode=id.get_slice("/",0)
	var arg=id.get_slice("/",1)
	if mode!="home": small_button(top,"‹ 返回",back,false,62)
	else: sprite(top,"Amulet",32)
	var title=lab(top,TITLES[mode],20 if mode=="home" else 17)
	title.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	if entries.has(id):
		var liked=id in record.stars
		small_button(top,"★ 已藏" if liked else "☆ 收藏",toggle_star,liked,74)
	elif mode=="home": small_button(top,"关于",go.bind("about"))
	if mode not in ["home","search","recipes"]: small_button(top,"搜索",go.bind("search"))
	var current={"i":"items","m":"mobs","t":"guide","c":"guide"}.get(mode,mode)
	for k in TABS: btn(nav,TABS[k],switch_tab.bind(k),k==current)
	scroller.scroll_vertical=0
	match mode:
		"home": home_page()
		"search","items","recipes","mobs": listing(mode)
		"i": item_page(items[arg])
		"m": mob_page(mobs[arg])
		"t": topic_page(topics[arg])
		"c": chapter_page(int(arg))
		"guide": guide_page()
		"mine": mine_page()
		"compare": compare_page()
		"sim": sim_page()
		"floors": floors_page()
		"about": about_page()
		"license": license_page(arg)
	if entries.has(id): notes_page(id)
	lab(body,"",6)
	await get_tree().process_frame
	await get_tree().process_frame
	if rev!=draw_index: return
	scroller.scroll_vertical=page.get("scroll",0)
	if mode=="search" and page.get("query","")=="" and is_instance_valid(search_field):
		search_field.grab_focus()
		if OS.get_name()=="Android": search_field.edit()

func toggle_star():
	if page.id in record.stars: record.stars.erase(page.id)
	else: record.stars.push_front(page.id)
	save_data()
	page.scroll=scroller.scroll_vertical
	repaint()

func home_page():
	var hero=PanelContainer.new()
	hero.clip_contents=true
	hero.custom_minimum_size.y=119
	hero.add_theme_stylebox_override("panel",StyleBoxEmpty.new())
	body.add_child(hero)
	var cover=TextureRect.new()
	cover.texture=preload("res://images/library.webp")
	cover.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	cover.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_COVERED
	hero.add_child(cover)
	var dim=GradientTexture2D.new()
	var grad=Gradient.new()
	grad.colors=PackedColorArray([Color(0.05,0.085,0.14,0.96), Color(0.05,0.085,0.14,0)])
	grad.offsets=PackedFloat32Array([0.0,0.80])
	dim.gradient=grad
	dim.fill_to=Vector2(1,0)
	var shade=TextureRect.new()
	shade.texture=dim
	shade.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	hero.add_child(shade)
	var m=MarginContainer.new()
	m.add_theme_constant_override("margin_left",14)
	hero.add_child(m)
	var cap=col(m,4)
	cap.alignment=BoxContainer.ALIGNMENT_CENTER
	lab(cap,"破碎的像素地牢",21)
	lab(cap,"v4.0.4   /   离线手册",13,GOLD)
	var s=btn(body,"    搜索物品、怪物、机制或类名…",go.bind("search"))
	s.alignment=HORIZONTAL_ALIGNMENT_LEFT
	s.add_theme_color_override("font_color",MUTED)
	heading("物品分类   ·   344 项")
	var tiles=grid(body,4)
	for i in SHELVES.size():
		var shelf=SHELVES[i]
		var b=btn(tiles,"",go.bind("items",{"shelf":i+1}))
		b.custom_minimum_size.y=76
		var wrapper=col(b,1)
		wrapper.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		wrapper.alignment=BoxContainer.ALIGNMENT_CENTER
		var center=CenterContainer.new()
		wrapper.add_child(center)
		sprite(center,shelf[1],32 if not icons.has(shelf[1]) else 26)
		lab(wrapper,shelf[0],14).horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
		passive(wrapper)
	heading("改版工具")
	var tools=grid(body,2)
	for k in ["compare","sim","floors","recipes"]:
		btn(tools,TITLES[k],go.bind(k),true)
	heading("上次读到" if record.recent else "从这里开始")
	var recent=record.recent.slice(0,3) if record.recent else ["t/topic2-5","i/Longsword","m/Skeleton"]
	for id in recent: entry(body,id)
	btn(body,"资料来源与开源许可",go.bind("about"))

func listing(mode):
	var field=LineEdit.new()
	search_field=field
	field.text=page.get("query","")
	field.placeholder_text={"items":"搜物品名、用途或类名","mobs":"搜怪物、掉落或首领","recipes":"查产物或材料","search":"例如 伏击、血瓶、Longsword"}[mode]
	field.clear_button_enabled=true
	field.virtual_keyboard_enabled=true
	field.virtual_keyboard_type=LineEdit.KEYBOARD_TYPE_DEFAULT
	field.custom_minimum_size.y=48
	field.add_theme_font_size_override("font_size",16)
	field.add_theme_stylebox_override("normal",shape(TILE))
	field.add_theme_stylebox_override("focus",shape(TILE,MINT))
	field.add_theme_color_override("font_placeholder_color",MUTED)
	body.add_child(field)
	field.text_submitted.connect(func(_s): field.release_focus(); DisplayServer.virtual_keyboard_hide())
	if mode=="items":
		var filters=row(body)
		var cats=["全部分类"]
		for shelf in SHELVES: cats.append(shelf[0])
		pick(filters,cats,page.get("shelf",0),func(i): change("shelf",i))
		pick(filters,["全部阶级","T1","T2","T3","T4","T5"],page.get("tier",0),func(i): change("tier",i))
	elif mode=="mobs":
		var filters=row(body)
		pick(filters,["全部区域"]+REGIONS,page.get("region",0),func(i): change("region",i))
		btn(filters,"按楼层查",go.bind("floors"))
	elif mode=="recipes":
		btn(body,"更多炼金规则与转化  ›",go.bind("c/6"))
	matches_box=col(body,7)
	field.text_changed.connect(query_changed)
	show_results()

func query_changed(s):
	page.query=s
	page.scroll=0
	page.limit=pagesize
	scroller.scroll_vertical=0
	show_results()

func find_results():
	var mode=page.id
	var q=norm(page.get("query",""))
	var shelf=page.get("shelf",0)
	var tier=page.get("tier",0)
	var region=page.get("region",0)
	var first=[]
	var second=[]
	var third=[]
	for id in entries:
		var e=entries[id]
		var key=id.get_slice("/",1)
		if mode=="items":
			if not id.begins_with("i/"): continue
			var it=items[key]
			if shelf and it.group not in SHELVES[shelf-1][2]: continue
			if tier and it.tier!=tier: continue
		elif mode=="mobs":
			if id.begins_with("m/"):
				if region and int(mobs[key].floor/5)!=region-1: continue
			elif e.art in BOSSES:
				if region and e.art!=BOSSES[region-1]: continue
			else: continue
		if not q or q==norm(e.name) or q==norm(key): first.append(id)
		elif q in e.quick: second.append(id)
		elif q in e.full: third.append(id)
	return first+second+third

func more_rows():
	var old=scroller.scroll_vertical
	page.limit=page.get("limit",pagesize)+pagesize
	show_results()
	await get_tree().process_frame
	scroller.scroll_vertical=old

func show_results():
	wipe(matches_box)
	var q=norm(page.get("query",""))
	if page.id=="recipes":
		var chosen=[]
		for r in nums.recipes:
			if not q or q in norm(r.name+r.key+r.materials+aliases.get(r.key,"")): chosen.append(r)
		lab(matches_box,"固定配方  ·  %d 条"%chosen.size(),14,MUTED)
		for r in chosen: recipe(matches_box,r)
		if not chosen: lab(matches_box,"没有匹配的固定配方，可以查上方的转化规则。")
		return
	if page.id=="search" and q=="":
		lab(matches_box,"常查内容",14,MUTED)
		for id in ["i/PotionOfHealing","i/ScrollOfUpgrade","t/topic2-5","m/Skeleton","i/RunicBlade"]: entry(matches_box,id)
		return
	var ids=find_results()
	lab(matches_box,"找到 %d 项"%ids.size(),14,MUTED)
	if not ids: lab(matches_box,"试试更短的关键词，或清除筛选条件。",15)
	var limit=page.get("limit",pagesize)
	for id in ids.slice(0,limit): entry(matches_box,id)
	if ids.size()>limit: btn(matches_box,"继续显示  ·  还有 %d 项"%(ids.size()-limit),more_rows)

func recipe(parent,r):
	var card=box(parent)
	var bar=row(card)
	sprite(bar,r.key,31)
	lab(bar,r.name+" ×%d"%r.count,16,GOLD)
	small_button(bar,"详情",go.bind("i/"+r.key))
	lab(card,r.materials,15)
	lab(card,"炼金能量  %s"%str(r.cost),13,MINT)

func floors_page():
	var ix=page.get("floor",0)
	var labels=[]
	for x in nums.floors: labels.append(x.region+"    ·    第 %d 层"%x.floor)
	pick(body,labels,ix,func(i): change("floor",i))
	var floor_data=nums.floors[ix]
	var n=0
	for p in floor_data.list: n+=p[1]
	heading("标准轮换  ·  每轮 %d 个名额"%n)
	for p in floor_data.list: entry(body,"m/"+p[0],"每轮 ×%d"%p[1])
	lab(body,"轮换表还会尝试加入稀有怪物和替换变体，再随机打乱。实际刷新数量随楼层与房间变化。",14,MUTED)
	heading("区域首领")
	entry(body,"t/topic13-%d"%(int(floor_data.floor/5)+1))
	entry(body,"t/topic12-2")

func identity(id):
	var e=entries[id]
	var panel=box(body)
	var header=row(panel,15)
	sprite(header,e.art,56)
	var right=flex(col(header,2))
	lab(right,e.sub,13,MINT)
	lab(right,e.name,20)
	if not id.begins_with("t/"): lab(right,id.get_slice("/",1),13,MUTED)
	return panel

func related(arr):
	var usable=[]
	for k in arr:
		if items.has(k) and ("i/"+k)!=page.id and not usable.has(k): usable.append(k)
	if usable:
		heading("关联物品  ·  %d"%usable.size())
		var limit=page.get("refs",5)
		for k in usable.slice(0,limit): entry(body,"i/"+k)
		if usable.size()>limit: btn(body,"展开全部关联",expand.bind("refs",usable.size()))

func expand(k,value):
	page[k]=value
	page.scroll=scroller.scroll_vertical
	repaint()

func sources(links):
	if not page.get("sources",false):
		btn(body,"查看源码位置  ·  外部链接",expand.bind("sources",true))
		return
	heading("源码定位")
	lab(body,"点选后使用外部浏览器访问 GitHub，需联网。",13,MUTED)
	for p in links:
		if p[1] and str(p[1]).begins_with(ROOT_URL):
			btn(body,p[0]+"    ↗",open_src.bind(p[1]))

func item_page(v):
	var k=v.key
	var first=identity("i/"+k)
	lab(first,v.desc,15)
	if icons.has(k): lab(first,"外观随对局变化，图中为原版识别符号。",12,MUTED)
	if nums.gear.has(k): gear_panel(k,v.group=="护甲")
	var summary_box=box(body)
	stats(summary_box,[["单件价值",v.v],["分解能量",v.e]])
	if v.v=="条件" or v.e=="条件": lab(summary_box,"数值会随物品状态变化。",13,MUTED)
	if v.w:
		lab(summary_box,v.cat+"初始牌数    "+v.w,14,MINT)
		btn(summary_box,"查看牌组与权重",go.bind("t/topic5-3"))
	if not summary_box.get_child(0).get_child_count() and summary_box.get_child_count()==1:
		summary_box.get_parent().hide()
	var links=[["类定义",v.src]]+v.methods+[["初始牌组",v.deck],["物品价值",v.vl],["分解能量",v.el]]
	var count=0
	var refs=[]
	for r in nums.recipes:
		if r.key==k or v.name+" ×" in r.materials:
			if count==0: heading("关联配方")
			count+=1
			recipe(body,r)
			links.append(["配方 %d"%count,r.src])
			for material in r.materials.split(" + "):
				for idx in items:
					if items[idx].name==material.get_slice(" ×",0): refs.append(idx)
	for art_part in book.more.get(k,[]):
		var card=box(body)
		lab(card,art_part.label,15,GOLD)
		rich(card,art_part.html)
		btn(card,"阅读相关章节  ›",go.bind("t/"+art_part.topic))
		refs.append_array(art_part.refs)
	related(refs)
	sources(links)

func gear_panel(k,is_armor):
	var g=nums.gear[k]
	var bow=k=="SpiritBow"
	var start=1 if bow else 0
	var value=page.get("level",start)
	var pane=box(body)
	var bar=row(pane)
	var caption=lab(bar,"英雄等级" if bow else "强化等级",15,MUTED)
	caption.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	var less=small_button(bar,"−",adjust_level.bind(-1),false,44)
	less.disabled=value==start
	var lv=lab(bar,("Lv. " if bow else "+")+str(value),17,GOLD)
	lv.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	lv.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	var plus=small_button(bar,"＋",adjust_level.bind(1),false,44)
	plus.disabled=value==g.levels.size()-1
	var level_bar=HSlider.new()
	level_bar.min_value=start
	level_bar.max_value=g.levels.size()-1
	level_bar.step=1
	level_bar.value=value
	level_bar.custom_minimum_size.y=33
	level_bar.scrollable=false
	pane.add_child(level_bar)
	var details=col(pane)
	gear_data(details,k,is_armor,value)
	level_bar.value_changed.connect(func(x):
		page.level=int(x)
		lv.text=("Lv. " if bow else "+")+str(int(x))
		less.disabled=int(x)==start
		plus.disabled=int(x)==g.levels.size()-1
		gear_data(details,k,is_armor,int(x)))
	if not bow:
		btn(pane,"用这件护甲试算" if is_armor else "与其他武器对比",use_gear.bind(k,is_armor),true)

func adjust_level(delta):
	var k=page.id.get_slice("/",1)
	expand("level",clampi(page.get("level",1 if k=="SpiritBow" else 0)+delta,1 if k=="SpiritBow" else 0,nums.gear[k].levels.size()-1))

func use_gear(k,armor):
	if armor:
		tc_armor=k
		tc_sim_level=page.get("level",0)
		var previous=tc_sim_level
		if tc_sim_level not in [0,1,3,6,10,15]:
			for n in [0,1,3,6,10,15]:
				if n<=previous: tc_sim_level=n
			go("sim",{"requested":previous,"selected":tc_sim_level})
		else: go("sim")
	else:
		tc_left=k
		if tc_left==tc_right: tc_right="Longsword" if k!="Longsword" else "RunicBlade"
		tc_level=page.get("level",0)
		go("compare")

func gear_data(parent,k,is_armor,level):
	wipe(parent)
	var g=nums.gear[k]
	var d=g.levels[level]
	var pairs=[["减伤" if is_armor else "伤害",tc_range(d[0],d[1])],["区间中点",tc_num((d[0]+d[1])*0.5)],["力量需求",d[2]]]
	if d[3]!=null: pairs.append(["伏击伤害",tc_range(d[3],d[1])])
	if g.block: pairs.append(["武器格挡",tc_range(g.block[level][0],g.block[level][1])])
	if g.acc!=null: pairs.append(["命中倍率","×"+str(g.acc)])
	pairs.append_array([["攻击耗时",g.delay],["触及格数",g.reach],["基础耐久",g.uses],["武技",g.skill]])
	stats(parent,pairs)
	lab(parent,"按基础属性计算，未计倾向、额外力量和戒指加成。"+(g.note if g.note else ""),13,MUTED)

func face_mob(k):
	tc_enemy=k
	go("sim")

func mob_page(v):
	var k=v.key
	var card=identity("m/"+k)
	stats(card,[["生命",v.hp],["普通伤害","召唤" if v.min==null else tc_range(v.min,v.max)],["基础减伤",tc_range(v.drMin,v.drMax)],["经验",v.xp],["命中",v.atk],["闪避",v.def]])
	heading("关键机制")
	lab(body,tips[k].rule,16)
	var advice=box(body,Color("#183131"))
	lab(advice,"实战建议",14,MINT)
	lab(advice,tips[k].tip,16)
	if v.min!=null: btn(body,"试算这只怪物的普通攻击",face_mob.bind(k),true)
	heading("掉落与经验")
	lab(body,v.loot,16)
	if "n" in v.loot:
		lab(body,"n 为本局此类限定掉落的已生成次数。"+("g 为蝇群分裂代数，原始群为 0。" if k=="Swarm" else ""),13,MUTED)
	lab(body,"英雄等级 ≤ %d 可获得普通经验，≤ %d 可进入普通掉落判定。"%[v.cap,v.dropCap],14,MUTED)
	heading("常规出没楼层")
	var g=grid(body,3)
	for i in nums.floors.size():
		var f=nums.floors[i]
		for p in f.list:
			if p[0]==k: btn(g,"第 %d 层"%f.floor,go.bind("floors",{"floor":i}))
	entry(body,"t/topic12-4")
	sources([["基础数据",v.src],["掉落规则",v.dropSrc]])

func guide_page():
	lab(body,"14 章  /  74 节     ·     支持搜索正文",14,MUTED)
	for i in book.chapters.size():
		var s=book.chapters[i].name
		var b=btn(body,"  %02d    "%(i+1)+s,go.bind("c/"+str(i+1)))
		b.alignment=HORIZONTAL_ALIGNMENT_LEFT
		b.custom_minimum_size.y=54

func chapter_page(n):
	lab(body,"第 %02d 章"%n,14,GOLD)
	var ch=book.chapters[n-1]
	lab(body,ch.name,22)
	if ch.intro: rich(body,ch.intro)
	for t in book.topics:
		if t.chapter==n: entry(body,"t/"+t.id)

func topic_page(t):
	identity("t/"+t.id)
	rich(body,t.html)
	var buttons=row(body)
	btn(buttons,"本章目录",go.bind("c/%d"%t.chapter))
	var next=topics.keys().find(t.id)+1
	if next<topics.size(): btn(buttons,"下一节  ›",go.bind("t/"+topics.keys()[next]),true)
	related(t.refs)

func notes_page(id):
	heading("我的笔记")
	note_editor=TextEdit.new()
	note_editor.wrap_mode=TextEdit.LINE_WRAPPING_BOUNDARY
	note_editor.placeholder_text="记录想法，自动保存在这台设备上"
	note_editor.text=record.notes.get(id,"")
	note_editor.custom_minimum_size.y=125
	note_editor.add_theme_stylebox_override("normal",shape(TILE))
	note_editor.add_theme_stylebox_override("focus",shape(TILE,MINT))
	var editor=note_editor
	editor.text_changed.connect(func():
		if editor.text.strip_edges()=="": record.notes.erase(id)
		else: record.notes[id]=editor.text
		save_timer.start())
	body.add_child(editor)

func mine_page():
	var mode=page.get("mode",0)
	var bar=row(body)
	var names=["收藏","最近","笔记"]
	for i in names.size(): btn(bar,names[i],change.bind("mode",i),mode==i)
	var ids=[record.stars,record.recent,record.notes.keys()][mode]
	lab(body,"本机记录  ·  %d 项"%ids.size(),14,MUTED)
	if ids.is_empty():
		lab(box(body),"在物品、怪物或机制详情页点右上角的「收藏」，或在文末记下你的改版想法。",15)
	for id in ids: entry(body,id,record.notes.get(id,"").replace("\n"," ") if mode==2 else "")

func about_page():
	var c=box(body)
	lab(c,"地牢图鉴  1.0.0",21,GOLD)
	lab(c,"《破碎的像素地牢》非官方离线中文手册。资料基准为 v4.0.4，提交 2c0f83b57a24。")
	lab(c,"原作 Evan Debenham 与贡献者，基于 Oleg Dolya（Watabou）的 Pixel Dungeon。原版静态图集用于条目辨识。",14,MUTED)
	lab(body,"图鉴收录 344 个条目。234 个使用原版常态图，60 个随机外观条目使用识别符号，其他条目用文字说明。另有 24 种常规怪物和 5 位首领的静态插图。")
	lab(body,"数据、攻略和计算均在本机读取。文内源码链接将交给外部浏览器打开。收藏、最近记录和笔记保存在应用私有目录，卸载会清除记录。",14,MUTED)
	btn(body,"访问原作 v4.0.4  ·  需联网",open_src.bind(ROOT_URL+"releases/tag/v4.0.4"))
	heading("开源许可与署名")
	for id in ["items","monsters","shattered","OFL","dejavu","godot"]:
		var labels={"items":"物品图集与出处","monsters":"怪物图集与出处","shattered":"图鉴与上游项目  ·  GPL v3","OFL":"Noto Sans CJK SC  ·  OFL","dejavu":"DejaVu Sans  ·  字形补充","godot":"Godot Engine  ·  MIT"}
		btn(body,labels[id],go.bind("license/"+id))

func license_page(k):
	var content=Engine.get_license_text() if k=="godot" else FileAccess.get_file_as_string("res://licenses/"+k+".txt")
	for block in content.split("\n\n",false): lab(body,block,13,MUTED)

# 两个工具的选择分别保留，阅读条目后返回时沿用。
var tc_left = "Longsword"
var tc_right = "RunicBlade"
var tc_level = 3
var tc_enemy = "Skeleton"
var tc_armor = "MailArmor"
var tc_sim_level = 3

func tc_label(key):
	if key == "TippedDart":
		return "涂药飞镖"
	return str(items.get(key, mobs.get(key, {})).get("name", key))

func tc_num(value):
	if value == null:
		return "—"
	if value is int or value is float:
		return ("%.4f" % float(value)).rstrip("0").rstrip(".")
	return str(value)

func tc_range(lo, hi):
	if lo == null or hi == null:
		return "—"
	return tc_num(lo) + "～" + tc_num(hi)

func tc_pick(parent, title, keys, chosen, slot, tint):
	var bar = row(parent)
	var caption = lab(bar, title, 14, tint)
	caption.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	caption.custom_minimum_size.x = 70
	caption.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var labels = []
	for key in keys:
		if key is int:
			labels.append("+" + str(key))
		elif key == "TippedDart":
			labels.append("涂药飞镖（通用）")
		elif items.has(key):
			var tier = items[key].get("tier", null)
			var prefix = "" if tier == null or str(tier) == "" else tc_num(tier) + " 阶 · "
			labels.append(prefix + tc_label(key))
		else:
			labels.append(tc_label(key))
	pick(bar, labels, maxi(0, keys.find(chosen)), tc_change.bind(keys, slot))

func tc_change(index, keys, slot):
	page.erase("requested")
	if index < 0 or index >= keys.size():
		return
	var value = keys[index]
	match slot:
		"left": tc_left = value
		"right": tc_right = value
		"level": tc_level = int(value)
		"enemy": tc_enemy = value
		"armor": tc_armor = value
		"sim_level": tc_sim_level = int(value)
	repaint()

func tc_columns(parent, title, first, second, accent = false):
	var bar = row(parent)
	var colors = [INK, GOLD, MINT] if accent else [MUTED, INK, INK]
	var parts = [title, first, second]
	for i in range(3):
		var cell = lab(bar, tc_num(parts[i]), 15 if accent else 14, colors[i])
		cell.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		cell.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		cell.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT if i == 0 else HORIZONTAL_ALIGNMENT_CENTER

func tc_data(key, upgrade):
	var gear = nums.gear[key]
	var vals = gear.levels[upgrade]
	var delay = gear.get("delay")
	var mean = null
	var rate = null
	if vals[0] != null and vals[1] != null:
		mean = (vals[0] + vals[1]) / 2.0
	if delay != null and delay > 0:
		rate = 1.0 / delay
	var block = gear.get("block")
	var guard = "—"
	if block is Array and upgrade < block.size() and block[upgrade] is Array:
		guard = tc_range(block[upgrade][0], block[upgrade][1])
	var surprise = vals[3] if vals[3] != null else vals[0]
	if key == "Flail":
		surprise = "无伏击"
	var acc = gear.get("acc")
	return [
		tc_range(vals[0], vals[1]), mean, vals[2],
		"×" + tc_num(acc) if acc != null else null,
		delay, rate, gear.get("reach"), surprise, guard, gear.get("skill"), gear.get("uses")
	]

func compare_page():
	var choices = []
	for tier in range(1, 6):
		for key in nums.gear:
			if key == "SpiritBow" or not items.has(key):
				continue
			var item = items[key]
			if item.get("group") == "护甲" or int(item.get("tier", 0)) != tier:
				continue
			if nums.gear[key].get("levels", []).size() >= 21:
				choices.append(key)
	if nums.gear.has("TippedDart") and not choices.has("TippedDart"):
		choices.append("TippedDart")
	if not choices.has(tc_left):
		tc_left = "Longsword"
	if not choices.has(tc_right):
		tc_right = "RunicBlade"
	tc_level = clampi(tc_level, 0, 20)
	var controls = box(body)
	tc_pick(controls, "武器一", choices, tc_left, "left", GOLD)
	tc_pick(controls, "武器二", choices, tc_right, "right", MINT)
	tc_pick(controls, "强化等级", range(21), tc_level, "level", MUTED)
	var data_a = tc_data(tc_left, tc_level)
	var data_b = tc_data(tc_right, tc_level)
	var panel = box(body)
	tc_columns(panel, "+" + str(tc_level), tc_label(tc_left), tc_label(tc_right), true)
	panel.add_child(HSeparator.new())
	var titles = ["基础伤害", "区间均值", "力量需求", "命中倍率", "回合／击", "攻击／回合", "触及格数", "伏击下限", "武器格挡", "武技", "基础耐久"]
	for i in range(titles.size()):
		if i > 5 and data_a[i] == null and data_b[i] == null:
			continue
		tc_columns(panel, titles[i], data_a[i], data_b[i])
	var details = "按相同有效等级比较，未计力量盈余、超重、附魔、倾向及额外特效。破折号表示该项不适用或数据缺失。"
	var pair = [tc_left, tc_right]
	if "Dart" in pair or "TippedDart" in pair:
		details += " 飞镖按无弩时的有效伤害加成计算，涂药效果另算。"
	if "Crossbow" in pair or "MagesStaff" in pair:
		details += " 十字弩和法师魔杖只列近战伤害。"
	if "Shuriken" in pair:
		details += " 手里剑的瞬投另有冷却。"
	lab(body, details, 13, MUTED)
	lab(body, "各强化等级的伤害上限", 17, GOLD)
	var growth = box(body)
	tc_columns(growth, "等级", tc_label(tc_left), tc_label(tc_right), true)
	for level in range(21):
		if level in [0, 1, 3, 5, 6, 10, 15, 20] or level == tc_level:
			tc_columns(growth, "+" + str(level), nums.gear[tc_left].levels[level][1], nums.gear[tc_right].levels[level][1], level == tc_level)
	lab(body, "查看装备", 17, GOLD)
	if items.has(tc_left):
		entry(body, "i/" + tc_left)
	if tc_right != tc_left and items.has(tc_right):
		entry(body, "i/" + tc_right)
	if "TippedDart" in pair and "Dart" not in pair and items.has("Dart"):
		entry(body, "i/Dart")
	if items.has("SpiritBow"):
		lab(body, "灵能弓按英雄等级成长，可在详情中单独查询。", 13, MUTED)
		entry(body, "i/SpiritBow")

func tc_pct(value):
	return "—" if value == null else tc_num(value) + "%"

func tc_meter(parent, title, value, tint):
	var line_box = row(parent)
	var caption = lab(line_box, title, 14, INK)
	caption.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var number = lab(line_box, tc_pct(value), 15, tint)
	number.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	number.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	if value == null:
		return
	var gauge = ProgressBar.new()
	gauge.show_percentage = false
	gauge.step = 0.0001
	gauge.value = clampf(value, 0.0, 100.0)
	gauge.custom_minimum_size.y = 6
	for part in ["background", "fill"]:
		var style = StyleBoxFlat.new()
		style.bg_color = Color(MUTED, 0.2) if part == "background" else tint
		style.set_corner_radius_all(3)
		gauge.add_theme_stylebox_override(part, style)
	parent.add_child(gauge)

func sim_page():
	if page.has("requested") and tc_sim_level==page.selected:
		lab(body,"试算仅收录 6 个强化档位。已从 +%d 切到相邻的 +%d，可在下方切换。"%[page.requested,tc_sim_level],14,GOLD)
	var enemies = []
	var armors = []
	var levels = []
	for rec in nums.sim:
		if mobs.has(rec[0]) and not enemies.has(rec[0]):
			enemies.append(rec[0])
		if items.has(rec[1]) and nums.gear.has(rec[1]) and not armors.has(rec[1]):
			armors.append(rec[1])
		if not levels.has(int(rec[2])):
			levels.append(int(rec[2]))
	if enemies.is_empty() or armors.is_empty() or levels.is_empty():
		lab(body, "本地试算表暂无可用记录。", 15, MUTED)
		return
	if not enemies.has(tc_enemy):
		tc_enemy = "Skeleton" if enemies.has("Skeleton") else enemies[0]
	if not armors.has(tc_armor):
		tc_armor = "MailArmor" if armors.has("MailArmor") else armors[0]
	levels.sort()
	if not levels.has(tc_sim_level):
		tc_sim_level = levels[0]
	var controls = box(body)
	tc_pick(controls, "攻击方", enemies, tc_enemy, "enemy", GOLD)
	tc_pick(controls, "护甲", armors, tc_armor, "armor", MINT)
	tc_pick(controls, "强化等级", levels, tc_sim_level, "sim_level", MUTED)
	var results = {}
	for rec in nums.sim:
		if rec[0] == tc_enemy and rec[1] == tc_armor:
			results[int(rec[2])] = rec
	if not results.has(tc_sim_level):
		lab(body, "当前组合缺少预计算结果，请改选其他等级。", 14, MUTED)
		return
	var chosen = results[tc_sim_level]
	var target = mobs[tc_enemy]
	var gear = nums.gear[tc_armor].levels[tc_sim_level]
	var panel = box(body)
	lab(panel, "普通物理攻击命中后 · 平均扣血", 14, MUTED)
	lab(panel, tc_num(chosen[4]) + " 点", 28, INK)
	tc_meter(panel, "完全抵消", chosen[3], MINT)
	tc_meter(panel, "至少扣 10 点生命", chosen[5], GOLD)
	panel.add_child(HSeparator.new())
	tc_columns(panel, "伤害区间", "减伤区间", "力量需求")
	tc_columns(panel, tc_range(target.get("min"), target.get("max")), tc_range(gear[0], gear[1]), gear[2], true)
	lab(body, "按攻击已命中、力量达标计算。伤害与护甲减伤分别取样，已计入完全抵消的情况。未计闪避、武器格挡、技能、护盾和特殊攻击。", 13, MUTED)
	if tc_enemy == "Skeleton":
		lab(body, "骷髅死亡时的骨片爆炸另算，会独立掷两次减伤。", 13, GOLD)
	lab(body, "继续强化能减少多少扣血", 17, GOLD)
	var growth = box(body)
	tc_columns(growth, "等级", "平均扣血", "完全抵消", true)
	for level in levels:
		if results.has(level):
			var result = results[level]
			tc_columns(growth, "+" + str(level), result[4], tc_pct(result[3]), level == tc_sim_level)
	entry(body, "m/" + tc_enemy)
	entry(body, "i/" + tc_armor)

