"""Rebuild the v4.0.4 reference cards from a checkout at 2c0f83b57a24.

python3 tools/build_world.py path/to/shattered-pixel-dungeon/core/src/main
Text notes describe the pinned implementation. Recheck them before updating.
"""
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
if len(sys.argv) != 2:
    sys.exit(__doc__)
MAIN = Path(sys.argv[1])
JAVA = MAIN / "java/com/shatteredpixel/shatteredpixeldungeon"
INDEX = {v["key"]: v for v in json.loads((DATA / "items.json").read_text(encoding="utf-8"))}
ITEMS = {k: v["name"] for k, v in INDEX.items()}
ART = set().union(*(json.loads((DATA / (f + ".json")).read_text(encoding="utf-8"))
                    for f in ("items-art", "monsters-art", "icons")))
LEVELS = dict(line.split("=", 1) for line in
              (MAIN / "assets/messages/levels/levels_zh.properties").read_text(encoding="utf-8").splitlines()
              if line.startswith("levels.") and "=" in line)


def read(path):
    return (JAVA / path).read_text(encoding="utf-8")


def source(path, anchor):
    text = read(path)
    return f"{path}#L{text.count(chr(10), 0, text.index(anchor)) + 1}"


def regions():
    """Collect relative weights separately for depth 1 and the rest of the sewers."""
    pools = defaultdict(list)
    for area, title in [("Sewer", "下水道 2～4 层"), ("Prison", "监狱"), ("Caves", "矿洞"),
                        ("City", "矮人城"), ("Halls", "恶魔大厅")]:
        text = read(f"levels/{area}Level.java")
        classes = text.split("protected Class<?>[] trapClasses()", 1)[1].split(";", 1)[0]
        chances = text.split("protected float[] trapChances()", 1)[1].split(";", 1)[0]
        keys = re.findall(r"(\w+Trap)\.class", classes.split("{")[-1])
        weights = [int(n) for n in re.findall(r"\d+", chances.split("{")[-1])]
        assert len(keys) == len(weights) > 0
        if area == "Sewer":
            assert "WornDartTrap.class" in classes.split(":")[0]
            pools["WornDartTrap"].append("第 1 层  1/1")
        for key, weight in zip(keys, weights):
            pools[key].append(f"{title}  {weight}/{sum(weights)}")
    return pools


