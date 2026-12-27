"""Build the offline badge guide from a Shattered Pixel Dungeon v4.0.4 checkout.

Usage: python3 tools/build_badges.py /path/to/shattered-pixel-dungeon [--check]
Source 2c0f83b57a248008c7db2c54f41c8f2a39c03475, GPL-3.0-or-later.
Chinese localization © Evan Debenham and contributors. See licenses/shattered.txt.
"""
import argparse
import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
GROUPS = {'bronze': '青铜', 'silver': '白银', 'gold': '黄金', 'platinum': '铂金', 'diamond': '钻石'}
SCOPE = {
    'LOCAL': ('单局', '本局达标可解锁。自定义种子局不计入个人徽章记录。'),
    'GLOBAL': ('跨局', '同一档案跨局累计。自定义种子局不计入个人徽章记录。'),
    'JOURNAL': ('日志', '随游戏内日志跨局累计，自定义种子局也可解锁。'),
}

# Supplemental notes for ambiguities in the in-game wording. Source anchors below
# point to the corresponding validation in Badges.java, not just the enum member.
NOTES = """
UNLOCK_MAGE|hero/MAGE i/ScrollOfUpgrade|检查已使用的升级卷轴数。仅拾取卷轴时还不计数。
UNLOCK_ROGUE|hero/ROGUE t/topic2-5|单局累计 10 次伏击。可借门口和视野转角制造机会。
UNLOCK_HUNTRESS|hero/HUNTRESS t/topic4-6|看单局投掷命中次数，尽量在敌人贴身前出手。
UNLOCK_DUELIST|hero/DUELIST t/topic3-2|主手需装备二阶以上近战武器并满足当前力量需求。若武器尚未鉴定，还需满足它在 +0 时的力量要求。
UNLOCK_CLERIC|hero/CLERIC i/ScrollOfRemoveCurse|选中受诅咒的装备并完成净化。只鉴定出诅咒还差一步。
MONSTERS_SLAIN|t/topic12-1|按本局敌人击败数累计。换层后接着计算。
GOLD_COLLECTED|i/Gold t/topic10-1|按本局金币累计收集量结算。在商店花掉的金币仍算在内。
ITEM_LEVEL|i/ScrollOfUpgrade t/topic3-2|检查物品等级是否已知，神器排除在外。获得高等级装备后记得鉴定。
LEVEL_REACHED|t/topic2-1 i/PotionOfExperience|查看英雄面板等级。这里的等级指角色成长，与当前楼层无关。
STRENGTH_ATTAINED|i/PotionOfStrength i/RingOfMight|检查英雄的基础力量 STR。装备或状态提供的临时加成不计入。
FOOD_EATEN|i/Food t/topic6-4|累计本局进食次数。单次回复的饱食度大小不影响目标次数。
ITEMS_CRAFTED|terrain/ALCHEMY t/topic6-5|读取单局炼金制作计数。收集材料和积攒炼金能量都在制作之前。
BOSS_SLAIN_1|t/topic13-1 i/GooBlob badge/BOSS_SLAIN_1_ALL_CLASSES|在第 5 层击败粘咕。游戏还会登记这次获胜的职业，用于「千面手」。
BOSS_SLAIN_2|t/topic13-2 i/TengusMask|在第 10 层击败天狗，随后可用面具选择专精。
BOSS_SLAIN_3|t/topic13-3 i/MetalShard badge/BOSS_SLAIN_3_ALL_SUBCLASSES|在第 15 层击败 DM-300。游戏还会登记这次获胜的专精，用于「万事通」。
BOSS_SLAIN_4|t/topic13-4 i/KingsCrown|在第 20 层击败矮人国王。第 25 层的特殊战斗条件见「制霸无敌」。
CATALOG_ONE_EQUIPMENT|t/topic3-1|每个装备图鉴类别至少发现一项即可，附魔和刻印这两类跳过。
CATALOG_POTIONS_SCROLLS|t/topic6-1 i/ScrollOfIdentify|同一局内检查药剂和卷轴两套识别记录，英雄需存活。两套都要全部识别。
RESEARCHER|i/Guidebook t/topic1-2|累计游戏中物品图鉴、生物图鉴和非背景故事文档的已发现页。最高档要求三部分合计全部发现。
GAMES_PLAYED|badge/VICTORY|总场次与获胜场次任一达到要求即可。排行榜统计排除每日挑战与自定义种子局。
HIGH_SCORE|t/topic10-4|取本局结束时排行榜的最终得分。只比较单局分数，不跨局相加。
DEATH_FROM_FIRE|buff/Burning|
DEATH_FROM_POISON|buff/Poison|
DEATH_FROM_GAS|i/PotionOfToxicGas trap/ToxicTrap|
DEATH_FROM_HUNGER|buff/Hunger|
DEATH_FROM_FALLING|terrain/CHASM|
DEATH_FROM_ENEMY_MAGIC|t/topic2-7|
DEATH_FROM_FRIENDLY_MAGIC|t/topic8-4|
DEATH_FROM_SACRIFICE|room/SacrificeRoom|
DEATH_FROM_GRIM_TRAP|trap/GrimTrap trap/DisintegrationTrap|
DEATH_FROM_ALL||同一档案累计九种死因徽章。解锁后，原版列表用这一枚汇总显示。
NO_MONSTERS_SLAIN|i/PotionOfInvisibility t/topic2-3|在普通层通往下一层时结算。敌对生物的死亡可能打断资格，即使最后一击来自环境。
BOSS_SLAIN_REMAINS|i/BrokenHilt badge/HAPPY_END_REMAINS|原版在第 5、10、15、20 层检查首领遗物资格和背包里的英雄遗物。需把遗物保留到战斗结束。
BOSS_SLAIN_1_ALL_CLASSES|badge/BOSS_SLAIN_1|分别用战士、法师、盗贼、女猎手、决斗家和牧师击败粘咕。同一职业重复通关只点亮该职业一次。
ENEMY_HAZARDS|terrain/CHASM t/topic11-4|单局累计 10 次。敌人死亡时会检查地形助攻标记，注意陷阱与植物的落点。
PIRANHAS|encounter/Piranha room/PoolRoom|统计本局食人鱼击败数，可跨楼层累计。
GRIM_WEAPON|i/Grim t/topic9-2|目标是触发死神附魔的击杀效果。仅持有这件武器还不够。
ALL_BAGS_BOUGHT|i/VelvetPouch i/ScrollHolder i/PotionBandolier i/MagicalHolster|在同一局凑齐绒布袋、卷轴筒、药剂挎带和魔法筒袋四个标记。
MASTERY_COMBO|sub/GLADIATOR buff/Combo|连击计数到 10 时触发。使用会消耗连击数的招式前先看当前层数。
ALL_RARE_ENEMIES|encounter/Albino encounter/DM201 encounter/PhantomPiranha|读取稀有生物图鉴的已发现条目数。发现 10 种即可，重复遇到同一种只占一项。
VICTORY|i/Amulet badge/HAPPY_END badge/VICTORY_RANDOM badge/VICTORY_ALL_CLASSES|取得护符就可达成。将护符带回地表另有「幸福结局」。
BOSS_CHALLENGE_1|t/topic13-1 terrain/WATER|粘咕朝英雄打出蓄力攻击时即失去资格，闪避也有风险。看到蓄力就离开攻击范围，并防止受伤的粘咕在水上回血。
BOSS_CHALLENGE_2|t/topic13-2 trap/TenguDartTrap|躲开机关毒镖。第二阶段还要防范天狗的炸弹、火焰与电击装置。
BOSS_CHALLENGE_3|t/topic13-3 encounter/Pylon|过载期间优先拉开距离。DM-300 一旦对英雄发动过载近战，即使闪避也会失去资格。
BOSS_CHALLENGE_4|t/topic13-4 i/RingOfForce|注意矮人国王本体受到的直接伤害。徒手攻击也要留意武力之戒的效果，可优先处理仆从。
BOSS_CHALLENGE_5|challenge/STRONGER_BOSSES encounter/DemonSpawner t/topic13-5|击败最终首领时，同时检查绝命头目挑战和存活的恶魔血巢数量。四座血巢都要保留。
MANY_BUFFS|t/topic11-5 buff/Haste buff/Bless|统计英雄状态栏里显示的图标按钮数，包括减益。没有图标的内部状态不占名额。
HAPPY_END|badge/VICTORY badge/HAPPY_END_REMAINS i/Amulet buff/AscensionChallenge|拿到护符后选择返程，把它带到地表。返程途中还可尝试「和平凯旋」。
VICTORY_RANDOM|badge/VICTORY i/TengusMask i/KingsCrown|保持随机资格，并确保已经获得专精和护甲技能。只随机初始职业还不够。
HAPPY_END_REMAINS|badge/HAPPY_END badge/BOSS_SLAIN_REMAINS i/BrokenHilt|带着护符返回地表时，背包里还需保留任一英雄遗物。
RODNEY|t/topic13-4|检查矮人国王背景故事终幕页的已读记录。收集之后记得打开阅读。
VICTORY_ALL_CLASSES|badge/VICTORY|六个职业各取得一次护符。按职业累计，同一职业的两种专精共用一项进度。
BOSS_SLAIN_3_ALL_SUBCLASSES|badge/BOSS_SLAIN_3 i/TengusMask|六个职业各有两个专精。逐个使用这 12 种专精击败 DM-300，每次登记击败首领时的专精。
CHAMPION|badge/VICTORY t/topic10-4|在挑战开启时通关。按本局启用的挑战数判断，多个单挑战胜场不会累加成高阶徽章。
PACIFIST_ASCENT|buff/AscensionChallenge i/Amulet|返程时检查护符的诅咒是否曾因击杀受到强化的敌人而减弱。只要触发过一次，后来诅咒重新增强也无法恢复资格。
TAKING_THE_MICK|i/Pickaxe i/Explosive encounter/Blacksmith t/topic13-5|最终首领倒下时检查攻击武器。需为至少 +20 的镐子，击杀来源为英雄本人或易爆诅咒的炸弹。
"""


