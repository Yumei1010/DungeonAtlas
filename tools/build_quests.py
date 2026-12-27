"""Generate the v4.0.4 quest walkthroughs and verify their Java references.

Run python3 tools/build_quests.py /path/to/shattered-pixel-dungeon [--check].
Upstream 2c0f83b57a248008c7db2c54f41c8f2a39c03475, GPL-3.0-or-later.
The prose below is editorial. Anchors must match exactly once in the named file.
"""

import argparse
from collections import Counter
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
JAVA = Path("core/src/main/java/com/shatteredpixel/shatteredpixeldungeon")
MOBS = "actors/mobs/"
NPC = MOBS + "npcs/"
ESCAPE = "items/quest/EscapeCrystal"
FINAL = "levels/rooms/quest/vault/VaultFinalRoom"
SMITH = "windows/WndBlacksmith"

# A second source can decide a reward or penalty away from its main entry point.
# Check these dependencies too, so a change prompts a review of the copy.
RULES = {
    "levels/SewerLevel": ("Ghost.Quest.spawn( this, roomExit );",),
    "levels/PrisonLevel": ("Wandmaker.Quest.spawnWandmaker(this, roomEntrance);",),
    "levels/SewerBossLevel": ("initRooms.add(new RatKingRoom());",),
    "levels/rooms/secret/RatKingRoom": ("entrance.set( Door.Type.HIDDEN );", "r instanceof SewerBossEntranceRoom"),
    "levels/rooms/quest/MassGraveRoom": ("entrance.set(Door.Type.BARRICADE)", "new PotionOfLiquidFlame()"),
    "levels/rooms/quest/RotGardenRoom": ("int maxLashers = 6;",),
    "levels/rooms/quest/RitualSiteRoom": ("level.addItemToSpawn(new CeremonialCandle());",),
    "levels/CavesLevel": ("Blacksmith.Quest.start();",),
    "levels/MiningLevel": ("Blacksmith.Quest.complete();",),
    "levels/CityBossLevel": ("if (Imp.Quest.earnedShop())",),
    "levels/VaultLevel": ("Math.min(1, (seen*1.25f)/total)",),
    "actors/blobs/StenchGas": ("Statistics.questScores[0] -= 100;",),
    "actors/blobs/VaultFlameTraps": ("Imp.Quest.hazardFreebies--;",),
    "Rankings": ("i instanceof CorpseDust && Statistics.deepestFloor >= 10", "Statistics.questScores[1] = 2000;"),
    "items/artifacts/DriedRose": ("!Ghost.Quest.completed()",),
    "items/wands/Wand": ("if (Random.Int(3) == 0)", "if (Random.Int(5) == 0)"),
    "items/quest/VaultBeacon": ("teleportToLocation(hero, Dungeon.level.entrance())",),
    "items/weapon/Weapon": ("level() >= 6 && Random.Float(10) < Math.pow(2, level()-6)",),
    "items/armor/Armor": ("level() >= 6 && Random.Float(10) < Math.pow(2, level()-6)",),
    "windows/WndSadGhost": ("Dungeon.level.drop( reward, ghost.pos )",),
    "windows/WndWandmaker": ("questItem.detach(", "Dungeon.level.drop( reward, wandmaker.pos )"),
    MOBS + "Elemental": ("Statistics.questScores[1] -= 200;", "Statistics.questScores[1] += 2000;"),
    MOBS + "RotLasher": ("Statistics.questScores[1] -= 100;",),
    MOBS + "CrystalGuardian": ("Dungeon.level.distance(pos, m.pos) <= 8",),
    MOBS + "GnollGuard": ("if (hasSapper()) dmg /= 4;",),
    NPC + "VaultTokenDoor": ("tokens.quantity() >= 10", "tokens.detachAll("),
    NPC + "VaultSentry": ("Imp.Quest.hazardFreebies--;",),
    NPC + "VaultLaser": ("Imp.Quest.hazardFreebies--;",),
    NPC + "Imp": ("hazardFreebies = 2;", "score >= 1000", "Statistics.questScores[3] += score;"),
    NPC + "Blacksmith": ("favor += Math.min(2000, gold.quantity()*50);", "if (favor >= 2500)", "if (bossBeaten) favor += 1000;"),
    NPC + "Ghost": ("Statistics.questScores[0] += 1000;", "type = Dungeon.depth-1;"),
    NPC + "Wandmaker": ("Statistics.questScores[1] += 2000;",),
    ESCAPE: ("score = (score/50)*50;", "score += (int) (750 * (ch.HP/(float)ch.HT));", "w.upgrade(preserve.level()-1);"),
    FINAL: ("level.drop(new ImpStatue(), treasureSpots.remove(3));",),
    SMITH: ("500 + 1000*Blacksmith.Quest.reforges", "1000 + 1000*Blacksmith.Quest.upgrades", "item.level() < 2;"),
}


