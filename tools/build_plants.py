"""Generate plant records from a v4.0.4 checkout, or compare with --check.

Source: 2c0f83b57a248008c7db2c54f41c8f2a39c03475 (GPL-3.0-or-later).
Names © Evan Debenham and contributors. The notes below are editorial summaries.
"""
import argparse
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
WAND = 'items/wands/WandOfRegrowth.java'
SANDALS = 'items/artifacts/SandalsOfNature.java'
DARTS = 'items/weapon/missiles/darts/'
PROTECTION = '恢复与防护'
CONTROL = '控制与位移'
HAZARD = '火冰与剧毒'
SPECIAL = '特殊植物'
GUIDE = '种植与利用'

# Key, filter, summary, regular activation, Warden, field note, links.
PLANTS = [
    ('Sungrass', PROTECTION, '原地休整用的草药。守望者可以边走边恢复。',
     '获得等于生命上限的草药疗养额度。每回合累积（40 ＋ 生命上限）÷ 150 点，超过 1 点时结算整数部分。离开原格会中断疗养。',
     '改为可移动的治疗，单独触发时每回合恢复 1 点，总额度等于生命上限。已有治疗时，剩余额度、比例和固定回复量各取较高值。',
     '先清走附近的敌人再踩草。生命已满时仍会消耗额度，普通职业想靠它续航，尽量等损血后再触发。',
     'buff/Healing buff/Hunger formula/SeedToPotion-Sungrass'),
    ('Earthroot', PROTECTION, '普通职业适合站桩防守，守望者可带着树肤转移。',
     '植被护甲的初始储量等于生命上限。每次进入防御判定，最多吸收（计量深度 ＋ 5）÷ 2 向下取整的伤害。储量耗尽或离开原格，护甲消失。',
     '获得强度为英雄等级 ＋ 5 的树肤，每 5 回合衰减 1 点。移动时保留。强度是随机减伤的上限。',
     '在普通第 9 层，单次上限是 7 点。剩余储量只有 2 点时，下一次仍按 7 点上限处理，然后移除护甲。返程诡咒期间，计量深度按 26 算。',
     'buff/Barkskin talent/BARKSKIN buff/AscensionChallenge'),
    ('Mageroyal', PROTECTION, '身上有多种异常时，一次踩踏可同时清除九类负面效果。',
     '清除中毒、残废、虚弱、易伤、流血、失明、嗜睡、迟缓和眩晕。这里调用治疗药剂的清除步骤，生命值保持原样。',
     '清除上述异常后，额外获得 10 回合净化屏障，适合穿过仍有气体的通路。',
     '从深渊落下后可用它处理流血和残废。燃烧与酸蚀仍要另行处理，处在毒气中时也要尽快走出去。',
     'buff/BlobImmunity buff/Bleeding buff/Cripple terrain/CHASM i/PotionOfHealing '
     'buff/Poison buff/Blindness buff/Slow buff/Vertigo buff/Weakness buff/Vulnerable buff/Drowsy'),
    ('Starflower', PROTECTION, '提高精准与闪避。守望者还可借机给多根法杖充能。',
     '给触发者 30 回合赐福，精准与闪避提高 25%。敌人踩中也会受益。',
     '在赐福之外再获得 30 回合充能。每回合为法杖额外恢复 0.25 点充能，已满的部分会浪费。',
     '远程接敌前先用掉几次充能，再回到星陨花上迎战。它在默认种子池的抽取权重只有常见种子的一半。',
     'buff/Bless buff/Recharging i/ScrollOfRecharging plant/Seedpod'),

    ('Blindweed', CONTROL, '让追兵看不清也走不快，守望者自己踩下则可隐形。',
     '通常同时施加 10 回合失明和 10 回合残废。正在追猎的怪物还会转为游荡，并被引向随机地点。',
     '改为获得 10 回合隐形。攻击与许多施法动作会提前结束隐形。',
     '把草留在转角，引追兵踩中，再用地形遮住视线。普通职业误踩会受读卷限制，先确认退路。',
     'buff/Blindness buff/Cripple buff/Invisibility terrain/DOOR'),
    ('Fadeleaf', CONTROL, '普通触发尝试同层传送，守望者在条件允许时会返回上一层。',
     '英雄会中断当前行动并尝试在本层传送。可移动的怪物也会尝试传送，固定单位跳过。目的地和免疫检查可能使传送失败。',
     '优先返回主线上一层的下楼梯附近，最低到第 1 层。楼层封锁、身处矿井或宝库、携带护符时改走同层传送流程。',
     '准备靠它从包围中撤退时，先看楼层是否封锁。身上已有护符，就别按跨层路线计算剩余补给。',
     'i/ScrollOfTeleportation i/Amulet buff/LockedFloor terrain/EXIT'),
    ('Stormvine', CONTROL, '普通目标移动方向会失控，守望者则能短暂飘浮。',
     '通常施加 10 回合眩晕。移动会随机改向，深渊附近尤其危险。',
     '改为飘浮 10 回合。可以越过深渊，经过的地面植物也会暂时避开。',
     '打算跨越深渊时，先找好另一侧能安全着陆的格子。飘浮结束会再次检查脚下的地面效果。',
     'buff/Vertigo buff/Levitation terrain/CHASM terrain/TRAP'),
    ('Swiftthistle', CONTROL, '用时间气泡绕开敌人、捡物或脱身，攻击和施法会提前打破气泡。',
     '时间气泡提供约 6 回合的行动时间，依实际耗时扣减。触发时另补 1 回合来支付当前动作。',
     '获得同样的时间气泡，并附加 1 回合极速。优先利用加速走位，动作耗时决定可走的距离。',
     '气泡内踩过的植物与陷阱会暂存位置，气泡破裂时再检查。注意已经离开的格子仍可能产生范围效果。',
     'buff/Haste i/TimekeepersHourglass terrain/TRAP plant/Trigger'),

    ('Firebloom', HAZARD, '在原格生火，即使格子里没有角色也能引燃。',
     '在植株所在格生成火焰，初始火量为 2。之后由火场与周围地形决定蔓延范围。',
     '先得到约 15 回合烈焰之力，再照常生火。本人能抵抗燃烧，周围的可燃物仍会遭殃。',
     '可投物压中烈焰花来点燃邻近路障。想保住地上的卷轴或草丛掩体时，先确认火势会往何处蔓延。',
     'buff/Burning buff/FireImbue terrain/BARRICADE terrain/HIGH_GRASS t/topic11-2'),
    ('Icecap', HAZARD, '冻结以植株为中心的九宫格，还能灭火。水中目标的基础冻结时间更长。',
     '中心与周围八格逐格检查，跳过实体阻挡格。通常冻结 10 回合，水中为 30 回合。格子里的火焰会清除，物品堆也会受冻。',
     '先得到约 15 回合寒霜之力，免疫冰冻与冻伤。周围的冻结照常结算。',
     '用投物从两格外触发，可以隔开自己和冰区。受伤会使目标提前破冰，想暂时控制敌群时先别碰它们。',
     'buff/Frost buff/FrostImbue terrain/WATER buff/Chill t/topic11-2'),
    ('Sorrowmoss', HAZARD, '对脚下的目标施毒，越深入地牢，初始毒量越高。',
     '基础毒量为 6 ＋（2 × 计量深度 ÷ 3，四舍五入）。第 6 层为 10，返程诡咒期间按第 26 层计，为 23。空格触发时没有施毒对象。',
     '先得到约 15 回合毒素之力。期间会散发毒气并免疫毒气和中毒，散气结束后免疫还会延续约 5 回合。',
     '第 6 层的 10 点初始毒量对应首次 4 点基础毒伤。狭窄通道里可让敌人追着自己踩草，守望者散气时要给友军留路。',
     'buff/Poison buff/ToxicImbue buff/AscensionChallenge plant/Mageroyal'),
    ('Rotberry', HAZARD, '踩中会返还腐莓之种。普通触发释放毒气，守望者可借它临时补足力量。',
     '在原格放出初始气量 100 的毒气，空格也能放出。植株枯萎时固定掉落 1 粒腐莓之种，黄金莲不会再多返一粒。',
     '改为力量激发，增加 1 点力量，200 回合后衰减。再次触发把增量重设为 1，并刷新衰减计时。',
     '还要找老杖匠交任务时，踩完记得拾回种子。喂给自然之履、涂镖或烹饪会消耗它。任务种子不在普通随机种子池里。',
     'buff/AdrenalineSurge encounter/Wandmaker room/RotGardenRoom encounter/RotHeart plant/Lotus'),
]