def pinned(source, path, digest):
    text = (source / path).read_text(encoding='utf-8')
    if sha256(text.encode()).hexdigest() != digest:
        raise ValueError(f'Expected Shattered Pixel Dungeon v4.0.4 in {path}')
    return text


def families(code, field):
    block = code.split('Badge[][] ' + field + ' =', 1)[1].split('};', 1)[0]
    return [re.findall(r'Badge\.(\w+)', row) for row in re.findall(r'\{([^{}]+)\}', block)]


def completion_steps(code):
    """Check the game's hidden progress markers, then use the atlas roster order."""
    roster = json.loads((DATA / 'heroes.json').read_text(encoding='utf-8'))
    result = {}
    for key, field, enum, prefix in (
        ('BOSS_SLAIN_1_ALL_CLASSES', 'firstBossClassBadges', 'HeroClass', 'hero/'),
        ('VICTORY_ALL_CLASSES', 'victoryClassBadges', 'HeroClass', 'hero/'),
        ('BOSS_SLAIN_3_ALL_SUBCLASSES', 'thirdBossSubclassBadges', 'HeroSubClass', 'sub/'),
    ):
        steps = [r['id'] for r in roster if r['id'].startswith(prefix)]
        markers = re.findall(rf'{field}\.put\({enum}\.(\w+),\s*Badge\.(\w+)\);', code)
        family = key.split('_ALL_')[0]
        names = [step.removeprefix(prefix) for step in steps]
        if not names or sorted(markers) != sorted((name, f'{family}_{name}') for name in names):
            raise ValueError(f'{field} does not match heroes.json')
        result[key] = steps
    return result