# Conceptual illustrations use the same keys as the handbook and item data.
# Color and shape also resolve each trap's own sprite in terrain_features.png.
TRAPS = {
    "WornDart": ("远程机关", "Dart",
        "向目标发射飞镖，基础伤害 4～8，扣除目标当次减伤。上下限之间以中间值较常见。",
        "下水道首层的常规陷阱池只有这一种。等敌人贴近发射口，再从掩体后投物触发。"),
    "PoisonDart": ("远程机关", "PoisonDart",
        "飞镖基础伤害 4～8，扣除当次减伤后另施中毒，毒量为 9 + 四舍五入(2 × 深度 / 3)。",
        "直击被护甲抵消仍有中毒判定。毒量是传给中毒状态的参数，后续会分次扣血。"),
    "TenguDart": ("远程机关", "TengusMask",
        "天狗布置的毒镖机关沿用 4～8 的飞镖伤害和护甲判定。常规毒量 9，开启绝命头目挑战后为 16。",
        "天狗自身排除在选敌范围外。刚铺设时记下格子，隐藏后普通搜索无效。"),
    "Disintegration": ("远程机关", "WandOfDisintegration",
        "对目标造成 30～50 加深度的射线伤害。机关本格若有物品堆，还会先调用物品堆的爆炸结算。",
        "远投前先让敌人进入射线，再检查脚下和机关上的战利品。代码处理的是机关所在格的物品堆。"),
    "Grim": ("远程机关", "RatSkull",
        "伤害为生命上限与当前生命的平均值四舍五入。对英雄额外限制到生命上限的 90%，向下取整。",
        "满血英雄通常能扛下这一击，残血时风险极高。投掷触发前先确认射线通路与最近目标。"),
    "Burning": ("元素区域", "Firebomb",
        "中心及周围八格内，每个非实体格生成 2 单位火焰。",
        "先离开草丛、木门和书架再触发。火焰继续传播时会改变原本的视线遮挡。"),
    "Blazing": ("元素区域", "WandOfFireblast",
        "在非实体格中沿可达路径扩散到距离 2。普通格生成 5 单位火焰，深坑和水面各为 1。",
        "覆盖范围最大为 5×5，掩体会影响传播。邻近可燃地形还可能再次引火。"),
    "Chilling": ("元素区域", "Icecap.Seed",
        "中心及周围八格内，每个非实体格生成 10 单位冻结区域。",
        "先撤出范围再处理追兵。水面会加重冻结类效果，别把水当作所有元素的掩护。"),
    "Frost": ("元素区域", "FrostBomb",
        "在非实体格中向外扩散到距离 2，每个被覆盖的格子生成 20 单位冻结区域。",
        "覆盖范围最大为 5×5。与寒气陷阱相比，覆盖更广，单格的初始冻结量也翻倍。"),
    "Shocking": ("元素区域", "StoneOfShock",
        "中心及周围八格内，每个非实体格生成 10 单位电场。",
        "在敌人进入狭窄通道后投物触发，自己留在电场外。留意水面导电。"),
    "Storm": ("元素区域", "WandOfLightning",
        "沿非实体格向外扩散到距离 2，每格生成 20 单位电场。",
        "比电击陷阱覆盖更大，单格初始电量翻倍。先留好干地退路，再用投物引爆。"),
    "Geyser": ("元素区域", "AquaBrew",
        "中心与相邻格灭火并尝试造水，距离 2 的可达格逐格以 2/3 概率参与。中心及邻格角色会被尝试击退 2 格。",
        "对火属性目标额外造成 5 + 深度 至 10 + 2 × 深度 的伤害，外围一圈的伤害乘 0.67 后取整。留意击退路线上的深渊。"),
    "Confusion": ("气体与异常", "Stormvine.Seed",
        "在机关格释放致眩气体，初始总量为 300 + 20 × 深度。",
        "气体扩散后会干扰走位。深渊旁优先用净化手段或等气体散去，避免失控移动。"),
    "Toxic": ("气体与异常", "Sorrowmoss.Seed",
        "在机关格释放毒气，初始总量为 300 + 20 × 深度。",
        "先留一条通向开阔区域的退路。狭小房间里毒气会维持较高浓度。"),
    "Corrosion": ("气体与异常", "CausticBrew",
        "在机关格释放腐蚀酸雾。初始总量为 80 + 5 × 深度，强度为 1 + 向下取整(深度 / 4)。",
        "酸雾有独立强度参数。比较不同楼层危险度时，除总量外也要核对强度跨档。"),
    "Ooze": ("气体与异常", "GooBlob",
        "中心及周围八格的非实体格内，给地面角色施加淤泥，基础持续 20 个时间单位。",
        "尽快走到水潭清洗。踩入水格会立即执行淤泥的状态处理，仍可能结算尚未发生的首跳伤害。"),
    "Weakening": ("气体与异常", "CurseInfusion",
        "对本格角色施加虚弱，常规调用时长为基础值 20 的 3 倍，结算还受抗性影响。",
        "代码对首领与小首领先调用半时长，再无条件调用三倍时长。两次 prolong 取较晚结束时间，复刻时要保留这段顺序。"),
    "Gripping": ("气体与异常", "TrapMechanism",
        "对本格地面目标施加流血和残废。流血强度为 2 + 深度的一半 − 本次减伤的一半，两次除法各向下取整，最低为 0。",
        "残废基础持续 10 个时间单位。钳口会复位，可以绕圈引敌多次踩中。"),
    "Flashing": ("气体与异常", "FlashBangBomb",
        "对本格角色施加流血、失明和残废。流血强度为 4 + 深度的一半 − 本次减伤的一半，两次除法各向下取整，最低为 0。",
        "失明与残废的基础时长分别为 10 和 20。追猎中的怪物还会转为游荡，便于脱离。"),
    "Cursing": ("装备干扰", "CurseInfusion",
        "诅咒本格物品堆中可升级的非投掷装备等物品。若英雄站在本格地面上，再从主副手武器和护甲中挑选一件，法师魔杖除外。",
        "优先选尚无附魔或刻印的装备，并给空白位置附加随机诅咒。已有词条的装备也可能被标记为受诅咒。"),
    "Disarming": ("装备干扰", "StoneOfBlink",
        "尝试传走脚下普通物品堆顶部的一件物品。本格石像会直接死亡。若英雄站在本格地面上，还会尝试传走未受诅咒的主手武器。",
        "寻找武器落点时要求沿可通行格的距离在 10～20 之间，超出尝试次数会放弃。成功时落点周围九格会标在地图上。"),
    "Alarm": ("警报与召唤", "Noisemaker",
        "向本层的怪物逐个发送召集指令，目标位置设为陷阱所在格。",
        "远投触发后换位，尽量让敌人从单一门口进入。实际响应还要看怪物自身的召集逻辑。"),
    "Guardian": ("警报与召唤", "Greatshield",
        "先向本层怪物发出警报，再尝试召唤守卫。数量按 (深度 − 5) / 5 取整，低于 1 时没有守卫。",
        "守卫从随机重生格出现，携带 +0 无附魔、无诅咒武器，经验为 0。它们会向英雄的位置集合。"),
    "Summoning": ("警报与召唤", "SummonElemental",
        "按 50%、25%、25% 的概率分别尝试召唤 1、2、3 只怪物，候选位置是相邻八格中无人且可走或可避让的格子。",
        "本层怪物池和空位会限制实际数量。常规召唤物加入场景时带 2 个时间单位的延迟，但落脚机关会先行触发。"),
    "Distortion": ("警报与召唤", "MimicTooth",
        "按 50%、25%、25% 的概率分别尝试召唤 3、4、5 个单位。第一、三、五位通常取其他随机常规层的轮换怪，第一位另有鼠王彩蛋。",
        "第二位可能是怨灵、食人鱼、宝箱怪或石像，第四位取稀有替代种。空位、大型单位占地和落脚机关都会改变最终结果。"),
    "Flock": ("警报与召唤", "StoneOfFlock",
        "在非实体路径距离 2 内的无人、非深坑格放出魔法绵羊，以 6 为初始化时长。",
        "羊会挡路，还会触发落脚处的机关。借羊群隔开追兵时，也要留意周围尚未触发的陷阱。"),
    "Teleportation": ("空间位移", "PhaseShift",
        "遍历中心及周围八格，尝试分别传送其中的角色与普通物品堆顶部的一件物品。",
        "传送成功的追猎怪物转为游荡。投掷触发前先退出相邻范围，避免自己或战利品也被送走。"),
    "Gateway": ("空间位移", "BeaconOfReturning",
        "首次成功传送角色或地面物品时记录目的地。之后把中心及周围八格的目标传往锚点或其附近。",
        "锚点位置会保存。目的地被占用时尝试邻格，大型目标还需要开阔空间。预留落脚点可重复利用这条通路。"),
    "Warping": ("空间位移", "Fadeleaf.Seed",
        "先检查英雄与机关的格距。距离在 1 以内时清除本层的已访问和已测绘记录，随后执行九格传送并刷新视野。",
        "距离大于 1 时投物引爆，可避开遗忘地图的判定。传送规则和普通传送陷阱相同。"),
    "Explosive": ("爆炸与塌方", "Bomb",
        "直接在机关处引爆普通炸弹。半径 1，伤害为 4 + 缩放深度 至 12 + 3 × 缩放深度，再扣除当次减伤。",
        "爆炸会破坏可燃地形，并结算地面物品堆爆炸和连锁引爆。先转移重要战利品。"),
    "Rockfall": ("爆炸与塌方", "ThrowingStone",
        "自然放置且能定位房间时，覆盖整间房的非实体格。其他情形改用非实体路径距离 2。伤害取 5 + 深度 至 10 + 2 × 深度，再扣除当次减伤。",
        "仍处于活动状态的目标会受到基础 10 个时间单位的麻痹。走到同一房间的另一端仍有风险。"),
    "GnollRockfall": ("爆炸与塌方", "Pickaxe",
        "沿非实体格向外扩散到距离 2。矿井中排除支架所在格及其周围八格。落石直接造成 6～12 伤害，跳过常规护甲减伤，豺狼地卜师除外。",
        "豺狼守卫会麻痹 10 个时间单位，其他受影响角色为 3。矿井中无人、无陷阱、无植物的受影响格有一半概率变成巨石。"),
    "Pitfall": ("爆炸与塌方", "ElixirOfFeatherFall",
        "标记中心及周围八格中非实体或可通行的位置，延迟 1 个时间单位结算坠落。首领层、深度超过 25 的楼层和支线区域会直接失效。",
        "离开整片标记区域或及时浮空。站在中心时常规一步仍在危险区内。结算还会复查楼层、分支和地形。")
}