# Internal seeds for the first three of these never enter the normal seed pool.
SPECIALS = [
    ('BlandfruitBush', 'Blandfruit', '无味果丛会直接结出食物，留意地上的果实。',
     '触发时在原格掉落 1 个无味果。游戏中有对应的种子类供生成使用，但植株本身不会掉落这种种子。',
     '同样得到 1 个无味果，没有额外产物。视野内触发植物仍可配合自然助力。',
     '有炼金釜时先对照烹饪表。不同种子做出的果实用途各异，有些适合食用，有些适合投掷。',
     'i/Blandfruit formula/CookFruit terrain/ALCHEMY i/BlandfruitBush.Seed talent/NATURES_AID'),
    ('Dewcatcher', 'Dewdrop', '再生法杖特有的结露草，周围有足够空地才能收齐露珠。',
     '尝试撒出 3～6 颗露珠，数量偏向中间值。落点从周围八格中选择可通行、且并非出入口的格子，每格只选一次。',
     '产量与普通触发相同。守望者也应尽量留出植株周围的通路，额外的草地不会增加可选落点。',
     '若只有两格可选，就只尝试在这两格掉落。荒芜之地下既有种植限制，也会拦截露珠掉落。',
     'i/Dewdrop i/Waterskin i/WandOfRegrowth plant/Seedpod challenge/NO_HERBALISM'),
    ('Seedpod', 'WandOfRegrowth', '再生法杖特有的种子荚，可从默认种子池抽出多粒种子。',
     '尝试撒出 2～4 粒种子，偏向中间值。周围八格须可通行，入口与出口排除，每个落点最多选一次。',
     '与普通触发使用同一套种子池。掉落的是种子物品，捡起后再播种，才能利用守望者的种植效果。',
     '默认总权重 21。星陨花占 1，其余十种常规种子各占 2，腐莓为 0。想找腐莓仍要留意老杖匠任务。',
     'i/WandOfRegrowth plant/Dewcatcher plant/Starflower plant/Rotberry plant/Planting'),
    ('Lotus', 'encounter/Lotus', '黄金莲是固定在原地的中立单位。把种子扔到光环内的角色脚下就能立即触发。',
     '再生法杖一次消耗 3 点充能时尝试生成。范围按直线距离计算，半径等于有效杖级。每株各自判定覆盖范围，返种率取覆盖者中的最高值。',
     '把增益种子种在自己脚下即可立即发动。种给敌人时，仍按敌人的身份判定效果。守望者的特例看触发者。',
     '有效杖级 ＋5 时，半径为 5 格，返种率 60%。普通种子枯萎时检查返种，腐莓走独立规则。射手或落点在光环内，普通涂药镖也能减缓消耗。',
     'encounter/Lotus i/WandOfRegrowth plant/Planting plant/Tipping plant/Rotberry'),
]