def build(root):
    contents = {}

    def read(path):
        if path not in contents:
            contents[path] = (root / JAVA / (path + ".java")).read_text(encoding="utf-8")
        return contents[path]

    for path, markers in RULES.items():
        for marker in markers:
            if marker not in read(path):
                raise ValueError(f"Review quest rule in {path}.java: {marker}")

    rows = []

    def add(key, name, art, path, anchor, tags, desc, links, *sections):
        lines = [n for n, line in enumerate(read(path).splitlines(), 1) if anchor in line]
        if len(lines) != 1:
            raise ValueError(f"{path}.java: {anchor} has {len(lines)} matches")
        rows.append({
            "id": "quest/" + key, "name": name, "sub": group + " · " + line_name,
            "art": art, "desc": desc, "group": group, "src": f"{path}.java#L{lines[0]}",
            "tags": f"任务 委托 攻略 {line_name} {key} {tags}",
            "sections": sections, "links": links.split(),
        })

    group, line_name = "下水道", "悲伤幽灵"
    add("Ghost", "悲伤幽灵的委托", "encounter/Ghost", NPC + "Ghost", "type = Dungeon.depth-1;",
        "幽灵任务 鬼魂 出口 2层 3层 4层", "第 2～4 层中有一层会出现幽灵，去往下一层的楼梯附近找它。先与它交谈，再回到本层已经搜过的区域找目标。",
        "quest/FetidRat quest/Trickster quest/GreatCrab quest/GhostReward encounter/Ghost room/GuideSewers score/Ghost t/topic10-3",
        ("按楼层认目标", "第 2 层找腐臭老鼠，第 3 层找豺狼诡术师，第 4 层找巨钳螃蟹。目标随任务层确定，每局只需要对付其中一只。"),
        ("先谈再找", "对话时才会尝试在本层挑选刷新格。若四周拥挤且没弹出委托，先清场再对话。击败目标后，听到幽灵召唤就回出口房领奖。"),
        ("计分和领奖", "击败目标时计入 1000 点基础任务分，战斗失误会扣分。想用干枯玫瑰召唤幽灵，还需回去选完装备。"))

    add("FetidRat", "腐臭老鼠怎样避开淤泥", "encounter/FetidRat", MOBS + "FetidRat", "Buff.affect(enemy, Ooze.class)",
        "老鼠 2层 黏液 恶臭 水", "第 2 层。找一片有退路的浅水，把水格留给自己，沿水边打，别被堵在单格水坑里。",
        "encounter/FetidRat buff/Ooze terrain/WATER quest/Ghost buff/Paralysis buff/Levitation quest/GhostReward",
        ("站水的好处", "老鼠命中后有 1/3 概率附加淤泥。触发时若英雄脚下是旱地，任务分再减 50。清洗淤泥还要求接触水面，飘浮时要留意。"),
        ("为什么还要移动", "它受到攻击、触发防御处理时会在自身位置放出恶臭气体。老鼠仍在场时，臭气让英雄新陷入麻痹会扣 100 分。先从远处出手，等它走出气团再接战，侧后方留一格可退的水面。"))

    add("Trickster", "豺狼诡术师怎样断连击", "encounter/GnollTrickster", MOBS + "GnollTrickster", "if (combo >= 1)",
        "豺狼诡术师 3层 毒镖 追击", "第 3 层。先撤到门后或拐角，等诡术师调整位置。贴到身边后，尽量把它逼向死角。",
        "encounter/GnollTrickster quest/Ghost buff/Poison buff/Burning t/topic2-5 quest/GhostReward",
        ("别隔空换血", "诡术师只对非相邻目标射击。它命中后会累积连击，越来越容易造成中毒，连击高时还可能点燃目标。"),
        ("重置时点", "同一轮连击中从第 2 次命中起，每次减 50 分。等它改用寻路动作才会重置计数，单靠一次闪避仍有风险。"))

    add("GreatCrab", "巨钳螃蟹怎样破防", "encounter/GreatCrab", MOBS + "GreatCrab", "src instanceof Wand || src instanceof ClericSpell",
        "大螃蟹 4层 格挡 伏击", "第 4 层。引它穿门，借丢失视野的空档打一击。看到格挡提示就换位置，下一扇门比原地多砍一刀更有用。",
        "encounter/GreatCrab quest/Ghost t/topic2-5 buff/Invisibility buff/Paralysis quest/GhostReward",
        ("格挡条件", "它清醒、未麻痹且已看见当前目标时，会挡住这个目标的常规攻击。当前目标为英雄时，法杖和牧师法术的直接伤害也可能被挡。"),
        ("其他办法", "隐形、麻痹可绕开对应检查。也可以用持续地面效果消耗它。英雄每触发一次对应格挡，扣 50 点任务分。"))

    add("GhostReward", "幽灵奖励选武器还是护甲", "DriedRose", NPC + "Ghost", "int wepTier = Random.chances",
        "装备二选一 幽灵奖励 阶级 等级 玫瑰", "两件装备的阶级分别抽取，升级数却用同一次结果。面对眼下就能穿的链甲和还用不了的高阶武器，先比较力量缺口。",
        "quest/Ghost i/DriedRose encounter/GhostHero i/ParchmentScrap t/topic3-2 t/topic4-5",
        ("两次抽阶，一次抽级", "武器、护甲各有 50%、30%、15%、5% 机会落在二、三、四、五阶。共用的升级数也按这组概率依次落在 +0、+1、+2、+3。"),
        ("确认前看什么", "附魔与刻印共用一次判定，基础概率 20%，受残魔余卷影响。奖励确认后才应用对应词条并鉴定。先看武器攻速、覆盖距离与护甲阶级，取消预览可换看另一件。"),
        ("背包满了", "确认后幽灵会离开，放不下的奖励会落在幽灵脚下。捡起后再下楼。"))

    group, line_name = "监狱", "老杖匠"
    add("Wandmaker", "老杖匠的三种委托", "encounter/Wandmaker", NPC + "Wandmaker", "type = Random.Int(3)+1;",
        "杖匠任务 老法师 7层 8层 9层", "第 7～9 层中有一层会在入口房间遇到老杖匠。看他要的材料就能判断本层要进哪种任务房。",
        "quest/CorpseDust quest/Ritual quest/Rotberry quest/WandReward encounter/Wandmaker room/GuidePrison score/Wandmaker t/topic10-3",
        ("三种分支各占 1/3", "尸尘在路障后的集体墓穴。元素余烬要凑齐四支仪式蜡烛。腐莓之种要进锁门后的花园，尤其要保护核心免遭火烧。"),
        ("交付前核对材料", "先完成介绍对话。对应材料在身上时再次交谈，可预览两支法杖。余烬与腐莓分支在打倒目标时已经结算基础分，保留材料仍会放弃这次换杖机会。"))

    add("CorpseDust", "拾起尸尘后怎样脱身", "CorpseDust", "items/quest/CorpseDust", "int powerNeeded = Math.min(49",
        "怨灵 尸尘任务 集体墓穴 死灵法师", "先清空通往入口的路。烧掉墓穴路障，处理骷髅，翻找遗骸。最后再拾尸尘，沿清好的路线找杖匠。",
        "i/CorpseDust encounter/DustWraith room/MassGraveRoom quest/Wandmaker i/PotionOfLiquidFlame m/Skeleton quest/WandReward",
        ("怨灵从哪里来", "拾取后普通物品操作被锁住。场上已有 n 只尸尘怨灵时，下一只需要积累 (n+1)² 点能量，上限 49。默认视距 8 时，生成位置须在视野内且距英雄至少 4 格。"),
        ("交付与扣分", "确认领取法杖后，尸尘移除、召唤停止，本层尸尘怨灵随之消散。交付加 2000 分。每只怨灵对英雄发起的第 2、3 次攻击各扣 100，闪避也计。"),
        ("刻意保留尸尘", "若把尸尘带到结算，最深到过第 10 层或更深，首次统计背包价值时会把这条任务分直接设为 2000。一路携带仍有怨灵风险。"))

    add("Ritual", "四支仪式蜡烛怎么摆", "CeremonialCandle", "items/quest/CeremonialCandle", "private static void checkCandles()",
        "仪式法阵 余烬 火元素 召唤 十字", "以仪式图案中心为准，正上、正右、正下、正左相邻四格各放一支，中心和四个斜角留空。",
        "i/CeremonialCandle room/RitualSiteRoom encounter/NewbornFireElemental i/Embers quest/Wandmaker buff/Burning quest/WandReward",
        ("没有召唤出来", "四支蜡烛散在任务层。丢下或投掷时会检查每个落点，放对的蜡烛会自行点亮。确认四个格子都有亮起的蜡烛，检查是否把多支叠在了一格。"),
        ("最后一支放下前", "先选好退路。新生火焰元素蓄力后会点燃瞄准点周围 3×3 内的非实体格。水格仍会被波及，离开标记范围更可靠。"),
        ("拿余烬", "英雄被蓄力火焰击中一次扣 200 分。敌对的新生火焰元素死亡时加 2000 分并掉落元素余烬，捡起后回到入口。"))

    add("Rotberry", "腐莓核心为什么没掉种子", "Rotberry.Seed", MOBS + "RotHeart", "if (src instanceof Burning)",
        "腐莓种子 烧毁 腐莓核心 毒气 花园", "避免引火进花园。核心被燃烧效果摧毁会跳过正常死亡流程，连同种子和 2000 点任务基础分一起损失。",
        "encounter/RotHeart encounter/RotLasher room/RotGardenRoom i/Rotberry.Seed quest/Wandmaker plant/Rotberry formula/CookFruit-Rotberry i/IronKey quest/WandReward",
        ("从高草间绕行", "用铁钥匙进入，留意看不见的侧边格。花园最多布置 6 株触手，生成时会留出绕行路线。触手对英雄每发起一次攻击扣 100 分，失去相邻敌人时还会回血。"),
        ("找到核心后", "用非燃烧攻击集中处理核心。它挨打会释放毒气，周围空格越多，气量越大。留好撤离路线。核心毁灭会清除剩余触手，等毒气散开再取种子。"),
        ("换杖或留种", "正常击杀时就计入基础分。若要换杖，保留种子原样交付。若打算用无味果烹饪腐朽果，先确认愿意放弃法杖。"))

    add("WandReward", "老杖匠的两支法杖怎么选", "WandOfFrost", NPC + "Wandmaker", "while (wand2.getClass() == wand1.getClass())",
        "法杖奖励 二选一 诅咒 充能", "两支法杖种类必定不同，各自保留随机初始等级，解除诅咒后再升一级。优先补当前最缺的战术手段。",
        "quest/Wandmaker t/topic8-3 t/topic8-4 i/WandOfBlastWave i/WandOfFrost hero/MAGE",
        ("会拿到几级", "按普通法杖的初始等级分布，每支奖励为 +1、+2、+3 的概率分别是 10/15、4/15、1/15。两支等级可以不同。"),
        ("决定留下哪支", "已有稳定近战输出时，可优先考虑击退或冻伤。常被远程怪压制时，注意射程和掩体。确认后会消耗任务材料并鉴定奖励，背包装不下时法杖落在杖匠脚下。"))

    group, line_name = "矿洞", "巨魔铁匠"
    add("Blacksmith", "巨魔铁匠与矿井", "encounter/Blacksmith", NPC + "Blacksmith", "type = Random.IntRange(1, 2);",
        "铁匠任务 矿洞 黑铁 矿坑 12层 13层 14层", "第 12～14 层中有一层会出现铁匠铺。先接委托拿镐子，再从铺内入口下矿。水晶与豺狼两条路线随机选一条。",
        "quest/CrystalMine quest/GnollMine quest/Favor quest/Reforge quest/Smithing encounter/Blacksmith room/BlacksmithRoom room/GuideMine i/Pickaxe score/Blacksmith",
        ("入口没有反应", "对话后检查背包，满包时镐子会掉在英雄脚下。首次下矿和离矿时都要随身携带。这个版本只会抽到水晶或豺狼矿井。"),
        ("下矿前先想好目标", "只准备重铸一次，10 块暗金矿就够。想付两次重铸，单靠采矿要 40 块。若要用满 3000 人情，则还得打败支线首领。"),
        ("出口就是结算点", "在矿井出口确认返程，会一并交还镐子和全部暗金矿，结束这次采矿。先核对矿石数和首领状态，回到铁匠铺再选服务。"))

    add("CrystalMine", "水晶矿井怎么敲尖塔", "encounter/CrystalSpire", MOBS + "CrystalSpire", "int dmg = p.damageRoll(CrystalSpire.this);",
        "水晶尖塔 矿洞守卫 尖刺 镐子", "镐子留在背包里，贴近尖塔并与它互动。尖塔只认镐子伤害，换上高阶近战武器也不会提高敲塔伤害。",
        "encounter/CrystalSpire encounter/CrystalGuardian encounter/CrystalWisp i/Pickaxe quest/Blacksmith quest/Favor room/MineGiantRoom terrain/MINE_CRYSTAL",
        ("先留躲避空间", "镐子本身的等级和强化方向会影响敲击。第 1 下出现警告，第 3 下正式惊动尖塔。动手前清出侧面的移动空间，预留下一次躲尖刺的位置。"),
        ("借尖刺拖住守卫", "守卫被打空血会倒下恢复。尽量把它留在预警格中，自己先撤。尖刺对守卫额外造成 12 点伤害并施加残废。英雄被尖刺击中会扣 100 点任务分。"),
        ("绕开路上的守卫", "水晶守卫向英雄发起攻击时，若守卫周围 8 格内没有受损尖塔，另扣 100 分。避开追兵能保分，打碎尖塔仍可完整获得首领奖励。"))

    add("GnollMine", "豺狼矿井怎么拆岩甲", "encounter/GnollGeomancer", MOBS + "GnollGeomancer", "int dmg = p.damageRoll(GnollGeomancer.this);",
        "豺狼地卜师 豺狼工兵 投石 岩石护甲 落石", "看到工兵连着地卜师，先打工兵。连线解除后，贴身用镐子敲碎岩甲，再用自己的常规武器输出。",
        "encounter/GnollGeomancer encounter/GnollSapper encounter/GnollGuard i/Pickaxe quest/Blacksmith quest/Favor room/MineLargeRoom terrain/MINE_BOULDER",
        ("先处理外围", "与工兵相连的守卫只承受约四分之一伤害，地卜师有工兵保护时更会免伤。清掉外围工兵，再去惊动地卜师，后半场追击会轻松许多。"),
        ("重新接近的时机", "地卜师有 150 点生命，按三段处理。跨过血线会凿穿岩石突进并获得 25 点新岩甲。先看它冲向哪一片矿室，再检查工兵连线。"),
        ("预警格优先", "投石会沿线路飞来，落石则覆盖一片区域。先移出标记，再补最后一下。英雄被对应岩石攻击击中会扣 100 点任务分。"))

    add("Favor", "暗金矿能换多少人情", "DarkGold", NPC + "Blacksmith", "favor += Math.min(2000, gold.quantity()*50);",
        "铁匠人情 取回镐子 金币 3000 2500", "每块暗金矿给 50 人情，40 块封顶。击败水晶尖塔或豺狼地卜师另给 1000。人情总额最高 3000。",
        "quest/Reforge quest/Smithing i/DarkGold i/Pickaxe quest/Blacksmith room/MineSecretRoom badge/TAKING_THE_MICK i/Gold score/Blacksmith",
        ("免费取回镐子的门槛", "结算时有 2500 人情即可免费取回。刚好打败首领又带回 30 块矿石就够。若只挖矿，哪怕带回 40 块也要留 250 人情赎镐子。"),
        ("三档预算", "1000 可直接升级一次，也可重铸和硬化各一次。2000 可重铸两次，或选一次锻造。3000 可先直接升级，再重铸两次。"),
        ("别急着换钱", "剩余人情能一次性按 1 比 1 换金币。确认前先检查还想不想取回镐子。战斗失误影响排行榜任务分，兑换服务按交付时结算的人情计算。"))

    add("Reforge", "重铸的顺序和保留项", "Pickaxe", SMITH, "if (btnItem1.item().trueLevel() >= btnItem2.item().trueLevel())",
        "铁匠强化 合成 装备合并 重铸保留 附魔 刻印", "两件同款、已鉴定、无诅咒且可升级的装备，保留真实等级较高的那件并升一级。两件同级时，把想留的放在第一格。",
        "quest/Favor quest/Smithing i/ScrollOfIdentify i/ScrollOfRemoveCurse i/BrokenSeal badge/ITEM_LEVEL_1 quest/Blacksmith t/topic3-2",
        ("词条怎么选", "重铸会保留主件已有的正面附魔或刻印。另一件整件消耗，副件护甲上的破损纹章会掉在脚边。若喜欢的词条在低等级那件上，调整左右位置仍会消耗低等级装备。"),
        ("先升级还是先重铸", "直接升级要求当前等级低于 +2，首次花 1000。重铸首次 500、第二次 1500。已有 +1 主件和两件 +0 同款时，先花 1000 到 +2，再重铸两次到 +4。"),
        ("为什么格子是灰的", "检查两件装备是否同一具体种类，是否各自已鉴定并解除诅咒。相同阶级的不同武器无法配对，两格也要放两个独立物品。"))

    add("Smithing", "铁匠硬化和锻造怎么选", "StoneOfEnchantment", SMITH, "int hardenCost = 500 + 1000*Blacksmith.Quest.hardens;",
        "硬化 锻造 打造 武器 升级 人情", "有满意的主力词条、接下来还要连续升级，就考虑硬化。装备缺口大且手里有 2000 人情，再考虑从四件随机装备中挑一件。",
        "quest/Favor quest/Reforge i/ParchmentScrap i/StoneOfEnchantment i/ScrollOfUpgrade t/topic9-6 quest/Blacksmith",
        ("硬化保护多久", "硬化首次 500，第二次 1500。选已鉴定、无诅咒、可升级且尚未硬化的武器或护甲。已有词条时，普通升级优先消耗硬化保护。升级前为 +6、+7、+8、+9、+10 及以上时，失去保护的概率依次为 10%、20%、40%、80%、100%。"),
        ("锻造的四个选项", "固定花费 2000，候选为两件不同种类的近战武器、一件投掷武器和一件护甲。四件共用一次升级数抽取，+0、+1、+2、+3 依次占 30%、45%、20%、5%。"),
        ("隐藏词条", "锻造候选会清除初始诅咒与词条。附魔或刻印另有 30% 基础概率，受残魔余卷影响，确认领取时才附加。"))

    group, line_name = "矮人都市", "小恶魔"
    add("Imp", "小恶魔与矮人宝库", "encounter/Imp", "levels/CityLevel", "crystal.storeHeroBelongings(Dungeon.hero);",
        "小恶魔任务 矮人徽记 换装 宝库 17层 18层 19层", "第 17～19 层中有一层会出现小恶魔的宝库入口。新开局先和他交谈，再确认进入支线。旧攻略里在主路刷武僧或魔像交徽记的流程只对应旧存档。",
        "quest/VaultMirror quest/VaultFinal quest/VaultScore quest/VaultLoot encounter/Imp room/AmbitiousImpRoom room/GuideVault quest/VaultElemental quest/ImpShop score/Imp",
        ("进门前", "英雄会回复生命，原有装备、背包、金币和能量暂存。入场时拿到布甲和逃脱棱晶，先在附近找武器与食物。若正处于返程挑战或遗失背包状态，入口会被锁住。"),
        ("给自己定个目标", "想开商店，把宝库基础分做到 1000。想带走高等级装备，先从守卫身上收集 10 枚矮人徽记开门，再击败巨型元素，取回黑曜石雕像。"),
        ("两件传送道具", "宝库信标可把你送回宝库入口，成功后消耗。真正撤出要使用逃脱棱晶，确认撤离后本局宝库任务就结束了。"))

    add("VaultMirror", "徽记门和镜中装备", "DwarfToken", NPC + "VaultMirror", "public void createReward(HeroClass cls)",
        "十枚徽记 代币 矮人徽记 镜子 宝库镜像", "击败宝库内的守卫并捡起掉落的矮人徽记。凑足 10 枚与门互动，确认后交出全部徽记。记得去镜子前领取职业装备。",
        "i/DwarfToken room/VaultTokensRoom quest/VaultFinal quest/Imp encounter/VaultSkeleton encounter/VaultGolem i/BrokenSeal i/MagesStaff i/CloakOfShadows i/SpiritBow i/Greatsword i/HolyTome",
        ("战士、法师、盗贼", "战士得到带随机刻印的 +1 破损纹章。法师得到附魔的 +3 法师魔杖。盗贼得到 +8 暗影斗篷。"),
        ("女猎手、决斗家、牧师", "女猎手得到附魔灵能弓。决斗家得到带附魔的 +3 镜中巨剑，这把巨剑属于独特物品。牧师得到 +8 神圣法典。"),
        ("领取与带出分开看", "每次宝库探索只能领取一次。若背包装满，镜中装备会落在脚下。撤离时另按奖励档与独特物品规则选择，特别留意法师魔杖的转换。"))

    add("VaultFinal", "宝库终室何时锁门", "ImpStatue", FINAL, "if (distance <= 3)",
        "元素首领 终点房 警告 准备 黑曜石雕像", "以终室深处锁门为参照，横向和纵向距离取较大值。距离 4 格时会发出最后警告，进入 3 格内通常就会封场并召出巨型元素。",
        "quest/VaultElemental quest/VaultLoot room/VaultFinalRoom i/ImpStatue quest/VaultMirror quest/VaultScore quest/Imp",
        ("准备提示怎么看", "接近到 10 格内时会检查镜中奖励和行囊。推荐备齐 +2 或更高的近战武器、投掷武器、护甲与法杖。提示只供参考，若还缺应对某种形态的武器，先回头补齐。"),
        ("法师的提示有例外", "该版本会把至少 +2 且已经灌注的法师魔杖算在护甲检查项。即使看到准备充分的提示，也要亲自查看身上穿的护甲。"),
        ("打完再向里走", "巨型元素倒下后门会打开。七个奖励位中，正中固定摆着黑曜石雕像。先拾取雕像，再挑战利品，最后用棱晶离开。"))

    add("VaultElemental", "巨型元素三形态换武器", "encounter/VaultBossElemental", MOBS + "quest/vault/VaultBossElemental", "int hpBracket = HT / 5;",
        "宝库巨型元素 弱点 火焰 冰霜 电击 破防", "火形态用投掷，冰形态用近战，电形态用魔法。把三种手段放进快捷栏，盯紧切换形态后的第一击。",
        "encounter/VaultBossElemental quest/VaultFinal quest/VaultLoot quest/VaultScore room/VaultFinalRoom quest/Imp",
        ("每 120 点一段", "巨型元素有 600 点生命。跨过一段血线且仍存活时会切换形态。造成伤害还会推进它的特殊攻击和场地攻击，爆发前给自己留一条退路。"),
        ("打对加 10，打错降至约 1/4", "火形态怕英雄投掷，抗指定魔法。冰形态怕英雄近战，抗投掷。电形态怕指定魔法，抗近战。魔法认原作抗魔列表中的伤害来源。"),
        ("法杖充能也受影响", "用被抵抗的法杖或牧师法术攻击火形态会加快敌方出招。用对应魔法打电形态可获得额外伤害，法杖或牧师法术命中弱点还会为法杖补充部分充能。"))

    add("VaultScore", "宝库评分与提前撤离", "EscapeCrystal", ESCAPE, "score += (int) (750 * (ch.HP/(float)ch.HT));",
        "逃脱棱晶 宝库得分 提前离开 1000分 商店门槛", "身上有黑曜石雕像直接得 4000。还没拿到时，可以在安全位置打开逃脱棱晶，先看奖励提示，再决定是否继续。",
        "quest/VaultLoot quest/ImpShop i/EscapeCrystal room/GuideEscape i/VaultBeacon quest/VaultFinal score/Imp quest/Imp",
        ("没打首领也能开商店", "看过可发现地格的 40% 就能拿 500 探索分。此时有 5 枚徽记再加 500，合计正好 1000。探索贡献最高 1000，徽记每枚 100、最多 1000。已开徽记门时，徽记项直接按 1250 计。"),
        ("元素分看剩余生命", "尚未召出计 0。它仍在场时，取 750 × 剩余生命占比的整数部分。打到半血只算 375，彻底击败后计 750。以上各项相加，向下取到 50 的倍数。"),
        ("领奖分和排行榜分", "例如满探索、门已开、元素半血，合计 2625，结算为 2600。扫描哨卫、解离哨卫和火焰陷阱共用两次免扣额度，后续每次从排行榜任务分扣 100 分。带出档位和开店资格仍看宝库基础分。"))

    add("VaultLoot", "宝库里哪件值得带走", "VaultBeacon", ESCAPE, "boolean itemSelectable(Item item)",
        "棱晶带出 物品等级 法杖 拆纹章 奖励", "离开时只选一件。想保住 +3 或更高的普通装备，先拿到黑曜石雕像。想带消耗品，则只会从一叠中保留一个。",
        "quest/VaultScore quest/VaultFinal i/EscapeCrystal i/ImpStatue i/BrokenSeal i/MagesStaff quest/VaultMirror quest/Imp",
        ("奖励门槛", "不足 50 分还要继续探索。50～249 可空手撤离，250～499 可选普通消耗品。500、1000、2000 分起，普通装备的等级上限依次为 +0、+1、+2。4000 分开放更高等级，独特物品仍受限。"),
        ("终室装备怎么比较", "五阶武器为 +2～+4，四阶武器为 +3～+5，一近战一投掷，均有附魔。板甲、戒指和法杖的等级在 +2～+4 之间。若神器池已空，神器位置会改放另一种戒指。"),
        ("两种多放宽一级的装备", "500～3999 分时，附纹章的护甲与已灌注的法师魔杖可比普通上限高一级。离开时会拆下纹章并保留刻印。法师魔杖还原为灌注的法杖，等级减一。"),
        ("回到主路", "棱晶会恢复原来的背包、金币与能量。若原背包装满，去小恶魔附近地面找所选奖励。"))

    add("ImpShop", "小恶魔商店为什么没开", "encounter/Imp", NPC + "Imp", "return completed && (oldQuest || score >= 1000);",
        "第20层 最后商店 矮人国王 补给 刷新", "先看有没有用棱晶完成宝库，再看撤离时的基础分是否达到 1000。满足两项后，商店会在第 20 层首领战解封后出现。",
        "room/ImpShopRoom quest/VaultScore t/topic13-4 quest/Imp badge/BOSS_SLAIN_4 t/topic10-1 encounter/Shopkeeper",
        ("已经涨到 1000 却没开", "在宝库内累积到门槛后仍需撤离结算。回主路时若小恶魔离开视野后消失，这是达到商店门槛后的正常行为。"),
        ("先打败了国王", "如果第 20 层上方大门已解锁，后补宝库任务并达到门槛，重新载入第 20 层时还会检查一次缺失的商店。"))

    group, line_name = "鼠王支线", "王冠交换"
    add("RatKing", "把王冠带给鼠王", "encounter/RatKing", NPC + "RatKing", "crown.upgradeArmor(Dungeon.hero",
        "鼠王任务 鼠化术 隐藏护甲技 国王的王冠 折返", "第 5 层先找鼠王寝宫。击败第 20 层的矮人国王后，保留王冠，穿好想升级的护甲，再回第 5 层找鼠王。",
        "room/RatKingRoom i/KingsCrown ability/RATMOGRIFY badge/VICTORY_RANDOM encounter/RatKing t/topic13-1 t/topic13-4 i/ScrollOfMagicMapping",
        ("寝宫藏在哪里", "第 5 层固定加入鼠王寝宫。入口为隐藏门，避开首领层入口房，优先搜索其他房间旁能容下 7×7 房间的空白区域。"),
        ("对话只把它叫醒了", "第一次交谈若只是唤醒鼠王，再点一次。背包里须有王冠，身上还要穿着护甲。先点技能说明可以查阅鼠化术，再决定是否交换。"),
        ("交换前考虑徽章", "确认会消耗王冠，把当前护甲升级成带鼠化术的职业护甲，并取消本局「随机获胜！」的资格。这条隐藏路线在四条常规计分任务之外。"))

    if Counter(row["group"] for row in rows) != {"下水道": 5, "监狱": 5, "矿洞": 6, "矮人都市": 7, "鼠王支线": 1}:
        raise ValueError("Unexpected quest groups")
    ids = {r["id"] for r in rows}
    if len(ids) != len(rows):
        raise ValueError("Duplicate quest id")
    for r in rows:
        links = r["links"]
        if r["id"] in links or len(set(links)) != len(links):
            raise ValueError(f"Duplicate or circular link in {r['id']}")
        if any(key.startswith("quest/") and key not in ids for key in links):
            raise ValueError(f"Unknown quest in {r['id']}")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Shattered Pixel Dungeon v4.0.4 checkout")
    parser.add_argument("--check", action="store_true", help="verify without rewriting")
    args = parser.parse_args()
    rows = build(args.source)
    output = DATA / "quests.json"
    content = json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if output.read_text(encoding="utf-8") != content:
            raise SystemExit("quests.json is stale — regenerate and review the changes")
    else:
        output.write_text(content, encoding="utf-8")
    print("QUEST_DATA", len(rows), "records,", sum(len(r["links"]) for r in rows), "links OK")