def trap_cards():
    defs = read("levels/traps/Trap.java")
    values = {k: int(v) for k, v in re.findall(r"int (\w+)\s*= (\d+);", defs)}
    pools = regions()
    special = {
        "Explosive": "雷区房和部分陷阱房。", "TenguDart": "第 10 层天狗战。",
        "GnollRockfall": "铁匠支线的豺狼矿井。"
    }
    keys = {p.stem for p in (JAVA / "levels/traps").glob("*Trap.java")} - {"Trap"}
    assert keys == {k + "Trap" for k in TRAPS}
    for base, (group, art, desc, tip) in TRAPS.items():
        key = base + "Trap"
        path = f"levels/traps/{key}.java"
        text = read(path)
        parent = re.search(r"extends (\w+Trap|Trap)", text)[1]
        if parent != "Trap":
            text = read(f"levels/traps/{parent}.java") + text
        color, shape = [values[re.findall(k + r"\s*= (\w+);", text)[-1]] for k in ("color", "shape")]
        hidden = "canBeHidden = false" not in text or base == "TenguDart"
        repeated = "disarmedByActivation = false" in text
        status = ("可重复触发" if repeated else "一次性") + " · " + (
            "隐藏后常规搜索无效" if base == "TenguDart" else "可隐藏" if hidden else "固定明示")
        sections = [["应对与例外", tip]]
        if group == "远程机关":
            sections.append(["选敌顺序", "先检查机关格的有效目标，再找弹道可达的最近活体。射程为楼层视距和 6 中的较大值再加 0.5。隐形目标按至少最大射程计距，英雄与其他目标等距时，优先瞄准其他目标。"])
        if base in special:
            sections.append(["特殊来源", special[base]])
        else:
            assert pools[key]
            sections.append(["常规生成池 · 权重 / 总权重", "\n".join(pools[key]) +
                             "\n数值仅描述常规抽取池，房间布置和可放置格还会限制实际生成。"])
        if "深度" in desc + tip and base not in ("Explosive", "Pitfall"):
            sections.append(["深度口径", "地图原生机关按实际深度计算，回收后再使用或脱离原格的机关取缩放深度。"])
        links = ["terrain/TRAP", "t/topic11-4"]
        if art in ITEMS:
            links.append("i/" + art)
        if base == "TenguDart":
            links.extend(["t/topic13-2", "trap/PoisonDartTrap", "challenge/STRONGER_BOSSES"])
        elif base == "GnollRockfall":
            links.extend(["terrain/MINE_BOULDER", "trap/RockfallTrap"])
        yield dict(id="trap/" + key, name=("天狗毒镖陷阱" if base == "TenguDart" else
                                          LEVELS["levels.traps." + key.lower() + ".name"]),
                   sub=status, art=art, color=color, shape=shape, group=group, desc=desc, sections=sections,
                   src=source(path, "public class " + key), tags="陷阱 " + key + " " + " ".join(pools[key]), links=links)