# Route, title, art, source, locator, summary, sections, links.
GUIDES = [
    ('Planting', '种子怎么种', 'terrain/HIGH_GRASS', 'plants/Plant.java', 'protected void onThrow',
     '脚下种植耗时 1 回合，和扔种子共用落点规则。种下后通常还要再触发一次。',
     [('先选落点', '炼金釜、坑洞、有陷阱的格子会按普通投物处理。荒芜之地下种子也会落作物品，可以另作炼金和涂镖材料。'),
      ('同格已有植物', '新植株会先让旧植株枯萎，旧植株的踩踏效果随之错过。中心的高草、枯草、普通地板、余烬或装饰地板会改成草地。'),
      ('守望者的掩体', '投种或脚下种植时，周围八格里的普通地板、装饰地板、余烬和草会变成枯萎的植被。守望者可以看穿，方便借它遮住敌方视线。'),
      ('立即触发', '黄金莲光环内，落点已有角色就会立即触发。想隔空治疗自己或给敌人施毒，先看是否在光环内。')],
     'sub/WARDEN plant/Trigger plant/Lotus challenge/NO_HERBALISM terrain/FURROWED_GRASS terrain/GRASS '
     'terrain/TRAP terrain/ALCHEMY terrain/CHASM formula/SeedToPotion plant/Tipping room/PlantsRoom'),
    ('Trigger', '踩踏、投物与树肤', 'terrain/GRASS', 'plants/Plant.java', 'public void trigger',
     '植物触发时会看当下谁在格子上。即使投物的人是守望者，也要看实际踩中者的身份。',
     [('踩中与投物', '普通落地行走会压到植物，飘浮经过则避开。物品落地也可压格，空格上的烈焰花照样生火，空格上的阳春草却找不到治疗目标。'),
      ('两条树肤途径', '树肤韧甲要求英雄自己在被触发的植株上，强度为英雄等级 × 天赋点数 ÷ 3 向下取整，衰减间隔 1 回合。自然助力只要求植株在视野内，强度为 2，衰减间隔依天赋为 3 或 5 回合。'),
      ('先后顺序', '先检查上述天赋，再让植物枯萎，最后发动植物效果并更新原作日志。单纯覆盖旧植株只会使它枯萎。时间气泡或时光沙漏冻结期间，踩格判定可能延后。')],
     'talent/NATURES_AID talent/BARKSKIN buff/Barkskin plant/Planting plant/Firebloom plant/Sungrass '
     'buff/Levitation plant/Swiftthistle i/TimekeepersHourglass badge/RESEARCHER_5'),
    ('Sandals', '自然之履喂食与扎根', 'SandalsOfNature', SANDALS, 'seedChargeReqs.put(Rotberry',
     '最后喂入的种子决定扎根效果。想保留某个能力，就把那粒种子安排在最后。',
     [('喂食顺序', '三个阶段分别喂 3、5、7 粒种子。每个阶段内要求种类各异，进阶后清空清单。满级后仍能更换效果，需选择和当前效果不同的种子。'),
      ('扎根目标', '装备且摆脱诅咒、魔法免疫后，选视野内至多 3 格的位置，花 1 回合直接发动植物效果。选空格施放阳春草没有治疗目标。扎根跳过种植和枯萎，腐莓也不会返种。'),
      ('充能消耗', '')],
     'i/SandalsOfNature plant/Trigger plant/Rotberry plant/Sungrass buff/MagicImmune'),
    ('Tipping', '涂药飞镖与种子用量', 'Dart', DARTS + 'Dart.java', 'final int maxToTip',
     '1 粒种子最多涂 2 支普通飞镖。只剩 1 支时也要花掉整粒种子。',
     [('一次涂多少', '批量处理的上限取飞镖数和种子数 × 2 中较小的值，再按每两支一粒向上取整。例如 5 支飞镖配 3 粒种子，全涂要花 3 粒，选择只涂 2 支则花 1 粒。两种操作都耗时 1 回合。'),
      ('延长涂层', '常见涂层基础使用次数为 1。持久药液每点让耐久倍率增加 1 倍，三级合计 4 倍。黄金莲检查发射端与目标端，取最高保留率降低每次消耗。'),
      ('例外与回收', '腐莓飞镖固定按 5 次计，与上述加成分开处理。普通涂药镖命中耗尽涂层时，会留下可回收的普通飞镖。'),
      ('十二种涂料', '')],
     'i/Dart talent/DURABLE_TIPS plant/Lotus i/RotDart i/Crossbow'),
]


