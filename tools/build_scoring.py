"""Build the v4.0.4 ranking guide against upstream 2c0f83b57a248008c7db2c54f41c8f2a39c03475.

Run python3 tools/build_scoring.py /path/to/shattered-pixel-dungeon [--check].
"""
import argparse
import json
import struct
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
JAVA = 'core/src/main/java/com/shatteredpixel/shatteredpixeldungeon'


def single(number):
    return struct.unpack('f', struct.pack('f', number))[0]


def multiplier(count):
    # Rankings.calculateScore rounds the challenge multiplier to the nearest 0.05.
    return single(int(single(single(1.25 ** count) * 20) + 0.5) / 20)


def million_target(count, ending):
    scale = single(multiplier(count) * ending)
    low, high = 0, 120001
    while low < high:
        mid = (low + high) // 2
        if int(single(mid * scale)) >= 1_000_000:
            high = mid
        else:
            low = mid + 1
    return f'{low:,}' if low <= 120_000 else '超过上限'


def check_rules(source):
    # Guard the supplementary explanations as well as the primary source links.
    checks = {
        'Rankings': [
            'Dungeon.hero.lvl * Statistics.deepestFloor * 65', 'Statistics.progressScore, 50_000',
            'Statistics.treasureScore, 20_000', 'Statistics.floorsExplored.size * 50',
            'Math.round(percentExplored*scorePerFloor)', 'if (i > 0) Statistics.totalBossScore += i',
            'if (i > 0) Statistics.totalQuestScore += i', 'Statistics.winMultiplier += 0.5f',
            'Math.pow(1.25, Challenges.activeChallenges())', 'Math.round(Statistics.chalMultiplier*20f)/20f',
            'Statistics.totalScore *= Statistics.winMultiplier * Statistics.chalMultiplier',
            'i instanceof CorpseDust && Statistics.deepestFloor >= 10', 'Statistics.questScores[1] = 2000'],
        'Dungeon': ['branch == 0 && level instanceof RegularLevel', 'Statistics.floorsExplored.put('],
        'levels/RegularLevel': ['switch (missedRooms.size())', 'return 0.5f;', 'return 0.2f;'],
        'levels/SewerLevel': ['Statistics.ascended = true'],
        'windows/WndTradeItem': ['new Gold( item.value() ).doPickUp( hero )', 'Dungeon.gold -= price'],
        'windows/WndScoreBreakdown': ['Statistics.totalBossScore >= 15_000'],
        'items/Gold': ['Statistics.goldCollected += quantity'],
        'items/Amulet': ['Badges.validateVictory()', 'Badges.validateChampion('],
        'scenes/AmuletScene': ['Dungeon.win( Amulet.class )'],
        'Badges': ['score >= ' + number for number in ('5000', '25_000', '100_000', '250_000', '1_000_000')],
        'actors/mobs/npcs/Imp': ['hazardFreebies = 2', 'Statistics.questScores[3] += score'],
        'actors/mobs/npcs/Blacksmith': ['Math.min(2000, gold.quantity()*50)', 'if (bossBeaten) favor += 1000'],
        'actors/mobs/RotHeart': ['Statistics.questScores[1] += 2000'],
        'actors/mobs/Elemental': ['Statistics.questScores[1] += 2000'],
        'items/quest/CorpseDust': ['atkCount == 2 || atkCount == 3'],
        'items/quest/EscapeCrystal': ['score = 4000', 'score = (score/50)*50', 'Imp.Quest.complete(score)'],
    }
    for path, patterns in checks.items():
        code = (source / (path + '.java')).read_text(encoding='utf-8')
        for pattern in patterns:
            if pattern not in code:
                raise ValueError(f'Recheck {path}: {pattern}')

    # Number of distinct deduction sites per file, not penalties per attack.
    penalties = [
        ('boss', 0, 100, 2, 'actors/mobs/Goo'),
        ('boss', 1, 100, 1, 'levels/traps/PoisonDartTrap'),
        ('boss', 1, 100, 3, 'actors/mobs/Tengu'),
        ('boss', 2, 100, 1, 'actors/mobs/Pylon'),
        ('boss', 2, 200, 1, 'levels/CavesBossLevel'),
        ('boss', 3, 400, 1, 'actors/mobs/DwarfKing'),
        ('boss', 4, 500, 1, 'actors/mobs/YogDzewa'),
        ('quest', 0, 50, 1, 'actors/mobs/FetidRat'),
        ('quest', 0, 100, 1, 'actors/blobs/StenchGas'),
        ('quest', 0, 50, 1, 'actors/mobs/GnollTrickster'),
        ('quest', 0, 50, 2, 'actors/mobs/GreatCrab'),
        ('quest', 1, 100, 1, 'items/quest/CorpseDust'),
        ('quest', 1, 200, 1, 'actors/mobs/Elemental'),
        ('quest', 1, 100, 1, 'actors/mobs/RotLasher'),
        ('quest', 2, 100, 1, 'actors/mobs/CrystalGuardian'),
        ('quest', 2, 100, 1, 'actors/mobs/CrystalSpire'),
        ('quest', 2, 100, 2, 'actors/mobs/GnollGeomancer'),
        ('quest', 3, 100, 1, 'actors/blobs/VaultFlameTraps'),
        ('quest', 3, 100, 1, 'actors/mobs/npcs/VaultLaser'),
        ('quest', 3, 100, 1, 'actors/mobs/npcs/VaultSentry'),
        ('quest', 3, 100, 6, 'actors/mobs/quest/vault/VaultBossElemental'),
    ]
    for category, index, value, sites, file in penalties:
        code = (source / (file + '.java')).read_text(encoding='utf-8')
        if code.count(f'Statistics.{category}Scores[{index}] -= {value};') != sites:
            raise ValueError(f'Recheck penalties in {file}')