# Names distinguish internal variants which can share the same in-game label.
TERRAIN = {
    "CHASM": ("深渊", "地表与植被", "ElixirOfFeatherFall",
        "地面角色进入后先走坠落流程。英雄常规落地会承受伤害、流血和残废，羽落保护会优先处理落地。浮空适合跨越，羽落适合主动跳下。",
        "i/PotionOfLevitation t/topic11-3 trap/PitfallTrap"),
    "EMPTY": ("地板", "地表与植被", "ThrowingStone",
        "普通可通行格。与隐藏陷阱的默认地面名称相同，但这里没有隐藏标志。造水或植被效果可按各自条件改写地板。",
        "terrain/SECRET_TRAP terrain/WATER"),
    "EMPTY_SP": ("特殊地板", "地表与植被", "StoneOfAugmentation",
        "使用特殊地面贴图，基础通行标记沿用普通地板。造水判定单独列出了这类地板。",
        "terrain/EMPTY terrain/WATER"),
    "EMPTY_DECO": ("装饰地板", "地表与植被", "MetalShard",
        "带细节变化的普通地面。默认名称、移动和基础标志均按普通地板处理，造水可覆盖。",
        "terrain/EMPTY terrain/CUSTOM_DECO_EMPTY"),
    "WATER": ("水潭", "地表与植被", "AquaBrew",
        "非飞行角色踏入水面会立即处理燃烧和淤泥状态。首跳尚未结算时仍可能先扣血。水也会影响电场和冻结，遇到元素攻击要先看退路。",
        "t/topic11-2 trap/GeyserTrap trap/OozeTrap i/PotionOfStormClouds"),
    "GRASS": ("草", "地表与植被", "MossyClump",
        "低矮植被可燃且视线通透。普通踩踏不走高草掉落分支。符合条件的复春步伐能让草或余烬重新长出高草。",
        "terrain/HIGH_GRASS terrain/EMBERS talent/REJUVENATING_STEPS t/topic11-1"),
    "HIGH_GRASS": ("高草", "地表与植被", "SandalsOfNature",
        "可遮挡视线。常规踩踏后变为草，女猎手走过则留下枯萎植被。无修正时分别以 1/25 和 1/6 的基础概率判定种子与露珠，植被楼层露珠概率减半。鞋类神器、饰品和特殊区域会改变结果。",
        "terrain/FURROWED_GRASS i/Dewdrop i/PetrifiedSeed hero/HUNTRESS talent/NATURES_BOUNTY t/topic11-1"),
    "FURROWED_GRASS": ("枯萎的植被", "地表与植被", "PetrifiedSeed",
        "保留视线遮挡。女猎手再次走过会保留植被，其他常规踩踏会把它压成草。这里跳过首次踩高草时的种子与露珠判定。",
        "terrain/HIGH_GRASS terrain/GRASS hero/HUNTRESS t/topic11-1"),
    "EMBERS": ("余烬", "地表与植被", "Embers",
        "可燃地形被破坏后可能留下余烬。余烬只标记地表，持续火焰另存于区域效果层。复春步伐与造水均可改写该格。",
        "terrain/HIGH_GRASS trap/BurningTrap talent/REJUVENATING_STEPS t/topic11-2"),
    "DOOR": ("关着的门", "门与通道", "IronKey",
        "可走入，同时具有实体、挡视线和可燃标志。踏入会变成开门，飞行角色也会开门。借门伏击时要让双方的视线先断开。",
        "terrain/OPEN_DOOR terrain/LOCKED_DOOR t/topic2-5"),
    "OPEN_DOOR": ("开着的门", "门与通道", "AssassinsBlade",
        "开门时视线贯通。角色离开且门格上没有物品堆或其他角色时会关门。丢物品压门可以保持通路，也会破坏借门伏击的条件。",
        "terrain/DOOR t/topic2-5"),
    "LOCKED_DOOR": ("锁着的门", "门与通道", "IronKey",
        "常规主线流程消耗本层铁钥匙，解锁后变为关着的普通门。支线区域对普通钥匙另有限制。",
        "i/SkeletonKey terrain/DOOR terrain/CRYSTAL_DOOR"),
    "HERO_LKD_DR": ("骷髅钥匙上锁的门", "门与通道", "SkeletonKey",
        "由神器骷髅钥匙锁上的门。基础标志与普通锁门一致，但对应单独的解锁分支。检查神器的充能、诅咒与当前持有情况。",
        "terrain/LOCKED_DOOR terrain/DOOR"),
    "CRYSTAL_DOOR": ("水晶之门", "门与通道", "CrystalKey",
        "门体阻挡移动，但保留视线。用本层水晶钥匙打开后整格变为普通地板，无法再利用关门阻断视线。",
        "terrain/EMPTY terrain/DOOR"),
    "SECRET_DOOR": ("隐藏门", "门与通道", "StoneOfClairvoyance",
        "发现前以墙壁显示，拥有实体、挡视线和隐藏标志。发现后转为普通关门，进入时再开门。",
        "terrain/WALL terrain/DOOR t/topic2-3"),
    "ENTRANCE": ("楼层入口", "门与通道", "Torch",
        "通常承载通向上一层的楼梯。格子本身可通过，实际目的地与可交互范围由楼层的过渡对象记录。",
        "terrain/ENTRANCE_SP terrain/EXIT"),
    "ENTRANCE_SP": ("特殊楼层入口", "门与通道", "Pickaxe",
        "使用入口的基础标志，视觉表现另作区分。制作支线时还需核对过渡对象的类型、区域和目的楼层。",
        "terrain/ENTRANCE terrain/EXIT"),
    "EXIT": ("楼层出口", "门与通道", "SkeletonKey",
        "通常通往下一层。可通行状态和实际换层操作分开处理，部分楼层会在战斗期间封锁出口。",
        "terrain/LOCKED_EXIT terrain/UNLOCKED_EXIT"),
    "LOCKED_EXIT": ("锁着的楼层出口", "门与通道", "WornKey",
        "铁栏封锁的出口，带实体标志。常规钥匙解锁分支会检查本层磨损钥匙，特殊战斗还有自己的封锁逻辑。",
        "terrain/UNLOCKED_EXIT"),
    "UNLOCKED_EXIT": ("开放的楼层出口", "门与通道", "WornKey",
        "出口解锁后的可通行状态。与普通出口共用默认说明，但保留独立地形编号，以区分解锁前后的视觉和交互。",
        "terrain/LOCKED_EXIT terrain/EXIT"),
    "SECRET_TRAP": ("隐藏陷阱格", "机关与设施", "TrapMechanism",
        "伪装为普通地板。英雄、绵羊和强制按压会触发，常规怪物的轻按压会略过。发现后改为明示陷阱格，风险标志随之变化。",
        "terrain/TRAP t/topic11-4"),
    "TRAP": ("已发现的陷阱格", "机关与设施", "ReclaimTrap",
        "带寻路避让标志。轻按压与强制按压都能触发，飞行角色通常跳过地面按压。时间气泡或沙漏时停可以把结算推迟，部分造水效果能覆盖并移除机关。",
        "terrain/SECRET_TRAP terrain/INACTIVE_TRAP i/TimekeepersHourglass i/AquaBrew t/topic11-4"),
    "INACTIVE_TRAP": ("已触发的陷阱", "机关与设施", "TrapMechanism",
        "解除后的陷阱格按普通地板通行。捕猎、闪光和虫洞陷阱可重复触发，经过一次激活后仍需检查它们的状态。",
        "terrain/TRAP trap/GrippingTrap trap/FlashingTrap trap/GatewayTrap"),
    "WELL": ("井", "机关与设施", "Waterskin",
        "生命之泉可用于治疗、解除已装备物品诅咒和补充饱食，也能装满水袋或祝福重生十字架。觉察之泉可检查装备、揭示秘密并提供感知，也能鉴定一件投入的未知物品。效果成功才会耗尽井水。",
        "terrain/EMPTY_WELL i/Ankh t/topic11-3"),
    "EMPTY_WELL": ("干涸的井", "机关与设施", "Dewdrop",
        "井水效果成功后转入此状态，格子恢复普通通行。尝试投入无效物品时，井会把物品移到附近合适格子并保留水源。",
        "terrain/WELL t/topic11-3"),
    "ALCHEMY": ("炼金釜", "机关与设施", "AlchemistsToolkit",
        "实体格。英雄靠近后可进入炼金界面。配方按投入栏位数匹配，种子制药、卷轴转化和炼金拆解各有独立条件。",
        "formula/SeedToPotion formula/ScrollToStone t/topic6-5"),
    "PEDESTAL": ("基座", "机关与设施", "Amulet",
        "可站立的展示台。地形只提供基座外观，台上的物品和房间机关需分别查看物品堆与楼层脚本。",
        "terrain/EMPTY t/topic5-1"),
    "WALL": ("墙壁", "墙壁与装饰", "Pickaxe",
        "常规实心墙同时遮挡视线。隐藏门默认看起来也是墙壁，探索时可对异常的房间边界使用搜索。",
        "terrain/SECRET_DOOR terrain/WALL_DECO t/topic2-3"),
    "WALL_DECO": ("装饰墙壁", "墙壁与装饰", "DarkGold",
        "基础碰撞和视线标志与墙壁一致。不同区域会赋予不同外观，矿井中的矿脉还需核对挖掘规则。",
        "terrain/WALL terrain/MINE_CRYSTAL"),
    "BARRICADE": ("路障", "墙壁与装饰", "Firebloom.Seed",
        "木质路障会同时挡路与遮挡视线，火焰或爆炸能破坏它。矿井的同类标志还用于支架，豺狼落石会避开支架周围。",
        "terrain/BOOKSHELF trap/GnollRockfallTrap i/Bomb"),
    "BOOKSHELF": ("书架", "墙壁与装饰", "Guidebook",
        "书架采用路障的可燃、实体和挡视线标志。火焰和爆炸可能打开通道，同时也会让原本被隔开的单位互相看见。",
        "terrain/BARRICADE trap/BurningTrap"),
    "STATUE": ("雕像", "墙壁与装饰", "ImpStatue",
        "不可通行的实体装饰。基础标志允许视线通过。活动石像拥有独立的角色和战斗逻辑，辨认时查看目标信息。",
        "terrain/STATUE_SP terrain/WALL"),
    "STATUE_SP": ("特殊雕像", "墙壁与装饰", "ImpStatue",
        "特殊地面版本的雕像，沿用普通雕像的通行与视线标志。区域渲染器决定周围地表如何衔接。",
        "terrain/STATUE terrain/EMPTY_SP"),
    "REGION_DECO": ("区域装饰", "墙壁与装饰", "DwarfToken",
        "外观随章节环境变化，基础标志沿用雕像。制作改版时区分实体碰撞和视线阻挡，两者有各自的标记。",
        "terrain/STATUE terrain/REGION_DECO_ALT"),
    "REGION_DECO_ALT": ("区域装饰变体", "墙壁与装饰", "DwarfToken",
        "区域装饰的另一种表现，基础标志沿用特殊雕像。楼层可覆盖这类格子的名称、描述和图块。",
        "terrain/STATUE_SP terrain/REGION_DECO"),
    "CUSTOM_DECO": ("自定义实体装饰", "墙壁与装饰", "Stylus",
        "由额外图层提供外观，底层地形负责实体碰撞。定位这类装饰时要同时核对地形表和楼层的自定义贴图。",
        "terrain/CUSTOM_DECO_EMPTY terrain/CUSTOM_DECO_WTR"),
    "CUSTOM_DECO_EMPTY": ("自定义装饰地板", "墙壁与装饰", "Stylus",
        "允许通过的自定义视觉占位地板。基础标志与普通地板一致，常规造水分支会跳过该编号。",
        "terrain/EMPTY terrain/CUSTOM_DECO"),
    "CUSTOM_DECO_WTR": ("水面自定义装饰", "墙壁与装饰", "Dewdrop",
        "为需要水面透显的自定义装饰保留的实体格。通行与液体标志仍由底层编号决定，判断能否踩水时要检查实际液体标记。",
        "terrain/WATER terrain/CUSTOM_DECO"),
    "MINE_CRYSTAL": ("水晶尖刺", "矿井障碍", "ExoticCrystals",
        "矿井中的脆弱水晶，带实体标志。可用镐子直接破坏，挖掘邻近位置也可能顺带清除它。",
        "i/Pickaxe terrain/MINE_BOULDER"),
    "MINE_BOULDER": ("岩砾", "矿井障碍", "ThrowingStone",
        "阻挡矿井通道的岩石，可用镐子破坏。豺狼落石还能在符合条件的空位上重新形成岩砾，撤退时预留挖掘时间。",
        "i/Pickaxe trap/GnollRockfallTrap")
}