def read_data(name):
    return json.loads((DATA / f'{name}.json').read_text(encoding='utf-8'))


def build(root):
    main = root / 'core/src/main'
    java = main / 'java/com/shatteredpixel/shatteredpixeldungeon'

    def source(path):
        return (java / path).read_text(encoding='utf-8')

    def locate(path, token):
        matches = [n for n, line in enumerate(source(path).splitlines(), 1) if token in line]
        if len(matches) != 1:
            raise ValueError(f'Expected one {token!r} in {path}, got {matches}')
        return f'{path}#L{matches[0]}'

    def names(folder, prefix):
        file = main / f'assets/messages/{folder}/{folder}_zh.properties'
        return dict(re.findall(r'^' + re.escape(prefix) + r'(\w+)\.name=(.+)$',
                               file.read_text(encoding='utf-8'), re.M))

    labels = names('plants', 'plants.')
    labels.update(names('items', 'items.wands.wandofregrowth$'))
    labels['blandfruitbush'] += '丛'  # Distinguish the plant from the edible item.
    labels['lotus'] += '光环'  # The neutral unit itself has its own encounter page.
    items = {r['key']: r['name'] for r in read_data('items')}
    recipes = {r['id']: r for r in read_data('alchemy')}

    def seed_map(path):
        return dict(re.findall(r'types\.put\((\w+)\.Seed\.class,\s+(\w+)\.class\);', source(path)))

    darts = seed_map(DARTS + 'TippedDart.java')
    potions = seed_map('items/potions/Potion.java')
    charges = dict(re.findall(r'seedChargeReqs.put\((\w+)\.Seed.class,\s+(\d+)\);', source(SANDALS)))
    if not set(darts) == set(potions) == set(charges) == {row[0] for row in PLANTS}:
        raise ValueError('Seed conversion maps differ from the twelve plant notes')
    generator = source('items/Generator.java')
    seeds = generator.split('SEED.classes =')[1].split('};')[0]
    weights = generator.split('SEED.defaultProbs =')[1].split('};')[0]
    pairs = list(zip(re.findall(r'(\w+)\.Seed\.class', seeds), map(int, re.findall(r'\d+', weights))))
    expected = {key: 2 for key in potions}
    expected.update(Rotberry=0, Starflower=1)
    if len(pairs) != len(expected) or dict(pairs) != expected:
        raise ValueError('Review Seedpod and Starflower weights')
    durations = {'Blindness': 10, 'Cripple': 10, 'Invisibility': 20, 'Levitation': 20, 'Vertigo': 10,
                 'Bless': 30, 'Recharging': 30, 'BlobImmunity': 20, 'AdrenalineSurge': 200, 'Frost': 10,
                 'FrostImbue': 50, 'FireImbue': 50, 'ToxicImbue': 50}
    for buff, expected in durations.items():
        if not re.search(rf'\bDURATION\s*=\s*{expected}f;', source(f'actors/buffs/{buff}.java')):
            raise ValueError(f'Review plant durations for {buff}')
    rows = []

    def add(key, title, group, art, src, desc, sections, links):
        rows.append(dict(id='plant/' + key, name=title, group=group, art=art, src=src, desc=desc,
                         sub=group + (' · 实用专题' if group == GUIDE else ' · 植物'),
                         tags=f'植物图鉴 {key} {group} ' + ('种子' if group == GUIDE else '守望者 踩踏'),
                         sections=sections, links=list(dict.fromkeys(links.split()))))

    def effects(regular, warden, tip):
        return [['普通触发', regular], ['守望者', warden], ['实战提示', tip]]

    for key, group, desc, regular, warden, tip, links in PLANTS:
        potion, dart = potions[key], darts[key]
        seed = key + '.Seed'
        brew, cook = 'formula/SeedToPotion-' + key, 'formula/CookFruit-' + key
        fruit = recipes[cook]['name'].split(' → ')[1]
        if not {'i/' + seed, 'i/' + potion} <= set(recipes[brew]['links']):
            raise ValueError(f'Potion entry mismatch for {key}')
        sections = effects(regular, warden, tip)
        sections.append(['这粒种子还能做什么',
                         f'制药初选 · {items[potion]}\n烹饪无味果 · {fruit}\n'
                         f'飞镖涂药 · {items[dart]}\n自然之履扎根 · {charges[key]}% 充能'])
        add(key, labels[key.lower()], group, seed, locate(f'plants/{key}.java', 'public void activate'),
            desc, sections, f'i/{seed} i/{dart} {brew} {cook} i/{potion} {links} '
                            'sub/WARDEN plant/Planting plant/Sandals plant/Tipping')
    for key, art, desc, regular, warden, tip, links in SPECIALS:
        src = (locate('plants/BlandfruitBush.java', 'public void activate') if key == 'BlandfruitBush'
               else locate(WAND, f'public static class {key} extends'))
        add(key, labels[key.lower()], SPECIAL, art, src, desc, effects(regular, warden, tip),
            links + ' sub/WARDEN plant/Trigger')
    registry = source('journal/Bestiary.java').split('PLANT.addEntities(')[1].split(');')[0]
    listed = re.findall(r'(\w+)\.class', registry)
    if sorted(listed) != sorted(row['id'].split('/')[1] for row in rows):
        raise ValueError('Plant coverage differs from Bestiary.PLANT')
    for key, title, art, path, token, desc, sections, links in GUIDES:
        pairs = list(sections)
        if key == 'Sandals':
            lines = []
            for cost in sorted(set(charges.values()), key=int):
                plants = '、'.join(labels[p.lower()] for p, c in charges.items() if c == cost)
                lines.append(f'{cost}% · {plants}')
            pairs[-1] = (pairs[-1][0], '\n'.join(lines))
        elif key == 'Tipping':
            lines = [f'{labels[p.lower()]} → {items[dart]}' for p, dart in darts.items()]
            pairs[-1] = (pairs[-1][0], '\n'.join(lines))
        add(key, title, GUIDE, art, locate(path, token), desc, pairs, links)
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    rows = build(args.source)
    content = json.dumps(rows, ensure_ascii=False, indent=2) + '\n'
    target = DATA / 'plants.json'
    if args.check:
        if target.read_text(encoding='utf-8') != content:
            raise SystemExit('plants.json differs from source. Rebuild and review the changes.')
    else:
        target.write_text(content, encoding='utf-8')
    print(f'PLANTS {len(rows)} entries · 16 Bestiary.PLANT · 4 guides OK')