def build(source):
    code = pinned(source, 'java/com/shatteredpixel/shatteredpixeldungeon/Badges.java',
                  '076d34b5a45382c319d31ce9136fdc5725fcf52ba3caa816dda81afe2df70adb')
    strings = pinned(source, 'assets/messages/misc/misc_zh.properties',
                     '1406b9df4ffcc77338bc1cc040871f3db9c50afa070ec6196c248b119b0b9904')
    labels = dict(re.findall(r'^badges\$badge\.([\w.]+)=(.*)$', strings, re.M))
    notes = {}
    for line in NOTES.strip().splitlines():
        key, targets, note = line.split('|')
        notes[key] = (targets.split(), note)

    # Only the enum defines visible badges. Localizations retain retired entries.
    visible = {}
    group = None
    for line in code.split('public enum Badge {', 1)[1].split(';', 1)[0].splitlines():
        if line.strip().removeprefix('//') in GROUPS:
            group = GROUPS[line.strip()[2:]]
        match = re.fullmatch(r'([A-Z0-9_]+)\s*\(\s*(\d+)(?:, BadgeType\.(\w+))?\s*\),?',
                             line.partition('//')[0].strip())
        if match:
            key, icon, scope = match.groups()
            visible[key] = (int(icon), scope or 'LOCAL', group)
    if len(visible) != 98 or len({s[0] for s in visible.values()}) != 98:
        raise ValueError('Incorrect display badge count or duplicate sprite')
    # Adjacent tiers, visibility prerequisites, and aggregate badges are
    # different in the game. Extract all three graphs from the source.
    links = {key: [] for key in visible}
    sections = {key: [] for key in visible}
    names = {key: labels[key.lower() + '.title'] for key in visible}
    for field in ('tierBadgeReplacements', 'prerequisiteBadges', 'summaryBadgeReplacements'):
        for series in families(code, field):
            for low, high in zip(series, series[1:]):
                links[low].append('badge/' + high)
                links[high].append('badge/' + low)
                if field == 'prerequisiteBadges':
                    sections[high].append(['列表显示', f'原版待解锁列表会先显示「{names[low]}」。此规则只影响列表可见性。'])
            if field == 'tierBadgeReplacements':
                for i, key in enumerate(series, 1):
                    sections[key].append([f'系列进度  {i} / {len(series)}', ' → '.join(names[k] for k in series)])
    steps = completion_steps(code)
    cards = []
    validators = code.index('public static void validateMonstersSlain(')
    for key, (icon, scope, group) in visible.items():
        base = key if key in notes else re.sub(r'_\d+$', '', key)
        other, note = notes[base]
        scope_label, scope_note = SCOPE[scope]
        if note:
            sections[key].insert(0, ['判定细节', note])
        sections[key].append(['记录范围', scope_note])
        match = re.compile(r'Badge\.' + key + r'\b').search(code, validators, code.index('private static void displayBadge('))
        if not match:
            raise ValueError(f'Missing validator for {key}')
        line = code.count('\n', 0, match.start()) + 1
        card = dict(id='badge/' + key, name=names[key], sub=f'{group}徽章 · {scope_label}',
                    art=f'Badge_{icon}', desc=labels[key.lower() + '.desc'], group=group,
                    src=f'Badges.java#L{line}', icon=icon, scope=scope,
                    tags=f'徽章 成就 勋章 badge {key} {scope_label}',
                    sections=sections[key], links=links[key] + other)
        if key in steps:
            card['steps'] = steps[key]
            card['links'].extend(steps[key])
        cards.append(card)
    validate(cards)
    return cards


def validate(cards):
    def read(file):
        return json.loads((DATA / (file + '.json')).read_text(encoding='utf-8'))

    known = {c['id'] for c in cards}
    known.update('i/' + item['key'] for item in read('items'))
    known.update('t/' + topic['id'] for topic in read('guide')['topics'])
    for file in ('heroes', 'challenges', 'encounters', 'world', 'buffs', 'rooms'):
        known.update(row['id'] for row in read(file))
    for card in cards:
        targets = set(card['links'])
        if targets - known or card['id'] in targets or len(targets) != len(card['links']):
            raise ValueError((card['id'], targets - known))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    records = build(args.checkout / 'core/src/main')
    path = DATA / 'badges.json'
    output = json.dumps(records, ensure_ascii=False, indent=2) + '\n'
    if args.check:
        if output != path.read_text(encoding='utf-8'):
            raise SystemExit('Rebuild data/badges.json')
    else:
        path.write_text(output, encoding='utf-8')
    print(len(records), 'badges', dict(Counter(r['group'] for r in records)))