FLAGS = {"PASSABLE": "常规通行", "LOS_BLOCKING": "阻挡视线", "FLAMABLE": "可燃", "SECRET": "隐藏",
         "SOLID": "实体", "AVOID": "寻路避让", "LIQUID": "液体", "PIT": "深坑"}


def terrain_cards():
    path = "levels/Terrain.java"
    text = read(path)
    ids = {k: int(v) for k, v in re.findall(r"int (\w+)\s*= (\d+);", text)}
    flags = {}
    for key, expr in re.findall(r"flags\[(\w+)\]\s*=\s*([^;]+);", text):
        flags[key] = []
        for token in map(str.strip, expr.split("|")):
            if token.startswith("flags["):
                flags[key].extend(flags[token[6:-1]])
            else:
                flags[key].append(token)
    assert ids.keys() == TERRAIN.keys() == flags.keys() and set(ids.values()) == set(range(40))
    for key, (name, group, art, desc, refs) in TERRAIN.items():
        links = refs.split()
        if art in ITEMS and "i/" + art not in links:
            links.append("i/" + art)
        label = " · ".join(FLAGS[k] for k in flags[key])
        yield dict(id="terrain/" + key, name=name, terrainId=ids[key], group=group,
                   sub=f"地形 {ids[key]:02d} · {label}", art=art, desc=desc,
                   sections=[["地形标志", " | ".join(flags[key])], ["内部编号", f"{key} = {ids[key]}"]],
                   tags="地形 " + key + " " + label, links=links, src=source(path, f"flags[{key}]"))