def build(source):
    check_rules(source)
    rows = []

    def add(key, name, art, summary, file, marker, tags, sections, links):
        path = file + '.java'
        code = (source / path).read_text(encoding='utf-8')
        if code.count(marker) != 1:
            raise ValueError(f'{key}: ambiguous or missing source marker in {path}')
        line = code.count('\n', 0, code.index(marker)) + 1
        rows.append(dict(id='score/' + key, name=name, sub=group + ' · 计分规则', art=art, desc=summary,
                         group=group, src=f'{path}#L{line}', tags=f'排行榜 计分 得分 {key} {tags}',
                         sections=sections, links=links.split()))

    group = '基础分'
    add('Overview', '排行榜计分总览', 'Badge_125',
        '原作「得分详情」里的游戏进度、寻宝、探索、Boss 战和任务相加即为基础分。再乘结局与挑战的合并倍率，最后舍去小数。',
        'Rankings', 'public int calculateScore()', '排行榜分数 评分 总分 得分试算 计分试算 计分器 算分 计算器 满分 Rankings calculateScore',
        [('五项各值多少', '「游戏」记录进度，最多 50,000。「寻宝」记录财富，最多 20,000。探索最多 20,000，首领通常可取 15,000，四条任务线合计 10,000。清掉全部血巢时，五项最多合计 115,000。'),
         ('多出的 5,000 分', '结算页在首领分达到 15,000 时就会高亮。若终战时留着四座血巢，首领分最高可达 20,000，基础分随之升到 120,000。'),
         ('扣分如何抵消', '每位首领、每条任务线分开结算，只加其中的正数。例如粘咕一战扣到负数，这一项按 0 分算，天狗的分数照常保留。'),
         ('六挑战算例', '在得分试算里点「六挑战示例」，五项合计 105,000 分。带护符回地表得 997,500 分，离百万还差 2,500 分。把探索从 15,000 提到 15,300，最终就有 1,000,350 分。')],
        'score/Million score/Progress score/Treasure score/Exploration score/Ending score/Challenges score/HighScore')

    add('Progress', '进度分看最深层', 'PotionOfExperience',
        '英雄等级 × 主线最深层数 × 65，最多 50,000 分。返程时继续沿用深入地牢时的纪录。',
        'Rankings', 'Statistics.progressScore = Dungeon.hero.lvl * Statistics.deepestFloor * 65',
        '游戏进度 等级 深度 进度分 地牢层数 deepestFloor progressScore',
        [('满分差几级', '到达第 26 层时，28 级得 47,320 分，29 级得 49,010 分。30 级的乘积是 50,700，实际只取 50,000，最后一级补上 990 分。'),
         ('支线与返程', '矿井与矮人宝库属于支线，分支深度不会刷新主线纪录。即使返程在第 3 层阵亡，进度分仍沿用主线到过的最深层，损失主要来自结局倍率。')],
        'badge/LEVEL_REACHED_5 i/PotionOfExperience t/topic2-1 score/Ending')

    add('Treasure', '寻宝分看累计金币与持有物', 'Gold',
        '累计获得的金币，加结算时随身物品的价值，最多 20,000 分。用商店的卖出价值估算物品部分。',
        'Rankings', 'Statistics.treasureScore = Statistics.goldCollected + Statistics.heldItemValue',
        '搜刮 财宝分 资产 财富 寻宝 金币 卖价 treasureScore goldCollected heldItemValue',
        [('钱花掉也有记录', '卖出物品得到的金币会进入累计值。购物从钱包扣钱，先前的累计值保留。例如累计金币 14,000，身上还剩 3,000，装备和背包共值 5,500，寻宝分仍有 19,500。'),
         ('卖掉会多算一遍吗', '原价卖掉一件价值 300 的物品，累计金币多 300，随身估值同时少 300。两项合计保持原值。'),
         ('宝库与鉴定', '在矮人宝库阵亡时，结算先恢复入库前的行装。胜利结算还会先鉴定随身物品，局中用未鉴定装备估算时可能有出入。')],
        'i/Gold badge/GOLD_COLLECTED_5 t/topic10-1 encounter/Shopkeeper room/GuideVault')

    add('Exploration', '探索分按记录层数加权', 'ScrollOfMagicMapping',
        '每层满分为已记录常规层数 × 50。各层乘自己的完成比例再相加，20 层全探索共 20,000 分。',
        'Rankings', 'int scorePerFloor = Statistics.floorsExplored.size * 50', '探图 记录层数 探索分 全探索 floorsExplored exploreScore',
        [('哪些层有分', '主线每区前四层参与计分。首领层、第 26 层、矿井与矮人宝库另算。记录按层号更新，回头补开箱子后，同一层会用新的完成比例。'),
         ('零分层也计入层数', '只记录了 4 层时，每层上限 200。即使其中一层漏了三间房，其余三层全部搜完，合计仍有 600 分。'),
         ('终局倒推', '记录齐 20 层，每层最多 1,000 分。若 17 层全清，另外三层分别漏 1、2、3 间，探索分为 17,000 + 500 + 200 + 0，共 17,700。')],
        'score/Missed room/GuideExplore room/GuideSecrets room/GuideVault score/Million')

    add('Missed', '漏房扣多少探索分', 'CrystalKey',
        '同一层漏 0、1、2、3 间及以上，分别保留 100%、50%、20%、0%。遗漏按房间去重。',
        'levels/RegularLevel', 'switch (missedRooms.size())', '漏搜 漏房 完成度 扣分 地图 暗门 漏钥匙 missedRooms',
        [('优先补哪一层', '终局 20 层都有记录时，从漏一间补到全清能加 500 分，从漏两间补到一间加 300 分，从漏三间补到两间加 200 分。先回头处理只差一步的楼层。'),
         ('找回最后一间', '先查未见的原生物堆、未开的普通箱子、地上遗留的钥匙和未使用的本层水晶钥匙，再找暗门、路障、未解决的魔法火焰、献祭火焰、石像或宝箱怪。'),
         ('哪些可以留', '看见两个水晶宝箱后，花钥匙选一个即可。未发现的陷阱和未看遍的空地本身都不会标记遗漏。')],
        'room/GuideExplore score/Exploration room/GuideDoors i/CrystalKey encounter/Mimic encounter/Statue')

    group = '首领'
    add('Goo', '粘咕的蓄力扣分', 'Goo',
        '击败粘咕加 1,000 分。每让它朝英雄打出一次蓄力攻击扣 100 分，闪避也会扣。',
        'actors/mobs/Goo', 'Statistics.bossScores[0] += 1000', '黏咕 下水道 第5层 蓄力 完杀无瑕',
        [('躲开攻击判定', '蓄力时可攻击距离 2 格内、往返弹道都畅通的目标。看到预警就退到 3 格外，或绕过能切断攻击线路的墙角。'),
         ('回血与分数', '粘咕受伤后在水上回血会破坏「完杀无瑕」的资格，回血本身不扣排行榜分。若只挨了两次蓄力攻击，本战可得 800 分。')],
        't/topic13-1 badge/BOSS_CHALLENGE_1 terrain/WATER score/Overview')
    add('Tengu', '天狗的四类机关扣分', 'Tengu',
        '击败天狗加 2,000 分。毒镖、炸弹、火焰与电击装置每次触发对英雄的扣分判定，各减 100 分。',
        'actors/mobs/Tengu', 'Statistics.bossScores[1] += 2000', '天狗 监狱 第10层 炸弹 毒镖 火墙 电击 机巧无用',
        [('毒镖看目标', '第 10 层毒镖陷阱射中英雄时扣分。记下机关出现时的位置，换位前核对路线。持续中毒的伤害跳数无需重复扣分。'),
         ('护甲挡住也会扣', '炸弹按爆炸波及范围检查英雄，即使减伤完全抵消伤害也会扣分。火焰推进时，火焰免疫能挡住点燃，所在格仍会被检查。'),
         ('两种危险重叠时', '走位先看炸弹倒计时，再避开电击覆盖的格子。若一次被炸、一次被电，结算为 1,800 分。')],
        't/topic13-2 trap/TenguDartTrap badge/BOSS_CHALLENGE_2 i/StoneOfBlink score/Overview')
    add('DM300', 'DM-300 的两种电击', 'DM300',
        '击败 DM-300 加 3,000 分。能量塔的直接电击每次扣 100 分，带电地面每次扣 200 分。',
        'actors/mobs/DM300', 'Statistics.bossScores[2] += 3000', 'DM300 矿洞 第15层 过载 能量塔 电网 导线 疾行无影',
        [('空中仍要躲能量塔', '地面电流检查目标是否离地，飘浮能绕开这项风险。能量塔直接向周围放电时仍要避开扫过的格子。各中一次时剩 2,700 分。'),
         ('过载近战另看徽章', '过载期间被 DM-300 发起近战攻击会失去「疾行无影」资格。排行榜只按上面两类电击扣分，需分开记。')],
        't/topic13-3 encounter/Pylon buff/Levitation badge/BOSS_CHALLENGE_3 score/Overview')
    add('DwarfKing', '矮人国王与王庭术士', 'DwarfKing',
        '击败矮人国王加 4,000 分。王庭术士每次向英雄施放远程法术扣 400 分，在命中判定前就扣。',
        'actors/mobs/DwarfKing', 'Statistics.bossScores[3] += 4000', '矮人都市 第20层 王庭术士 DKWarlock 远程 掣君无刃',
        [('先挡射线', '利用柱子和敌群遮住远程路线，或贴近术士迫使它改用近战。被连射三次会少 1,200 分，余下 2,800 分。'),
         ('两种目标', '保住首领分要限制王庭术士朝你施法。想兼顾「掣君无刃」，还要顾及自己对国王本体造成直接伤害的方式。')],
        't/topic13-4 encounter/DKWarlock badge/BOSS_CHALLENGE_4 score/Overview')
    add('YogDzewa', '古神射线与血巢加分', 'YogDzewa',
        '击败 Yog-Dzewa 加 5,000 分。每座仍存活的恶魔血巢再加 1,250 分。每轮被射线扫到扣 500 分。',
        'actors/mobs/YogDzewa', 'Statistics.bossScores[4] += 5000', '古神 眼球 激光 死亡射线 第25层 绝命头目 制霸无敌',
        [('同一轮只算一次', '同一轮多条射线先合并受影响的角色。英雄在交叉点也只扣一次，但闪避这次伤害仍要扣分。保留两座血巢、被扫到一轮时得 7,000 分。'),
         ('留巢的代价', '四座血巢都在，古神这一项最高 10,000 分。留巢会改变召唤池。若其他得分已经足够，先拆血巢能减轻终战压力。'),
         ('冲徽章再核对挑战', '血巢加分独立于挑战选择。「制霸无敌」另要求开启绝命头目，并且击败古神时四座血巢全部存活。')],
        't/topic13-5 room/GuideSummons encounter/DemonSpawner badge/BOSS_CHALLENGE_5 challenge/STRONGER_BOSSES score/Million')

    group = '任务'
    add('Ghost', '悲伤幽灵的三条扣分规则', 'DriedRose',
        '在委托层击败指定目标时加 1,000 分。选武器还是护甲都保留这笔分数。',
        'actors/mobs/npcs/Ghost', 'Statistics.questScores[0] += 1000', '幽灵支线 腐臭老鼠 豺狼诡术师 巨钳螃蟹 臭气',
        [('腐臭老鼠', '在非水格被攻击附上腐蚀淤泥扣 50 分。老鼠仍在场时，臭气令尚未麻痹的英雄陷入麻痹再扣 100 分。站在水里仍需避开气体。'),
         ('豺狼诡术师', '一轮连击首发命中免扣，之后每次连击命中扣 50 分。借拐角迫使它移动，打断连击计数。'),
         ('巨钳螃蟹', '被蟹钳挡下的攻击每次扣 50 分，部分法杖与牧师法术也会被挡。利用门口或草丛制造伏击机会再出手。')],
        'quest/Ghost encounter/FetidRat encounter/GnollTrickster encounter/GreatCrab encounter/Ghost t/topic2-5')
    add('Wandmaker', '老杖匠的任务物能留吗', 'MagesStaff',
        '三条分支各有取得 2,000 分的办法。想留下尸尘、元素余烬或腐莓之种，先核对得分时点。',
        'actors/mobs/npcs/Wandmaker', 'Statistics.questScores[1] += 2000', '杖匠支线 尸尘 怨灵 元素余烬 腐莓之种 死灵法师',
        [('尸尘', '交任务时加 2,000 分。每只尸尘怨灵对英雄的第 2、第 3 次攻击各扣 100 分。若结算时仍携带尸尘且最深到过第 10 层，计分器会把这一项直接改为 2,000，覆盖先前扣分。'),
         ('元素余烬', '敌对的新生火焰元素死亡时加 2,000 分，余烬可以自留。预警后的火焰轰击覆盖英雄时扣 200 分，留意目标格与周围八格。'),
         ('腐莓之种', '腐莓核心死亡时加 2,000 分，种子可以自留。腐莓触手每朝英雄发起一次攻击就扣 100 分，命中前已计入。')],
        'quest/Wandmaker i/CorpseDust i/Embers i/Rotberry.Seed encounter/Wandmaker encounter/DustWraith encounter/RotLasher')
    add('Blacksmith', '巨魔铁匠的人情与得分', 'Pickaxe',
        '交任务时按获得的人情加分。每块暗金矿 50 分，矿石最多 2,000 分，击败矿井首领再加 1,000 分。',
        'actors/mobs/npcs/Blacksmith', 'Statistics.questScores[2] += favor', '铁匠任务 人情 暗金矿 水晶尖塔 豺狼地卜师 落石',
        [('水晶矿', '被尖塔的地刺打到扣 100 分。水晶守卫朝英雄发动攻击也扣 100 分，除非守卫 8 格内有一座已受伤的尖塔。'),
         ('豺狼矿', '地卜师一方的巨石和落石波及英雄时，每次扣 100 分。预留一个没有警示的出口，避免搬开石块后被下一次落石堵住。'),
         ('花掉人情后', '交 40 块矿并击败首领得 3,000 人情。若此前触发两次扣分，任务分为 2,800。之后用人情强化或重铸，已记入的分数保持原值。')],
        'quest/Blacksmith room/GuideMine i/DarkGold encounter/Blacksmith encounter/CrystalGuardian encounter/CrystalSpire encounter/GnollGeomancer')
    add('Imp', '小恶魔宝库为何少了分', 'ImpStatue',
        '逃脱棱晶给出的奖励分会加进任务栏，闯关途中产生的扣分另行累计。拿到 4,000 档奖励后，排行榜上的任务分仍可能更低。',
        'actors/mobs/npcs/Imp', 'Statistics.questScores[3] += score', '宝库分 小恶魔任务 哨卫 巨型元素 火焰陷阱 雕像 扣分',
        [('先看撤离分', '携带黑曜石雕像撤离得 4,000 分。否则按探索、徽记门与巨型元素进度计算，向下取到 50 的整数倍，最多 3,000 分。'),
         ('三种机关共用两次宽限', '扫描哨卫、解离哨卫和火焰陷阱合用两次免扣机会。从第 3 次算起，每次扣 100 分。宽限只免任务扣分，伤害仍要承受。'),
         ('巨型元素独立扣分', '被巨型元素的火焰、冰霜或雷电技能波及时，触发惩罚的每次判定直接扣 100 分。假设带回雕像，沿途触发三次机关和一次首领惩罚，排行榜计 3,800 分。')],
        'quest/Imp quest/VaultScore room/GuideEscape encounter/Imp encounter/VaultSentry encounter/VaultLaser encounter/VaultBossElemental')

    group = '倍率与冲分'
    add('Ending', '拿护符与回地表的倍率', 'Amulet',
        '未获胜按 1 倍，拿护符后选择结束游戏按 2 倍，带护符成功回到地表按 2.5 倍。',
        'Rankings', 'Statistics.winMultiplier = 1f', '升天 返程 逃出地牢 护符 幸福结局 通关 winMultiplier',
        [('回程阵亡怎么算', '拿到护符时已检查通关与斗士徽章。若继续上行，最终在途中阵亡，则以失败结算，胜利倍率回到 1 倍。'),
         ('值得返程吗', '其余条件相同时，成功回地表比直接结束多得 25%。例如零挑战、基础分 100,000 时，两种结局分别是 200,000 和 250,000，后者刚好达到大师角逐者。'),
         ('返程前检查', '先估算手里的治疗、补给与位移，再决定是否上行。升天挑战已经生效时，护符会收起直接结束游戏的选项。')],
        'i/Amulet buff/AscensionChallenge badge/HAPPY_END badge/VICTORY score/HighScore score/Million')

    def rates(start):
        return '\n'.join(f'{count} 项　×{multiplier(count):.2f}' for count in range(start, start + 5))

    add('Challenges', '九项挑战倍率速查', 'ChallengeBadge',
        '每开一项挑战，将原倍率乘 1.25。全部乘完再四舍五入到最接近的 0.05。只要项数相同，不同挑战组合共用一个倍率。',
        'Rankings', 'Statistics.chalMultiplier = (float)Math.pow', '几挑 六挑 九挑 斗士 倍率表 chalMultiplier',
        [('零至四项', rates(0)), ('五至九项', rates(5)),
         ('先取倍率，再算分', '开两项时，1.25 × 1.25 得 1.5625，取到 1.55。若基础分 80,000，普通通关得到 80,000 × 2 × 1.55，共 248,000 分。'),
         ('与斗士徽章的区别', '取得护符时，斗士系列按开启的挑战数检查，分别需要 1、3、6 项。高分徽章另看本局结算总分。')],
        't/topic10-4 score/Million badge/CHAMPION_1 badge/CHAMPION_2 badge/CHAMPION_3 challenge/STRONGER_BOSSES')
    add('HighScore', '角逐者系列的五档门槛', 'Badge_110',
        '每一档都看本局结束时的总分。达到门槛就符合分数要求，历次得分分别判定。',
        'Badges', 'void validateHighScore(', '高分勋章 得分成就 宗师角逐者 25万 百万分 HIGH_SCORE',
        [('五枚徽章', '新晋角逐者　5,000\n进阶角逐者　25,000\n专业角逐者　100,000\n大师角逐者　250,000\n宗师角逐者　1,000,000'),
         ('25 万分怎么拿', '零挑战直接结束，即使基础分 120,000 也只有 240,000。零挑战成功回地表或一挑战直接通关，两种办法都只需基础分 100,000。'),
         ('开局前确认', '冲个人高分徽章请用常规随机种子局。自定义种子和每日挑战都有种子标识，个人角逐者系列会跳过解锁。')],
        'score/Million badge/HIGH_SCORE_1 badge/HIGH_SCORE_2 badge/HIGH_SCORE_3 badge/HIGH_SCORE_4 badge/HIGH_SCORE_5')

    def targets(ending, first):
        return '\n'.join(f'{count} 项　{million_target(count, ending)} 分' for count in range(first, 10))

    add('Million', '百万分需要多少基础分', 'Badge_125',
        '六挑战回地表或七挑战直接通关，合并倍率都是 9.5。两种路线至少都要攒到 105,264 基础分。',
        'Rankings', 'Statistics.totalScore *= Statistics.winMultiplier', '冲分 百万分 100万 1000000 六挑 七挑 九挑 宗师角逐者',
        [('带护符回地表', targets(2.5, 6)), ('直接通关', targets(2, 7)),
         ('差一分会怎样', '六挑战回地表时，基础分 105,263 乘 9.5 后舍去小数，只得 999,998。基础分再加 1，最终得 1,000,008。'),
         ('可以拆掉全部血巢吗', '可以。假设进度和寻宝都满，清掉全部血巢后首领仍拿到 14,000，任务拿到 9,000，合计 93,000。六挑战回地表还需探索分 12,264，按 20 个常规层的分档，攒到 12,300 即可。'),
         ('挑战数的下限', '即使五项基础分合计 120,000，五挑战回地表也只有 915,000，六挑战直接通关只有 912,000。选择路线前先算一次。')],
        'badge/HIGH_SCORE_5 score/Overview score/Challenges score/Exploration score/YogDzewa score/Ending')
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    records = build(args.checkout / JAVA)
    path = DATA / 'scoring.json'
    output = json.dumps(records, ensure_ascii=False, indent=2) + '\n'
    if args.check:
        if output != path.read_text(encoding='utf-8'):
            raise SystemExit('Rebuild data/scoring.json')
    else:
        path.write_text(output, encoding='utf-8')
    print(len(records), 'score guides', dict(Counter(r['group'] for r in records)))
