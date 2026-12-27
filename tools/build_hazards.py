"""Build the v4.0.4 environmental guide from verified Java locations.

Run python3 tools/build_hazards.py /path/to/shattered-pixel-dungeon [--check].
References use 2c0f83b57a248008c7db2c54f41c8f2a39c03475, GPL-3.0-or-later.
Each file in actors/blobs gets a record, including the two base classes and
the legacy GooWarn display. The cross-file checks cover producers and exceptions.
"""

import argparse
from collections import Counter
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
JAVA = Path("core/src/main/java/com/shatteredpixel/shatteredpixeldungeon")
GROUPS = {"火焰与冰电": 6, "气体与烟雾": 6, "植被与蛛网": 3, "泉水与设施": 5, "特殊与通则": 3}
CHECKS = {
    "levels/Level": ("!(c instanceof GnollGeomancer)", "Web.affectChar( ch )", "traps.remove(cell)",
                     "if (hard && Blob.volumeAt(cell, Web.class) > 0)", "heroMindFov[p+i] = true;"),
    "actors/hero/Belongings": ("item.cursedKnown = true;", "ShardOfOblivion.passiveIDDisabled()"),
    "actors/hero/Hero": ("kit != null && kit.isCursed()", "AlchemyScene.clearToolkit()"),
    "actors/buffs/Chill": ("DURATION = 10f",),
    "actors/buffs/Frost": ("= 10f;",),
    "actors/buffs/Roots": ("DURATION = 5f",),
    "actors/buffs/Paralysis": ("= 10f;",),
    "actors/buffs/Awareness": ("DURATION = 2f",),
    "actors/buffs/Hunger": ("hungerDelay *= 1.5f;",),
    "actors/buffs/Shadows": ("m.alignment != target.alignment", "left = 2;"),
    "actors/buffs/Corrosion": ("Math.max(duration, left)", "damage += 0.5f"),
    "actors/buffs/BlobImmunity": ("= 20f;", "immunities.add(VaultFlameTraps.class);"),
    "actors/mobs/Goo": ("Dungeon.level.distance(enemy.pos, pos) <= 2", "Challenges.STRONGER_BOSSES"),
    "sprites/GooSprite": ("public void pumpUp( int warnDist )",),
    "actors/mobs/Spinner": ("Blob.seed(cell, 20, Web.class)",),
    "actors/mobs/FetidRat": ("Blob.seed(pos, 20, StenchGas.class)",),
    "levels/rooms/special/SacrificeRoom": ("6 + Dungeon.depth * 4", "prize.cursed = prize.cursedKnown = true;"),
    "levels/rooms/special/GardenRoom": ("light.seed(",),
    "levels/rooms/special/LaboratoryRoom": ("1, Alchemy.class", "new EnergyCrystal().quantity(5)"),
    "levels/rooms/special/ToxicGasRoom": ("Terrain.INACTIVE_TRAP", "ToxicGasSeed.class"),
    "levels/rooms/special/MagicWellRoom": ("WaterOfAwareness.class, WaterOfHealth.class",),
    "levels/rooms/quest/vault/VaultAlternatingFireRoom": ("alternate ? 1 : 0, 2, 1",),
    "levels/rooms/secret/SecretGardenRoom": ("light.seed(",),
    "levels/rooms/secret/SecretWellRoom": ("WellWater.seed(",),
    "levels/traps/ShockingTrap": ("10, Electricity.class",),
    "levels/traps/StormTrap": ("20, Electricity.class",),
    "levels/traps/ToxicTrap": ("300 + 20 * scalingDepth()",),
    "levels/traps/ConfusionTrap": ("300 + 20 * scalingDepth()",),
    "items/potions/PotionOfPurity": ("DISTANCE", "BlobImmunity.DURATION"),
    "items/potions/PotionOfLiquidFlame": ("2, Fire.class",),
    "items/potions/PotionOfFrost": ("10, Freezing.class",),
    "items/potions/PotionOfToxicGas": ("1000, ToxicGas.class",),
    "items/potions/PotionOfParalyticGas": ("1000, ParalyticGas.class",),
    "items/potions/PotionOfLevitation": ("1000, ConfusionGas.class",),
    "items/potions/brews/BlizzardBrew": ("120, Blizzard.class",),
    "items/potions/brews/InfernalBrew": ("120, Inferno.class",),
    "items/potions/brews/ShockingBrew": ("20, Electricity.class",),
    "items/potions/exotic/PotionOfStormClouds": ("120, StormCloud.class",),
    "items/potions/exotic/PotionOfShroudingFog": ("180, SmokeScreen.class",),
    "items/potions/exotic/PotionOfCorrosiveGas": ("25, CorrosiveGas.class", "2 + Dungeon.scalingDepth()/5"),
    "items/scrolls/ScrollOfRemoveCurse": ("!item.isIdentified() && !item.cursedKnown",),
    "items/bombs/RegrowthBomb": ("10, Regrowth.class", "return 3;"),
    "items/bombs/SmokeBomb": ("40, SmokeScreen.class",),
    "items/wands/WandOfCorrosion": ("50 + 10 * buffedLvl()", "gas.setStrength(2 + buffedLvl()"),
}