# Variable recipes are registered alongside the fixed recipes in numbers.json.
# Keep the rule and each concrete conversion separately searchable.
POTION = "items/potions/Potion.java"
SCROLL = "items/scrolls/Scroll.java"
FRUIT = "items/food/Blandfruit.java"
BOMB = "items/bombs/Bomb.java"

FAMILIES = {
    "SeedToPotion": (POTION, "types", "种子制药", "种子酿制药剂", "Sungrass.Seed", "6-2", 0,
        "每个材料格投入 1 粒可制药的种子，共 3 粒，得到 1 瓶药剂。无味果之种不在制药表内。",
        [["同种与混合", "三粒相同，初选对应药剂并鉴定。两种混合时有 25% 概率从默认药剂池抽取，三种混合时为 50%。其余情况随机选一个材料格，重复投入的种子占更多格。"],
         ["治疗药剂的额外判定", "设此前用种子制出的治疗药剂数为 n。每次选中治疗药剂后，若 0～9 的随机整数小于 n，就从默认药剂池重抽并继续判定。最终得到治疗药剂才增加计数。三粒同种的鉴定步骤在此之前。"]]),
    "PotionToExotic": ("items/potions/exotic/ExoticPotion.java", "regToExo", "合剂转化", "药剂炼成合剂", "PotionOfStrength", "6-2", 4,
        "投入 1 瓶基础药剂，取出 1 瓶对应合剂。每种基础药剂都只有一个对应结果。",
        [["识别", "合剂沿用基础药剂的颜色和鉴定记录。转化本身不会替你鉴定未知的药剂。"]]),
    "ScrollToExotic": ("items/scrolls/exotic/ExoticScroll.java", "regToExo", "秘卷转化", "卷轴炼成秘卷", "ScrollOfUpgrade", "6-3", 6,
        "投入 1 张基础卷轴，取出 1 张对应秘卷。同一张卷轴也可以选择分解为两颗符石。",
        [["识别", "秘卷沿用基础卷轴的符号和鉴定记录。转化本身不会替你鉴定未知的卷轴。"]]),
    "ScrollToStone": (SCROLL, "stones", "符石分解", "卷轴分解成符石", "ScrollOfIdentify", "6-3", 0,
        "分解 1 张基础卷轴，得到 2 颗同种符石。产物种类由卷轴决定。",
        [["识别", "未知卷轴的预览只显示通用符石图标。确认分解会消耗并鉴定卷轴，随后得到对应符石。"]]),
    "CookFruit": (FRUIT, None, "无味果烹饪", "用种子烹饪无味果", "Blandfruit", "6-4", 2,
        "生无味果 1 个和种子 1 粒，放入顺序不限，煮出 1 个带药效的果实。下表列出能匹配药效的 12 种种子。",
        [["进食", "熟果提供基础饱食值 450，并对食用者施加对应药效。火焰、冰霜、毒气和麻痹类果实适合投掷。"],
         ["投掷", "除深坑和井格外，上述四种以及浮空、净化类果实会碎裂，释放药效并留下可食用的果块。其余熟果按普通食物落地。"]]),
    "EnhanceBomb": (BOMB, "validIngredients", "炸弹改造", "炸弹改造与能耗", "Bomb", "6-6", None,
        "普通炸弹 1 枚配对应材料 1 份，得到 1 枚改造炸弹。两件材料都要完成鉴定。",
        [["材料选择", "每种产物的能耗独立设定。用粘咕球或邪能碎片改造的两种炸弹各需 6 点能量。"]]),
}


def mappings(path, table):
    return re.findall(rf"{table}\.put\(([\w.]+)\.class,\s*(\w+)\.class\);", read(path))


def conversion_id(rule, key):
    return "formula/" + rule + "-" + key.split(".")[0]


def conversion_cards():
    fruits = dict(re.findall(r'if \(potionAttrib instanceof (\w+)\)\s+return Messages.get\(this, "(\w+)"\);', read(FRUIT)))
    names = dict(re.findall(r"^items\.food\.blandfruit\.(\w+)=(.+)$",
                 (MAIN / "assets/messages/items/items_zh.properties").read_text(encoding="utf-8"), re.M))
    bomb_costs = dict(re.findall(r"bombCosts\.put\((\w+)\.class,\s*(\d+)\);", read(BOMB)))
    for rule, (path, table, group, title, art, chapter, cost, desc, sections) in FAMILIES.items():
        pairs = mappings(path, table) if table else mappings(POTION, "types")
        assert len(pairs) == (10 if path == BOMB else 12)
        cls = "class " + rule
        if cost is not None:
            assert energy(path, cls) == cost
        links = ["i/" + art, "t/topic" + chapter] + [conversion_id(rule, k) for k, _ in pairs]
        overview, children = [], []
        for key, out in pairs:
            material = ITEMS[key]
            result = ITEMS[out]
            origin = f"{table}.put({key}.class"
            detail = [["产物用途", INDEX[out]["desc"]]]
            fee = cost
            qty = 2 if rule == "ScrollToStone" else 1
            ingredients = material + " ×1"
            refs = ["i/" + key, "i/" + out]
            related = []
            icon = out
            if path == FRUIT:
                result = names[fruits[out]]
                origin = f"if (potionAttrib instanceof {out})"
                ingredients = "生无味果 ×1 ＋ " + ingredients
                refs.insert(0, "i/Blandfruit")
                related.append(conversion_id("SeedToPotion", key))
                detail = [["对应药效", ITEMS[out] + " · " + INDEX[out]["desc"]]]
                danger = out in ("PotionOfFrost", "PotionOfLiquidFlame", "PotionOfToxicGas", "PotionOfParalyticGas")
                if danger:
                    hint = "建议远投。直接进食会让自己承受药效。"
                elif out in ("PotionOfLevitation", "PotionOfPurity"):
                    hint = "可食用获得药效，也可投掷。"
                else:
                    hint = "吃下后获得 450 基础饱食值和对应药效，投出时按普通食物落地。"
                if danger or out in ("PotionOfLevitation", "PotionOfPurity"):
                    hint += "投到井和深坑以外的格子会释放药效，并留下可食用的果块。"
                detail.append(["食用与投掷", hint])
                icon = key
            elif path == BOMB:
                fee = int(bomb_costs[out])
                ingredients = "普通炸弹 ×1 ＋ " + ingredients
                refs.insert(0, "i/Bomb")
                detail.append(["材料限制", "两件材料都需鉴定。每次消耗普通炸弹和附加材料各 1 份。"])
            elif path == POTION:
                ingredients = material + " ×3"
                detail.append(["制药判定", "三粒同种会先选中对应药剂并鉴定。混用其他种子时可能抽到随机药剂。"])
                if out == "PotionOfHealing":
                    detail.append(sections[1])
                related += [conversion_id("PotionToExotic", out), conversion_id("CookFruit", key)]
            else:
                detail += sections
                if rule.startswith("Scroll"):
                    other = "ScrollToStone" if rule == "ScrollToExotic" else "ScrollToExotic"
                    related.append(conversion_id(other, key))
            if out == "PotionOfHealing":
                detail.append(["恐药异症", "该挑战下，英雄食用阳光果或饮用治疗药剂会中毒。"])
                related.append("challenge/NO_HEALING")
            label = material + " → " + result
            extra = "（初选，治疗药剂还需单独判定）" if path == POTION and out == "PotionOfHealing" else ""
            overview.append(label + (f" · {fee} 能量" if path == BOMB else ""))
            children.append(dict(id=conversion_id(rule, key), name=label, group=group, sub=f"{group} · {fee} 能量",
                art=icon, desc=f"{ingredients} → {result} ×{qty}{extra}。消耗 {fee} 点炼金能量。", sections=detail,
                tags=f"{rule} {key} {out} {group} {ITEMS[out]}", src=source(path, origin),
                links=refs + ["formula/" + rule] + related + ["t/topic" + chapter]))
        sub = f"{len(pairs)} 种 · " + (f"{cost} 能量" if cost is not None else "0～6 能量")
        yield dict(id="formula/" + rule, name=title, group=group, sub=sub, art=art, desc=desc, src=source(path, cls),
                   sections=sections + [["转化对照", "\n".join(overview)]], tags=f"炼金 {rule} {group}", links=links)
        yield from children


def energy(path, cls):
    return int(re.search(r"int cost\([^)]*\)\s*\{\s*return (\d+);", read(path).split(cls)[1])[1])


def trinket_costs(trinkets):
    bands = defaultdict(list)
    for key in trinkets:
        text = read("items/trinkets/" + key + ".java").split("int upgradeEnergyCost()")[1]
        first, step = map(int, re.search(r"return (\d+)\s*\+\s*(\d+)\s*\*\s*level\(\);", text).groups())
        bands[tuple(first + step * i for i in range(3))].append(ITEMS[key])
    assert len(trinkets) == 17 and len(bands) == 2
    for costs, names in sorted(bands.items()):
        sequence = " → ".join(str(x) for x in costs)
        yield [f"{sequence} 能量 · {len(names)} 种", "、".join(names) + f"。计入初次炼制的 6 点能量，合计 {sum(costs) + 6} 点。"]