def build(root):
    java = root / JAVA
    blobs = java / "actors/blobs"
    for path, markers in CHECKS.items():
        text = (java / (path + ".java")).read_text(encoding="utf-8")
        for marker in markers:
            if marker not in text:
                raise ValueError(f"Review environment rule in {path}.java: {marker}")

    rows = []

    def add(key, name, art, anchor, tags, desc, links, *sections):
        src = (blobs / (key + ".java")).read_text(encoding="utf-8")
        hits = [n for n, line in enumerate(src.splitlines(), 1) if anchor in line]
        if len(hits) != 1:
            raise ValueError(f"{key}.java: {anchor} has {len(hits)} matches")
        rows.append({
            "id": "hazard/" + key, "name": name, "group": group, "sub": group + " · 环境效果",
            "art": art, "src": f"actors/blobs/{key}.java#L{hits[0]}", "desc": desc,
            "tags": f"环境效果 {key} {tags}", "sections": sections, "links": links.split(),
        })

    group = "火焰与冰电"
    add("Fire", "火焰", "PotionOfLiquidFlame", "fire = cur[cell] - 1;",
        "地火 火场 着火 蔓延 烧草 破路障", "用液火药剂烧路障时，把瓶子砸在紧挨路障的空地上。火会沿上下左右引燃可燃物，两片草地只在斜角相接时，火势会在这里停下。",
        "i/PotionOfLiquidFlame buff/Burning trap/BurningTrap terrain/BARRICADE terrain/BOOKSHELF trap/BlazingTrap plant/Firebloom hazard/Freezing hazard/StormCloud hazard/Inferno badge/DEATH_FROM_FIRE",
        ("起火与扩散", "液火药剂在落点及周围八格的非实体格各点起 2 单位火。地火每次更新减 1，烧到邻近可燃格时会在那里点起 4 单位火，烧尽会破坏可燃地形。"),
        ("撤离路线", "地火会点燃角色、烧地面物品并使植物枯萎。同格普通冰霜可与地火抵消。即使地火已熄，仍要查看自己身上的燃烧状态。"))

    add("Inferno", "狱火", "InfernalBrew", "Fire.burn(cell);",
        "炼狱魔药 火云 大火 烈焰", "狱火会像气体一样沿空地扩散。即便周围都是石地，也要在砸下炼狱魔药前留出退路。",
        "i/InfernalBrew hazard/Blizzard hazard/Fire buff/FireImbue hazard/Blob i/PotionOfPurity",
        ("初始范围", "炼狱魔药把 9 份各 120 的狱火分给落点和周围八格，遇到实体邻格就把该份加回中心。狭窄走廊的中心会更浓。"),
        ("和普通火有什么区别", "狱火会清除同格普通火和冰霜，立刻破坏可燃地形，还能在相邻可燃格引起普通火。碰上暴雪时，两种强效环境在重叠格抵消。"))

    add("Freezing", "冰霜", "PotionOfFrost", "float turnsToAdd = Dungeon.level.water[cell]",
        "寒气 冰地 冰冻 水面 冻结", "遇到持续冰霜时先离开水面。水格每次基础增加 5 回合冻伤，旱地增加 3，冻伤累积到上限后会进一步冻结。",
        "buff/Chill buff/Frost i/PotionOfFrost trap/ChillingTrap trap/FrostTrap terrain/WATER hazard/Fire hazard/Blizzard plant/Icecap",
        ("冰霜能留多久", "冰霜药剂在落点周围 3×3 的非实体格各留下 10 单位冰霜。每次更新原地减 1，和同格普通火抵消。堆在地上的物品也会接受冰冻处理。"),
        ("冻伤和冻结", "冻伤的基础时长上限为 10。对已有冻伤、未免疫冻结的目标，达到上限时施加基础 10 回合冻结。已经冻结时每次再受冰霜作用还会追加 2 回合。"))

    add("Blizzard", "暴雪", "BlizzardBrew", "Inferno inf =",
        "冰暴魔药 暴风雪 双倍冰霜", "暴雪每次更新会在覆盖格连续处理两次冰霜。水中目标若没有抗性，一次更新就可能从正常状态变成冻结。",
        "i/BlizzardBrew hazard/Freezing hazard/Inferno terrain/WATER buff/Frost buff/BlobImmunity",
        ("冰暴魔药", "落点及八邻各分配 120 单位，实体邻格的份额归到中心。暴雪会继续扩散，离开最初九格后也要注意身后的雾区。"),
        ("覆盖顺序", "每格先清除普通火焰与冰霜。若有狱火，双方在这一格抵消，跳过这次冰冻。投掷后留意两团云边缘没有相互覆盖的部分。"))

    add("Electricity", "电场", "ShockingBrew", "private void spreadFromCell(",
        "电网 导电 水电 触电 麻痹 充能", "投雷鸣魔药前沿水面追一遍路线。电场先沿上下左右连通的水格传递强度，再处理麻痹和伤害，远处浅水也可能导电。",
        "terrain/WATER buff/Paralysis i/ShockingBrew trap/ShockingTrap trap/StormTrap hazard/StormCloud i/MagesStaff buff/BlobImmunity",
        ("持续与伤害", "电击陷阱产生 10 单位，雷暴陷阱和雷鸣魔药产生 20 单位。电量逐次减 1。未麻痹且未免疫的目标按当前电量施加麻痹，电量为奇数时另结算伤害。"),
        ("给地上的法杖充能", "电场每次会检查地面物堆顶端。若顶端是法杖或法师魔杖，尝试补充 0.333 点充能。等电场散去再回收，小心旁边的水路。"))

    add("StormCloud", "暴雨", "PotionOfStormClouds", "Dungeon.level.setCellToWater(true, cell);",
        "暴风骤雨 水汽 造水 淹陷阱 灭火", "暴风骤雨合剂可以铺水、灭普通火、移除许多陷阱。先看自己是否还要利用高草遮挡或借陷阱打怪。",
        "i/PotionOfStormClouds terrain/WATER terrain/SECRET_TRAP terrain/TRAP hazard/Electricity hazard/Freezing hazard/Fire room/ToxicGasRoom",
        ("哪些格能变成水", "初始九格各分到 120 单位水汽，实体邻格份额归到中心。扩散后可把普通地板、草、余烬等变成水，也能处理隐藏、已发现和已触发的陷阱格。特殊场景贴图可能禁止铺水。"),
        ("留心二次影响", "水会让后续电场传得更远，冰霜也更容易冻结目标。具有火焰属性且未免疫的生物每次会受到 1 加上折算深度除以 5 取整的伤害。"))

    group = "气体与烟雾"
    add("ToxicGas", "毒气", "PotionOfToxicGas", "int damage = 1 + Dungeon.scalingDepth()/5;",
        "绿色毒雾 毒气房 窒息 伤害", "毒气按所在格持续扣血。走出毒云即可避开后续环境伤害。若还在掉血，再看身上有没有中毒或酸蚀。",
        "i/PotionOfToxicGas trap/ToxicTrap room/ToxicGasRoom i/PotionOfPurity buff/BlobImmunity buff/Poison hazard/CorrosiveGas hazard/StormCloud plant/Rotberry badge/DEATH_FROM_GAS",
        ("伤害与气量分开看", "每次基础伤害为 1 加上折算深度除以 5 向下取整。折算深度 12 时每次为 3 点。砸碎毒气药剂生成 1000 单位，毒气陷阱生成 300 加 20 倍折算深度，气量主要影响扩散和持续。"),
        ("毒气金库", "喷口所在格仍是已触发陷阱时，会反复补充毒气。投净化药剂只会清理当时的气体。可以喝下净化药剂再进，或用暴雨把允许铺水的喷口变成水。"))

    add("CorrosiveGas", "腐蚀酸雾", "PotionOfCorrosiveGas", "Buff.affect(ch, Corrosion.class)",
        "腐蚀气体 酸蚀 酸雾伤害", "酸雾会反复给角色施加酸蚀。先出雾，再处理残留伤害。原地对砍会让每次扣血越来越重。",
        "buff/Corrosion i/PotionOfCorrosiveGas i/WandOfCorrosion trap/CorrosionTrap hazard/ToxicGas i/PotionOfPurity",
        ("强度由什么决定", "腐蚀酸雾合剂把九份各 25 单位的气体分到落点附近，基础强度为 2 加上折算深度除以 5 取整。酸蚀法杖在碰撞格施放 50 加 10 倍有效等级的气量，强度为 2 加有效等级。"),
        ("为什么离开后仍会受伤", "环境更新会尝试把酸蚀剩余时间补到至少 2 回合，并保留更高的伤害值。酸蚀每跳后伤害增加 1，达到折算深度除以 2 取整再加 2 的门槛后，每跳改为增加 0.5。"))

    add("ParalyticGas", "麻痹气体", "PotionOfParalyticGas", "Buff.prolong(ch, Paralysis.class, Paralysis.DURATION)",
        "麻痹毒气 定身 瘫痪", "麻痹药剂砸碎后在落点生成 1000 单位气体。先确认退路，再把气瓶扔到追兵前面。别站在窄门另一侧等它扩散过来。",
        "i/PotionOfParalyticGas buff/Paralysis i/PotionOfPurity buff/BlobImmunity hazard/StenchGas hazard/Blob",
        ("困住多久", "对未免疫目标，气体每次按麻痹的基础 10 回合刷新。角色所受麻痹可能因受伤提前结束，但只要仍在气团里，就有再次被困住的风险。"),
        ("怎样穿过去", "需要穿越时预先喝下净化药剂。若打算清出缺口，从气团外投掷净化药剂，同时留意周边剩余气体会重新扩散。"))

    add("ConfusionGas", "致眩气体", "PotionOfLevitation", "Buff.prolong(ch, Vertigo.class, 2)",
        "混乱气体 眩晕 乱走 浮空药剂", "浮空药剂喝下可飘浮，投碎则产生 1000 单位致眩气体。过深渊前要用对动作。",
        "buff/Vertigo i/PotionOfLevitation trap/ConfusionTrap terrain/CHASM i/PotionOfPurity hazard/Blob",
        ("持续刷新", "覆盖格里的目标若未免疫，每次更新会按 2 回合刷新眩晕。致眩气体陷阱的初始气量为 300 加 20 倍折算深度。"),
        ("悬崖旁先停步", "眩晕会打乱移动方向。在深渊、已发现的陷阱或火场旁，先检查相邻八格。若环境允许，优先用安全的非移动动作等状态结束。"))

    add("StenchGas", "腐臭气体", "encounter/FetidRat", "Statistics.questScores[0] -= 100;",
        "臭气 恶臭 腐臭老鼠 扣分", "腐臭老鼠受击时会在自身位置释放 20 单位臭气。它能短时间麻痹周围目标，别贴墙和它换血。",
        "quest/FetidRat encounter/FetidRat buff/Paralysis score/Ghost hazard/ParalyticGas buff/Ooze",
        ("麻痹和扣分", "每次按麻痹时长的五分之一刷新，基础为 2 回合。腐臭老鼠仍在本层时，臭气波及尚未麻痹且未免疫的英雄，会扣 100 点幽灵任务分。"),
        ("水边怎么站", "水能帮忙处理淤泥，臭气仍会扩散。让老鼠站在气团内，自己沿水边向后退，等它追上再打。"))

    add("SmokeScreen", "烟幕", "SmokeBomb", "public class SmokeScreen extends Blob",
        "烟雾 暗夜迷雾 黑烟 遮挡视线", "暗夜迷雾合剂或烟雾弹能制造遮蔽区。英雄和友军仍可看穿烟幕，多数敌人的视线会在烟幕格受阻。",
        "i/PotionOfShroudingFog i/SmokeBomb encounter/GnollGeomancer t/topic2-3 t/topic2-4 hazard/Blob",
        ("怎么铺烟", "合剂向落点和周围八格各分配 180 单位烟雾，实体邻格的份额移回中心。烟雾弹在爆炸可及格各放 40 单位，再把剩余气量补到中心。随后按通用扩散规则更新。"),
        ("谁能看穿", "视野计算对友方阵营和豺狼地卜师放行。想借烟幕撤退时，要在自己与敌人之间留出一段烟雾，并主动离开对方上次看到的位置。"))

    group = "植被与蛛网"
    add("Foliage", "花园落叶", "terrain/HIGH_GRASS", "Shadows s = Buff.affect(",
        "花园光柱 暗影融合 隐形 休息 落叶", "上锁花园和隐藏花园里的落叶区适合短暂休整。先甩开紧挨身边的敌人，再进入花园，确认已获得暗影融合。",
        "buff/Shadows room/GardenRoom room/SecretGardenRoom buff/Hunger terrain/GRASS terrain/EMBERS hazard/Fire",
        ("为什么没有隐形", "区域会持续尝试让英雄融入暗影。相邻格存在不同阵营的生物时，效果可能挂不上或提前结束。融合期间，其他条件相同时，饥饿累积速度降至平时的三分之二。"),
        ("烧过后还能用吗", "这片区域保留在原地。格子变成余烬后，等本格与周围八格的普通火都熄灭，落叶区会把余烬恢复成草地。"))

    add("Regrowth", "草木再生", "RegrowthBomb", "off[cell] > 1)",
        "再生炸弹 长草 缠绕 生长", "再生炸弹会治疗范围内的友方，同时制造一片会生草、能缠绕角色的区域。投掷前先选好落点，免得自己被困在近战范围内。",
        "i/RegrowthBomb buff/Roots terrain/HIGH_GRASS terrain/GRASS terrain/EMBERS formula/EnhanceBomb buff/BlobImmunity",
        ("地面变化", "炸弹沿可扩散通路覆盖距离 3 内的格子，每格播下 10 单位。普通地板、装饰地板和余烬能长草。当前浓度高于 9 且无人占据时可长出高草，原有草地还需检查有无植物。"),
        ("缠绕判定", "扩散后格子剩余量大于 1 时，会对未免疫的角色按 1 回合刷新缠绕。治疗和缠绕分别处理。想留退路，可把爆心放到敌人后方。"))

    add("Web", "蛛网", "Spinner", "Buff.prolong( ch, Roots.class, Roots.DURATION );",
        "矿洞蜘蛛 蜘蛛网 蛛丝 缠绕 投物 烧网", "矿洞蜘蛛能在目标区域横向布网，堵住退路。可以先扔一件便宜的物品清掉关键一格，再追击。",
        "m/Spinner buff/Roots hazard/Fire i/PotionOfPurity buff/BlobImmunity t/topic6-6",
        ("单格怎么消失", "蜘蛛向落点及两侧可通行格布网，每格初始 20 单位。蛛网保持原地，逐次减 1。存在时这格带有实体和可燃标识，重物落上去也会清除这格的网。"),
        ("踩中和破网", "未免疫的角色进入有网的格子时，网被清掉，角色获得基础 5 回合缠绕。用火处理时，先检查邻近高草、书架和地上的卷轴。"))

    group = "泉水与设施"
    add("WellWater", "井水的触发顺序", "terrain/WELL", "protected boolean affect( int pos )",
        "魔法泉水 井水 通则 井 投掷 空井", "先调查泉眼，再决定自己喝还是投入物品。两种泉水都能保留到以后用，成功触发后会留下干涸的井。",
        "hazard/WaterOfHealth hazard/WaterOfAwareness terrain/WELL terrain/EMPTY_WELL room/MagicWellRoom room/SecretWellRoom t/topic11-3",
        ("同一格先检查谁", "这是两类泉水共用的规则。英雄在泉眼上时优先尝试对英雄生效。否则检查地面物堆顶端的物品，水只在效果成功时消耗。"),
        ("不匹配的物品去哪了", "未被泉水接受的物品会弹到周围一个允许落物的格子，附近也可能有深渊。珍贵物品投出前先检查周边，尤其是隐藏泉水房。"))

    add("WaterOfHealth", "生命之泉", "Waterskin", "hero.belongings.uncurseEquipped();",
        "治疗井 生命井 祝福十字架 祛咒 水袋 饱食", "血量、饥饿和装备诅咒同时吃紧时，直接喝最划算。状态良好时，可留给未祝福的重生十字架或未装满的水袋。",
        "i/Ankh i/Waterskin i/ScrollOfRemoveCurse hazard/WellWater i/VialOfBlood i/PotionOfHealing buff/Hunger room/MagicWellRoom",
        ("自己喝", "按治疗药剂的净化清单解除中毒、流血等效果，处理已穿戴装备的诅咒，补充饱食并通常回满生命。若凝血试管触发延迟治疗，会改为逐步回复。"),
        ("投入一件物品", "可装满未满水袋、祝福普通重生十字架，或对符合祛咒条件的一件物品尝试净化。诅咒尚未查明的未鉴定装备或法杖也可能满足条件，哪怕最终没有诅咒可解，井水也会耗掉。"))

    add("WaterOfAwareness", "觉察之泉", "ScrollOfIdentify", "hero.belongings.observe();",
        "鉴定井 觉察井 揭秘 识别 装备 诅咒", "打算一次查多件装备，就穿好要鉴定的装备后再喝。只想查一件不敢穿戴的未知装备，可以直接把它扔进泉眼。",
        "i/ScrollOfIdentify i/ShardOfOblivion hazard/WellWater room/MagicWellRoom terrain/SECRET_DOOR terrain/SECRET_TRAP room/GuideExplore",
        ("装备和背包", "通常可鉴定已装备物品，背包里的可装备物和法杖则会显示诅咒情况。遗忘碎片关闭被动鉴定时，部分已装备物品会变为可手动鉴定。"),
        ("趁感知还在看地图", "会揭示本层带隐藏标识的地形，包括暗门和隐藏陷阱。另有 2 回合感知，照亮各物堆及其周围八格。若改为投物鉴定，则只对投入的未鉴定物品生效。"))

    add("Alchemy", "炼金釜的使用条件", "terrain/ALCHEMY", "return Notes.Landmark.ALCHEMY;",
        "炼金实验室 炼金房 炼金锅 设备 炼金工具箱", "炼金釜在地图上作为固定设施保留，靠近到相邻格即可打开。缺能量时先翻找房里的能量水晶。",
        "room/LaboratoryRoom terrain/ALCHEMY i/EnergyCrystal i/AlchemistsToolkit i/AlchemyPage formula/SeedToPotion room/GuidePit t/topic6-5",
        ("为何点了没反应", "距离超过 1 格时，英雄会先尝试靠近。若已经相邻，检查身上的炼金工具箱是否正提供受诅咒的效果，它会阻止进入炼金界面。"),
        ("实验室还会放什么", "常规炼金实验室生成 5 枚能量水晶，另安排 1～2 次额外奖励。若还有未收录的炼金指南页，符合章节进度时还会补放书页。"))

    add("SacrificialFire", "献祭之火", "terrain/PEDESTAL", "public void sacrifice( Char ch )",
        "献祭祭坛 献祭房 祭品 诅咒武器", "引怪到火焰本格或周围八格，在它获得印记后再打出最后一击。敌人带着印记跑出范围，击杀时也可能失去这次献祭。",
        "room/SacrificeRoom terrain/PEDESTAL i/ScrollOfRemoveCurse encounter/Mimic encounter/Statue m/Swarm badge/DEATH_FROM_SACRIFICE",
        ("需要献祭几只", "祭坛需求为 6 加上 4 倍楼层数。普通有经验值的敌人贡献为基础经验值加 1，再随机乘 2 或 3。石像和宝箱怪改用楼层数加 1 作为乘算前的数值。"),
        ("印记和距离", "印记基础持续 2 回合。角色死亡并移除印记时，会再次检查死亡位置周围是否有火。少量生命的敌人可以先引到位，等印记出现再出手。"),
        ("拾取前留意", "满足需求后祭火熄灭。常规奖励为带已知诅咒的武器，可事先留一张祛咒卷轴。若挑战规则屏蔽所抽武器，则改为金币。"))

    group = "特殊与通则"
    add("Blob", "气体怎样扩散", "PotionOfPurity", "int value = sum >= count",
        "环境通则 气量 浓度 扩散 地面效果 净化药剂", "同样一瓶毒气，砸在窄道和砸在大厅，散去时间可能不同。瓶中标注的初始气量要分配到许多格子里。",
        "hazard/ToxicGas hazard/ConfusionGas i/PotionOfPurity buff/BlobImmunity hazard/Fire hazard/Electricity hazard/WellWater",
        ("常规气体", "每次更新按当前格与可参与扩散的上下左右非实体邻格求整数平均，再减 1，最低为 0。实体格阻断普通扩散，拐角处的气体仍可沿通路绕行。"),
        ("哪些效果要单独查", "火焰沿可燃物蔓延，电场沿水传递，普通冰霜和蛛网原地衰减，泉水可以长时间保留。遇到这几类要按各自的更新规则判断。"),
        ("喝净化还是扔净化", "喝下净化药剂可获得基础 20 回合净化屏障。投掷会清理落点沿非实体格可达、距离 3 内的指定环境效果。附近的气团和持续喷口仍可能重新覆盖这里。"))

    add("GooWarn", "粘咕的黑暗能量预警", "Goo", "public class GooWarn extends Blob",
        "蓄力 旧特效 黑暗能量 粘咕警告", "粘咕开始蓄力时，先算自己能否退到距离 3 的位置。最终重击可打到距离 2 的目标，第一圈提示出现时就该选退路。",
        "t/topic13-1 score/Goo challenge/STRONGER_BOSSES t/topic2-8",
        ("普通与强化首领", "通常先显示一圈，再扩大到两圈。开启「绝命头目」挑战后，粘咕会直接进入第二段。重击还要检查双方之间的攻击路径，躲到实体墙后比在空地上只隔两格稳妥。"),
        ("旧版显示逻辑", "GooWarn 保留的是早期预警特效代码。v4.0.4 的范围提示由 GooSprite 绘制，出招由粘咕自身判断。清理地面气体不会取消这次蓄力。"))

    add("VaultFlameTraps", "宝库周期火阵", "Firebomb", "if (afterTriggerCooldowns[i] > -1)",
        "宝库火焰陷阱 交替火阵 火径 脉冲 机关", "宝库里的火阵按格子各自的计时反复喷火。先在边缘观察一轮，确认下一步的落脚点，别只看脚下当前有没有火。",
        "room/VaultAlternatingFireRoom room/VaultFlamePathRoom room/VaultFlamesTreasureRoom quest/VaultScore score/Imp buff/Burning buff/BlobImmunity hazard/Fire",
        ("看懂交替火阵", "交替火阵房绕开中央基座，其他机关格交错设置初始计时。每格按 2 次更新一个周期、每次喷火持续 1 次更新运行。宝库其他房间可设置不同参数。"),
        ("火焰与扣分", "喷火会烧地面物品、使植物枯萎，并尝试点燃目标 4 回合。火阵与扫描、解离哨卫共用两次免扣机会，之后每次触发惩罚扣 100 任务分。挡住燃烧仍要留意机关本身的扣分判定。"))

    ids = {r["id"] for r in rows}
    expected = {"hazard/" + p.stem for p in blobs.glob("*.java")}
    if ids != expected or len(rows) != len(ids):
        raise ValueError(f"Review v4.0.4 blob coverage: {ids ^ expected}")
    if Counter(r["group"] for r in rows) != GROUPS:
        raise ValueError("Unexpected environment categories")
    for row in rows:
        links = row["links"]
        if row["id"] in links or len(set(links)) != len(links):
            raise ValueError(f"Duplicate link or self-reference in {row['id']}")
        if any(k.startswith("hazard/") and k not in ids for k in links):
            raise ValueError(f"Unknown hazard in {row['id']}")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Shattered Pixel Dungeon v4.0.4 checkout")
    parser.add_argument("--check", action="store_true", help="verify without rewriting")
    args = parser.parse_args()
    rows = build(args.source)
    target = DATA / "hazards.json"
    content = json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if target.read_text(encoding="utf-8") != content:
            raise SystemExit("hazards.json is stale — regenerate and review the changes")
    else:
        target.write_text(content, encoding="utf-8")
    print("HAZARD_DATA", len(rows), "records,", sum(len(r["links"]) for r in rows), "links OK")