def variable_cards():
    def keys(group):
        return [k for k, v in INDEX.items() if v["group"] == group and k != "TrinketCatalyst"]

    def rule(path, title, group, art, desc, sections, items, *other):
        upgrade = path == "trinkets/Trinket"
        cls = "public static class " + ("UpgradeTrinket" if upgrade else "Recipe")
        key = "UpgradeTrinket" if upgrade else path.split("/")[-1]
        path = "items/" + path + ".java"
        cost = "按等级耗能" if upgrade else f"{energy(path, cls)} 能量"
        refs = list(dict.fromkeys(["i/" + art] + ["i/" + k for k in items] + list(other)))
        return dict(id="formula/" + key, name=title, group=group, sub=f"{group} · {cost}", art=art,
                    desc=desc, sections=sections, links=refs, src=source(path, cls),
                    tags=f"炼金 {key} {group} " + " ".join(ITEMS[k] for k in items))

    yield rule("ArcaneResin", "法杖拆解为奥术树脂", "装备拆解", "ArcaneResin",
        "消耗 1 支确认无诅咒的法杖。基础产量为 2 ×（法杖等级 − 树脂强化等级 ＋ 1）。",
        [["算例", "同为 +2 的法杖，若两级都来自普通强化，可得 6 份树脂。若其中一级由树脂提供，则得 4 份。"],
         ["额外产量", "其他职业通过天赋替换获得法杖回收后，每投入 1 点天赋额外得到 1 份。法师本职不享受这项拆解加成。"],
         ["预览", "等级未知时仅预览 1 份，确认拆解时按实际等级结算。"]],
        keys("法杖"), "talent/WAND_PRESERVATION", "hero/MAGE", "t/topic6-5", "t/topic8-3")

    yield rule("LiquidMetal", "投掷武器拆解为液金", "装备拆解", "LiquidMetal",
        "投入一整组确认无诅咒且可升级的投掷武器。液金总量按单件产量乘有效件数后四舍五入。等级未知时预览只显示 1 份。",
        [["单件产量", "通常以 5 ×（阶级 ＋ 1）为基数。默认成组数量若与 3 不同，则改用 3 ÷ 默认成组数量为基数。再乘以 1.35 的等级次方，指数最高取 5。"],
         ["耐久折算", "有效件数 = 堆叠数量 − 1 ＋ 0.25 ＋ 0.0075 × 剩余耐久。耐久按 0～100 计，只有正在消耗的那件会折算。"],
         ["算例", "3 枚 +0 一阶投石，全满耐久时可得 30 份液金。若其中一枚耐久剩 50，则有效件数为 2.625，得到 26 份。"]],
        keys("投掷武器"), "t/topic6-5", "t/topic6-6")

    yield rule("food/MeatPie", "全肉大饼的三类食材", "食物烹饪", "MeatPie",
        "普通口粮、馅饼类食材和肉类各消耗 1 份，产出全肉大饼 1 份。三种食材的放入顺序不限。",
        [["替代食材", "口粮格只接受普通口粮。馅饼格可用馅饼或幻影鱼肉。肉类格可用神秘的肉、烤肉、炖肉或冷冻生肉片。"],
         ["饱食效果", "基础饱食值为 900。进食还会将饱腹效果重设为 450 回合，缩餐节食挑战下为 150 回合。"]],
        ["Food", "Pasty", "PhantomMeat", "MysteryMeat", "ChargrilledMeat", "StewedMeat", "FrozenCarpaccio"], "challenge/NO_FOOD", "t/topic6-4")

    yield rule("potions/brews/UnstableBrew", "种子与药剂制成紊乱魔药", "随机炼成", "UnstableBrew",
        "种子 ×1 ＋ 基础药剂或合剂 ×1 → 紊乱魔药 ×1。配方接受转化表中的 12 种基础药剂及其对应合剂，允许投入未鉴定的药剂。",
        [["饮用", "治疗权重 3，灵视、极速、隐形、浮空、净化各 2，经验为 1。抽到只能投掷的类型会重抽。恐药异症挑战下治疗药剂的权重变为 0。"],
         ["投掷", "从冰霜、液火、毒气、麻痹、浮空中等权选取一种效果。"]],
        [], "formula/SeedToPotion", "formula/PotionToExotic", "challenge/NO_HEALING", "t/topic6-2")

    yield rule("spells/UnstableSpell", "符石与卷轴制成无序结晶", "随机炼成", "UnstableSpell",
        "符石 ×1 ＋ 基础卷轴或秘卷 ×1 → 无序结晶 ×1。可投入未鉴定的卷轴。使用时按可见敌人的情况切换效果池。",
        [["视野内有敌人", "镜像、充能、催眠、复仇、盛怒、传送、恐惧七种卷轴效果等权抽取。"],
         ["视野内无敌人", "鉴定权重 3，祛邪、探地、充能、催眠、传送各 2，嬗变为 1。总权重 14。"]],
        [], "formula/ScrollToStone", "formula/ScrollToExotic", "t/topic6-3")

    yield rule("spells/Alchemize", "种子与符石制成炼金菱晶", "法术结晶", "Alchemize",
        "任意种子 ×1 ＋ 任意符石 ×1 → 炼金菱晶 ×8。两种材料的顺序不限。",
        [["随身处理物品", "每次使用可将可出售的物品换成金币，或将有能量价值的物品转成炼金能量。炼金菱晶自身排除在可选目标外。"]],
        [], "formula/ScrollToStone", "t/topic6-5")

    yield rule("trinkets/TrinketCatalyst", "魔能触媒炼制饰品", "饰品炼制", "TrinketCatalyst",
        "投入魔能触媒 1 份，在 4 件随机候选饰品中选择 1 件。确认后获得已鉴定的饰品。",
        [["选择与存档", "系统先保留一份带候选记录的触媒并存档。确认选择后再移除触媒。中途退出仍可接续选择。"],
         ["升级预算", "初次炼制统一消耗 6 点能量。升到 +3 还需 24 或 45 点，取决于饰品种类。"]],
        [], "formula/UpgradeTrinket", "t/topic9-1")

    trinkets = keys("饰品")
    yield rule("trinkets/Trinket", "饰品逐级强化能耗", "饰品炼制", "TrinketCatalyst",
        "投入 1 件低于 +3 的饰品，取回同种饰品 1 件，等级提高 1 级。下列三项能耗依次对应升到 +1、+2、+3。",
        list(trinket_costs(trinkets)), trinkets, "formula/TrinketCatalyst", "t/topic9-1")


def main():
    world = [*trap_cards(), *terrain_cards()]
    alchemy = [*conversion_cards(), *variable_cards()]
    all_cards = world + alchemy
    ids = {card["id"] for card in all_cards}
    assert len(ids) == len(all_cards) and len(world) == 73 and len(alchemy) == 84
    guide = json.loads((DATA / "guide.json").read_text(encoding="utf-8"))
    targets = ids | {"i/" + k for k in ITEMS} | {"t/" + v["id"] for v in guide["topics"]}
    for name in ("heroes", "challenges"):
        targets.update(x["id"] for x in json.loads((DATA / (name + ".json")).read_text(encoding="utf-8")))
    for card in all_cards:
        assert card["art"] in ART, card["art"]
        assert set(card["links"]) <= targets, (card["id"], set(card["links"]) - targets)
        assert all(len(s) == 2 and all(s) for s in card["sections"]), card["id"]
        assert all(card[k] for k in ("id", "group", "name", "sub", "desc", "src", "tags")), card["id"]
    assert all(card["links"][0].startswith("i/") for card in alchemy)
    fixed = json.loads((DATA / "numbers.json").read_text(encoding="utf-8"))["recipes"]
    registry = re.findall(r"new (\w+)\.(\w+)\(\)", read("items/Recipe.java"))
    expected = sorted(cls if method == "Recipe" or method.endswith("Meat") else method for cls, method in registry)
    actual = [x["key"] for x in fixed] + [x["id"][8:] for x in alchemy if "-" not in x["id"]]
    assert sorted(actual) == expected, (sorted(actual), expected)
    for name, cards in (("world", world), ("alchemy", alchemy)):
        (DATA / (name + ".json")).write_text(json.dumps(cards, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{name}: {len(cards)} cards, links and icons checked")
    print(f"All {len(registry)} registered recipes covered, including {len(fixed)} fixed recipes")


if __name__ == "__main__":
    main()
