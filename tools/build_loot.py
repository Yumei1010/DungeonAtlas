"""Build companion notes for the 87 existing encounter IDs from v4.0.4.

Usage: python3 tools/build_loot.py /path/to/shattered-pixel-dungeon [--check]
Pinned source: 2c0f83b57a248008c7db2c54f41c8f2a39c03475.
The player-facing explanations are curated. Guard their source assumptions,
including inherited caps, replacement drop tables and non-combat rewards.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

DATA = Path(__file__).resolve().parents[1] / 'data'
JAVA = 'core/src/main/java/com/shatteredpixel/shatteredpixeldungeon'
MOBS = 'actors/mobs/'
NORMAL, EXTRA, QUEST, NONE = '普通掉落', '特殊掉落', '任务奖励', '无战利品'


def read(name):
    return json.loads((DATA / (name + '.json')).read_text(encoding='utf-8'))


def build(source):
    encounters = read('encounters')
    index = {e['id'].split('/')[1]: e for e in encounters}
    cards = {}
    sources = {}

    def verify(path, *tokens):
        if path not in sources:
            sources[path] = (source / path).read_text(encoding='utf-8')
        code = sources[path]
        flat = re.sub(r'\s+', '', code)
        for token in tokens:
            if re.sub(r'\s+', '', token) not in flat:
                raise ValueError(f'Review {path}: {token}')
        return code

    def mob(name, *tokens):
        return verify(MOBS + name + '.java', *tokens)

    mob('Mob', 'int maxLvl = Hero.MAX_LEVEL-1;', 'if (alignment == Alignment.ENEMY)',
        'if (Dungeon.hero.lvl > maxLvl + 2) return;', 'stolen == null || !stolen.itemWasStolen()',
        'Random.Float() < lootChance()', 'RingOfWealth.dropChanceMultiplier',
        'ShardOfOblivion.lootChanceMultiplier()', 'Talent.BOUNTY_HUNTER',
        'ExoticCrystals.consumableExoticChance()', 'protected float lootChance = 0;')
    verify('actors/hero/Hero.java', 'MAX_LEVEL = 30;')
    verify('items/artifacts/MasterThievesArmband.java', 'ch).maxLvl + 2', 'ch).createLoot()',
           'setItemStolen(true)')
    verify('items/Generator.java', '0,75,20,4,1', '0,0,0,20,80',
           'WEP_T2.defaultProbs = new float[]{2,2,2,2,2,2,0}',
           'SEED.defaultProbs = new float[]{0,2,2,2,2,2,2,2,2,2,2,1}',
           'item != null ? item : randomUsingDefaults(Category.RING)')
    verify('items/potions/exotic/ExoticPotion.java',
           'PotionOfLiquidFlame.class, PotionOfDragonsBreath.class',
           'PotionOfFrost.class, PotionOfSnapFreeze.class',
           'PotionOfHealing.class, PotionOfShielding.class')
    verify('items/scrolls/exotic/ExoticScroll.java',
           'ScrollOfTransmutation.class, ScrollOfMetamorphosis.class',
           'ScrollOfRecharging.class, ScrollOfMysticalEnergy.class')
    verify('items/scrolls/ScrollOfRemoveCurse.java', 'PathFinder.NEIGHBOURS8', 'spirit.cleanse();')
    mob('npcs/NPC', 'alignment = Alignment.NEUTRAL')
    mob('npcs/DirectableAlly', 'alignment = Char.Alignment.ALLY')
    mob('npcs/VaultTokenDoor', 'tokens.quantity() >= 10', 'tokens.detachAll')
    mob('DwarfKing', 'Mob m = Reflection.newInstance(summon);', 'm.maxLvl = -2;')
    mob('YogFist', 'maxLvl = -2;', 'processFistDeath()')
    mob('Wraith', 'maxLvl = -2;')
    mob('Monk', 'Imp.Quest.oldProcess( this )')
    mob('npcs/Imp', 'spawned && oldQuest && given && !completed && Dungeon.depth != 20')
    mob('npcs/Blacksmith', 'Math.min(2000, gold.quantity()*50)', 'if (bossBeaten) favor += 1000;')

    verify('items/quest/DwarfToken.java', 'if (Imp.Quest.mirrorUsed)', 'return true;')
    # Explicit parent probes catch cases where a variant inherits the gate but
    # replaces the item or appends a guaranteed prize after the ordinary roll.
    for name, cap in dict(Rat=5, Gnoll=8, Crab=9, Slime=9, Thief=11,
                          Necromancer=14, Brute=16, DM200=17, Monk=21,
                          Elemental=20, Scorpio=27, Shaman=16).items():
        mob(name, f'maxLvl = {cap};')
    mob('Slime', 'lootChance = 0.2f;', 'Math.pow(1/4f,Dungeon.LimitedDrops.SLIME_WEP.count)',
        'Generator.randomUsingDefaults(Generator.Category.WEP_T2)', 'w.level(0)')
    mob('Thief', 'Random.oneOf(Generator.Category.RING, Generator.Category.ARTIFACT)',
        'Math.pow(1/3f, Dungeon.LimitedDrops.THEIF_MISC.count)', 'Dungeon.level.drop(item, pos)',
        'Dungeon.level.drop(new Gold(),pos)')
    mob('Necromancer', 'loot = PotionOfHealing.class;', 'lootChance = 0.2f;',
        '(6f - Dungeon.LimitedDrops.NECRO_HP.count) / 6f')
    mob('DM200', 'lootChance = 0.2f;', 'Math.pow(1/3f, Dungeon.LimitedDrops.DM200_EQUIP.count)',
        'Generator.randomWeapon(4,true)', 'Generator.randomArmor(4)')
    mob('Shaman', 'loot = Generator.Category.WAND;', 'lootChance = 0.03f;',
        'Math.pow(1/3f, Dungeon.LimitedDrops.SHAMAN_WAND.count)')
    mob('Ghoul', 'GhoulLifeLink.searchForHost(this)', 'beingLifeLinked = true')
    mob('Statue', 'buff(Corrupting.CorruptingTracker.class) == null',
        'weapon.identify(false)', 'Dungeon.level.drop(weapon, pos)')
    mob('Mimic', 'm.generatePrize(useDecks)', 'switch (Random.Int(5))',
        'items.add(reward)', 'items.add(Generator.randomUsingDefaults())', 'Dungeon.level.drop(item, pos)')

    def add(key, group, summary, sections, links, *tokens):
        if key in cards:
            raise ValueError(f'Duplicate {key}')
        e = index[key]
        path, line = e['src'].split('#L')
        code = verify(path)
        start = int(line) - 1
        lines = code.splitlines()
        if not re.search(r'\bclass ' + key + r' extends ', lines[start]):
            raise ValueError(f'Review source anchor {key}: {e["src"]}')
        # Restrict probes to this class, including any of its inner classes.
        end = start + 1
        indent = lines[start][:len(lines[start]) - len(lines[start].lstrip())]
        while end < len(lines) and lines[end].rstrip() != indent + '}':
            end += 1
        body = re.sub(r'\s+', '', ''.join(lines[start:end+1]))
        for token in tokens:
            if re.sub(r'\s+', '', token) not in body:
                raise ValueError(f'Review {key}: {token}')
        cards[key] = dict(id=e['id'], group=group, summary=summary, sections=sections,
                          links=links.split(), src=e['src'])

    def none(key, summary, detail, links, *tokens):
        add(key, NONE, summary, [('结算说明', detail)], links, *tokens)

    add('Albino', NORMAL, '神秘的肉 100% · 英雄 7 级及以下',
        [('等级上限', '沿用啮齿小鼠的经验上限 5 级。6～7 级仍有肉，8 级起跳过普通掉落。'),
         ('装备影响', '敌对个体每只判定一份。若神偷袖章已成功取走这份肉，击杀时就跳过该份。')],
        'i/MysteryMeat i/MasterThievesArmband m/Rat', 'extends Rat', 'loot = MysteryMeat.class;', 'lootChance = 1f;')
    add('GnollExile', EXTRA, '随机物品 2～3 件 · 英雄 10 级及以下',
        [('数量', '先给两件，再有 50% 机会追加一件，平均每只 2.5 件。每件按默认物品权重抽取。'),
         ('散落位置', '它取消了豺狼巡查原有的金币判定。额外物品分散在脚下和相邻八格，11 级起跳过整组奖励。')],
        'm/Gnoll i/RatSkull', 'extends Gnoll', 'lootChance = 0f;', 'if (Dungeon.hero.lvl > maxLvl + 2) return;',
        'if (Random.Int(2) == 0) items.add(Generator.randomUsingDefaults())', 'NEIGHBOURS9')
    add('HermitCrab', EXTRA, '随机护甲 1 件，另有 50% 掉肉',
        [('两次结算', '英雄 11 级及以下，先按 50% 基础概率判定神秘的肉，再额外掉一件护甲。12 级起两项都跳过。'),
         ('护甲阶级', '护甲按当前楼层生成。在下水道第 1～4 层，皮甲、链甲、鳞甲、板甲的概率依次为 75%、20%、4%、1%。')],
        'i/MysteryMeat i/LeatherArmor i/MailArmor m/Crab', 'extends Crab', 'lootChance = 0.5f;',
        'Dungeon.hero.lvl <= maxLvl + 2', 'Generator.randomArmor()')
    add('CausticSlime', EXTRA, '粘咕球 1 个，另有机会掉二阶武器',
        [('英雄 11 级及以下', '粘咕球落在相邻格。另按初始 20% 判定一把 +0 二阶近战武器。12 级起两项都跳过。'),
         ('共享递减', '普通史莱姆与蚀化史莱姆共用本局武器计数。每生成一把，后续概率降至原来的 1/4，依次为 20%、5%、1.25%……'),
         ('武器池', '短剑、手斧、长矛、铁头棍、长匕首和短柄镰等概率。镐子在此表中的权重为 0。')],
        'i/GooBlob m/Slime i/Spear', 'extends Slime', 'Dungeon.hero.lvl > maxLvl + 2', 'super.rollToDropLoot()', 'new GooBlob()')
    add('Bandit', EXTRA, '戒指或神器，另可追回被盗物',
        [('英雄 13 级及以下', '戒指和神器各占一半，神器池耗尽时改发戒指。饰物基础概率从 100% 起，与疯狂小偷共享计数。每生成一件，后续概率乘 1/3。'),
         ('追击', '逃跑时触发受击防御会落下金币。击杀时先归还仍在它身上的赃物，再检查等级和饰物。成功逃脱后它会清空赃物。')],
        'm/Thief i/Gold i/MasterThievesArmband', 'extends Thief', 'lootChance = 1f;')
    add('SpectralNecromancer', EXTRA, '祛邪卷轴 1 张，另有机会掉治疗药剂',
        [('英雄 16 级及以下', '在相邻格额外掉落祛邪卷轴。它直接生成，奇异能晶只可能替换普通掉落的药剂。17 级起两项都跳过。'),
         ('共享递减', '与死灵法师共享本局治疗药剂计数。基础概率为 20% ×（6 − 已生成瓶数）÷ 6，依次为 20%、约 16.67%、约 13.33%……第六瓶后归零。')],
        'i/ScrollOfRemoveCurse i/PotionOfHealing m/Necromancer i/ExoticCrystals',
        'extends Necromancer', 'Dungeon.hero.lvl > maxLvl + 2', 'super.rollToDropLoot()', 'new ScrollOfRemoveCurse()')
    add('ArmoredBrute', NORMAL, '鳞甲 75% · 板甲 25%',
        [('英雄 18 级及以下', '普通护甲判定的基础概率为 100%。成功后四选一，其中一份板甲、三份鳞甲，护甲属性另外随机。'),
         ('时机', '狂暴仍能维持它的行动。等它真正死亡再找装备，19 级起已超过护甲的掉落上限。')],
        'i/ScaleArmor i/PlateArmor m/Brute', 'extends Brute', 'lootChance = 1f;', 'Random.Int(4) == 0',
        'new PlateArmor().random()', 'new ScaleArmor().random()')
    add('DM201', EXTRA, '邪能碎片 1 份，另有机会掉高阶装备',
        [('英雄 19 级及以下', '额外一份邪能碎片落在相邻格。装备初始概率为 20%，与 DM-200 共用本局计数，每生成一件，后续概率乘 1/3。20 级起两项都跳过。'),
         ('装备分布', '武器、护甲各占一半。两者都用第 5 组阶级权重，四阶占 20%，五阶占 80%。')],
        'i/MetalShard m/DM200 i/ScaleArmor i/PlateArmor', 'extends DM200',
        'Dungeon.hero.lvl > maxLvl + 2', 'super.rollToDropLoot()', 'new MetalShard()')
    add('Senior', NORMAL, '馅饼 100% · 英雄 23 级及以下',
        [('食物', '沿用矮人武僧的 21 级经验上限。普通战利品改成一份馅饼，24 级起跳过。'),
         ('小恶魔任务', '新开局前往宝库取得矮人徽记。主路武僧的徽记判定只保留给已接取对应任务的旧存档。')],
        'i/Pasty m/Monk quest/Imp', 'extends Monk', 'loot = Pasty.class;', 'lootChance = 1f;')
    add('Acidic', NORMAL, '经验药剂 100% · 英雄 29 级及以下',
        [('高等级提醒', '经验上限是 27 级，28～29 级仍能取得药剂。英雄达到 30 级时，普通掉落流程会提前结束。'),
         ('特殊生成', '酸液巨蝎直接创建经验药剂，跳过常规药剂的奇异能晶替换判定。')],
        'i/PotionOfExperience m/Scorpio i/ExoticCrystals', 'extends Scorpio', 'lootChance = 1f;', 'return new PotionOfExperience()')
    add('TormentedSpirit', EXTRA, '相邻读祛邪卷轴，净化得装备',
        [('触发方法', '直接击杀没有普通战利品。让它位于英雄相邻八格中，读一张祛邪卷轴净化一只。净化奖励独立于英雄等级。'),
         ('奖励', '附魔近战武器和刻印护甲各占 50%，均解除诅咒并标明状态。若初始为 +0，另有 50% 机会提升一级。')],
        'i/ScrollOfRemoveCurse encounter/Wraith', 'extends Wraith', 'void cleanse()', 'Random.Int(2) == 0',
        'prize.level() == 0', 'Dungeon.level.drop(prize, pos)')
    add('PhantomPiranha', NORMAL, '幻影鱼肉 100% · 全等级',
        [('替换原掉落', '敌对个体死亡时判定一份幻影鱼肉，替换巨型食人鱼的神秘的肉。英雄 1～30 级都在范围内。'),
         ('取肉', '远攻或离水可能触发传送。先看它最终出现的水格，等死亡结算后再去捡。')],
        'i/PhantomMeat encounter/Piranha', 'extends Piranha', 'loot = PhantomMeat.class;', 'lootChance = 1f;')

    # Scripted rewards and inventory returns are kept distinct from a Mob roll.
    add('CrystalMimic', EXTRA, '预装的水晶宝物与仍携带的赃物',
        [('奖品', '生成时只为已有奖品解除诅咒并标记状态，跳过普通宝箱怪的额外抽奖和拟箱利齿加奖。'),
         ('抢救赃物', '击杀后释放它仍携带的物品。若逃脱时已在视野外且与英雄相距至少 6 格，它会直接消失，宝物和赃物一起丢失。')],
        'encounter/Mimic i/CrystalKey i/MimicTooth', 'extends Mimic', 'items.add(item.detach',
        'i.cursedKnown = true;', 'Dungeon.level.distance(Dungeon.hero.pos, pos) >= 6')
    statue_condition = ('例外', '掉落由死亡时直接结算，独立于英雄等级。有腐化附魔的复制标记时，原个体会跳过装备掉落，避免复制两份装备。')
    add('ArmoredStatue', EXTRA, '持有武器和护甲 · 各 1 件',
        [('实物', '正常死亡时先掉已鉴定护甲，再掉已鉴定近战武器。生成时武器带附魔，护甲带刻印，两件都解除诅咒。'), statue_condition],
        'encounter/Statue i/Corrupting', 'extends Statue', 'armor.inscribe(Armor.Glyph.random())',
        'Corrupting.CorruptingTracker.class', 'armor.identify(false)', 'Dungeon.level.drop(armor, pos)')
    for key in ('RedShaman', 'BlueShaman', 'PurpleShaman'):
        add(key, NORMAL, '随机法杖初始 3% · 英雄 18 级及以下',
            [('三种面具共用', '本局三种萨满共享法杖计数。每生成一支，后续概率降至原来的 1/3，依次为 3%、1%、约 0.33%……'),
             ('相似敌人', '英雄 19 级起跳过普通法杖判定。宝库的受俘萨满改用矮人徽记表，独立于三种面具的法杖计数。')],
            'm/Shaman encounter/VaultShaman i/RingOfWealth', 'extends Shaman')
    item_names = {it['key']: it['name'] for it in read('items')}
    for key, item, exotic, chance, percent in (
        ('FireElemental', 'PotionOfLiquidFlame', 'PotionOfDragonsBreath', '1/8f', '12.5%'),
        ('FrostElemental', 'PotionOfFrost', 'PotionOfSnapFreeze', '1/8f', '12.5%'),
        ('ShockElemental', 'ScrollOfRecharging', 'ScrollOfMysticalEnergy', '1/4f', '25%'),
        ('ChaosElemental', 'ScrollOfTransmutation', 'ScrollOfMetamorphosis', '1f', '100%')
    ):
        add(key, NORMAL, f'{item_names[item]} {percent} · 英雄 22 级及以下',
            [('普通判定', f'野生敌对个体每只独立判定，23 级起跳过。持有奇异能晶时，成功生成的{item_names[item]}有机会换成{item_names[exotic]}。'),
             ('形态区别', '己方召唤的元素没有普通掉落。' + ('宝库中的火、冰、电三种守卫另用矮人徽记表。' if key != 'ChaosElemental' else '混沌元素出现时单独抽取，出现率和卷轴掉落率分开计算。'))],
            f'i/{item} i/{exotic} i/ExoticCrystals m/Elemental', f'loot = {item}.class;', f'lootChance = {chance};')
    add('DemonSpawner', NORMAL, '治疗药剂 100% · 全等级',
        [('血巢本体', '普通治疗药剂的基础概率为 100%，英雄 30 级仍在范围内。持有奇异能晶时可能换成奥术护盾合剂。'),
         ('优先目标', '恶魔撕裂者没有这份药剂。已计入存活数量的血巢被摧毁后，存活血巢数减一，也会影响末战召唤和得分。')],
        'i/PotionOfHealing i/PotionOfShielding encounter/RipperDemon t/topic13-5',
        'maxLvl = 29;', 'loot = PotionOfHealing.class;', 'lootChance = 1f;', 'Statistics.spawnersAlive--')
    none('RipperDemon', '无普通掉落 · 药剂来自血巢',
         '它的等级门槛将常规英雄排除在掉落范围外。想补给时应寻找仍在产出撕裂者的恶魔血巢。',
         'encounter/DemonSpawner t/topic13-5', 'maxLvl = -2;')
    none('Wraith', '无普通掉落 · 留意咒缚灵',
         '普通怨灵的掉落等级上限为 0。见到咒缚灵再考虑消耗祛邪卷轴，普通怨灵没有净化装备奖励。',
         'encounter/TormentedSpirit i/ScrollOfRemoveCurse', 'maxLvl = -2;')
    add('Piranha', NORMAL, '神秘的肉 100% · 全等级',
        [('敌对个体', '英雄 1～30 级均可判定一份神秘的肉。它的基础经验为 0，食物仍按普通掉落结算。'),
         ('离水', '普通食人鱼在陆地上调用死亡流程，适合用锁链将它拉出水。幻影变体可能传送回水中。')],
        'i/MysteryMeat i/EtherealChains encounter/PhantomPiranha',
        'EXP = 0;', 'loot = MysteryMeat.class;', 'lootChance = 1f;', 'dieOnLand()')
    mimic_prize = ('额外抽奖', '保留生成时放入的物品，再等概率抽取金币、投掷武器、护甲、近战武器或戒指之一。生成时有拟箱利齿，另加一件随机物品。')
    add('Mimic', EXTRA, '预装物品 + 五选一随机奖品',
        [mimic_prize, ('结算', '击杀时一次放出携带清单中的所有物品。清单在生成时确定，击杀时的英雄等级和普通掉落倍率不会增加抽奖次数。')],
        'i/MimicTooth i/Gold encounter/CrystalMimic encounter/GoldenMimic encounter/EbonyMimic',
        'items = null;', 'MimicTooth.stealthyMimics()')
    add('GoldenMimic', EXTRA, '基础奖品 + 解咒，符合条件有 50% 升级',
        [mimic_prize, ('装备与法杖', '对奖品中的可装备物品和法杖逐件解咒，清除武器或护甲上的诅咒词条。非神器且恰为 +0 时，每件独立有 50% 机会升一级。')],
        'encounter/Mimic i/MimicTooth', 'super.generatePrize(useDecks)', 'i.level() == 0 && Random.Int(2) == 0',
        'i.cursedKnown = true;', 'i.upgrade()')
    add('EbonyMimic', EXTRA, '基础奖品再加 1 件，符合条件必升',
        [mimic_prize, ('黑檀加成', '在上述物品之外再加一件随机物品。对可装备物品和法杖解咒，清除装备上的诅咒词条。非神器且恰为 +0 时直接升一级。')],
        'encounter/Mimic i/MimicTooth', 'super.generatePrize(useDecks)', 'items.add(Generator.randomUsingDefaults())',
        '!(i instanceof Artifact) && i.level() == 0', 'i.upgrade()')
    add('Statue', EXTRA, '所持附魔近战武器 1 把',
        [('看清武器', '先检查石像持有的武器。正常死亡后原武器会被鉴定并掉在脚下，生成时附带随机附魔并解除诅咒。'), statue_condition],
        'encounter/ArmoredStatue encounter/Guardian i/Corrupting', 'weapon.enchant(Enchantment.random())')
    add('Guardian', EXTRA, '已鉴定的 +0 近战武器 1 把',
        [('守卫陷阱', '生成时武器设为 +0，并清除诅咒和附魔。召唤守卫基础经验为 0，正常死亡仍沿用活化石像的武器掉落。'), statue_condition],
        'encounter/Statue i/Corrupting', 'extends Statue', 'weapon.enchant(null)', 'weapon.level(0)')
    none('Sentry', '奖品在房间宝箱中',
         '哨卫本体免伤。宝箱有 50% 机会先尝试取本层奖品。未取得时改抽高一区域的装备，近战、投掷、护甲权重为 2∶1∶2，解咒后有 1/3 机会再升一级。',
         'i/PotionOfHaste t/topic11-4', 'extends NPC', 'void damage(int dmg, Object src)')
    verify('levels/rooms/special/SentryRoom.java', 'level.findPrizeItem()', 'Random.Int(3) == 0', 'prize.upgrade()')

    ghost = ('回报幽灵', '接取委托后在任务层完成击杀，再找悲伤幽灵从武器、护甲中选一件。地上战利品与这份报酬分别处理。')
    add('FetidRat', QUEST, '完成幽灵委托 · 本体无普通物品',
        [('击杀', '腐臭老鼠沿用普通小鼠的空掉落表。神秘的肉来自白化老鼠。'), ghost],
        'quest/FetidRat quest/GhostReward encounter/Albino', 'extends Rat', 'Ghost.Quest.process()')
    add('GnollTrickster', QUEST, '投掷武器 100% · 英雄 10 级及以下',
        [('掉落数量', '原始一叠投掷武器的数量减半，向上取整。等级设为 +0，移除诅咒及诅咒附魔并鉴定。11 级起跳过这叠武器。'), ghost],
        'quest/Trickster quest/GhostReward', 'extends Gnoll', 'loot = Generator.Category.MISSILE;',
        'lootChance = 1f;', 'drop.level(0)', 'drop.quantity((drop.quantity()+1)/2)', 'Ghost.Quest.process()')
    add('GreatCrab', QUEST, '神秘的肉 2 份 · 英雄 11 级及以下',
        [('掉落数量', '基础概率为 100%，一次给两份肉。英雄 12 级起跳过这次食物判定。'), ghost],
        'i/MysteryMeat quest/GreatCrab quest/GhostReward', 'extends Crab', 'new MysteryMeat().quantity(2)',
        'lootChance = 1f;', 'Ghost.Quest.process()')
    add('NewbornFireElemental', QUEST, '敌对个体掉元素余烬，另有机会掉液火药剂',
        [('任务材料', '敌对个体死亡时，直接掉落一份元素余烬并增加 2,000 点任务基础分。这份材料独立于普通药剂的等级上限。'),
         ('额外机会', '沿用火焰元素的普通掉落，英雄 22 级及以下有 12.5% 基础概率取得液火药剂。友方召唤物没有这两份奖励。')],
        'i/Embers i/PotionOfLiquidFlame quest/Ritual quest/WandReward', 'extends FireElemental',
        'if (alignment == Alignment.ENEMY)', 'new Embers()', 'questScores[1] += 2000')
    add('RotHeart', QUEST, '正常死亡掉腐莓之种 · 忌火',
        [('获取条件', '正常击杀掉落一颗腐莓之种，并增加 2,000 点任务基础分。由燃烧效果直接摧毁时会跳过种子和分数。'),
         ('清理触手', '摧毁核心会让本层剩余的腐莓触手依次死亡，各自仍有随机种子的判定。')],
        'i/Rotberry.Seed quest/Rotberry encounter/RotLasher quest/WandReward', 'src instanceof Burning',
        'mob.die(null)', 'new Rotberry.Seed()', 'questScores[1] += 2000')
    add('RotLasher', NORMAL, '随机种子 75% · 全等级',
        [('种子池', '英雄 1～30 级均可判定。抽中种子时，星陨花占 1/21，其他十种各占 2/21。腐莓之种权重为 0，需要击杀核心。'),
         ('避火', '核心被毁后，仍存活的触手也会走死亡结算。触手本身若被燃烧直接摧毁，会跳过普通种子。')],
        'i/Starflower.Seed encounter/RotHeart quest/Rotberry', 'loot = Generator.Category.SEED;',
        'lootChance = 0.75f;', 'src instanceof Burning', 'destroy();')
    none('CrystalWisp', '水晶灵簇无普通掉落',
         '常规掉落等级上限为 0。击杀用来解除远程威胁，暗金矿来自矿脉，矿区首领的人情另算。',
         'quest/CrystalMine i/DarkGold', 'maxLvl = -2;')
    none('CrystalGuardian', '倒地后恢复 · 无击杀奖品',
         '耗尽生命时守卫保留 1 点生命进入恢复，每次行动回复 5 点。掉在旁边的投掷物可能是先前扎在它身上的武器。',
         'quest/CrystalMine encounter/CrystalSpire', 'maxLvl = -2;', 'recovering = true;', 'HP+5', 'PinCushion.class')
    mine = ('铁匠结算', '击败矿区首领后再回去交差，可多得 1,000 人情。暗金矿每块另计 50 人情，最多计 40 块。')
    add('CrystalSpire', QUEST, '摧毁尖塔 · 交差时加 1,000 人情',
        [('动手前', '带上镐子并贴近尖塔互动。摧毁尖塔会登记矿区首领已击败，塔脚没有固定装备或暗金矿奖励。'), mine],
        'i/Pickaxe quest/CrystalMine quest/Favor', 'alignment = Alignment.NEUTRAL;', 'Blacksmith.Quest.beatBoss();')
    none('GnollGuard', '常规击杀无长矛掉落',
         '长矛的配置概率是 10%，但经验上限为 −2，普通掉落等级上限为 0。英雄从 1 级开始就会跳过这次判定。',
         'quest/GnollMine encounter/GnollSapper', 'maxLvl = -2;', 'loot = Spear.class;', 'lootChance = 0.1f;')
    none('GnollSapper', '死亡解除连线 · 无普通掉落',
         '等级上限使普通掉落判定失效。击杀价值在于解除它与守卫或地卜师的连线，再去处理受保护的目标。',
         'quest/GnollMine encounter/GnollGeomancer', 'maxLvl = -2;', 'super.die(cause); losePartner();')
    add('GnollGeomancer', QUEST, '击败地卜师 · 交差时加 1,000 人情',
        [('战场拾取', '地卜师冲刺破坏含矿石的墙壁时，矿格会掉出暗金矿。战后沿冲刺路线找矿，首领死亡处没有固定矿石奖励。'), mine],
        'i/DarkGold quest/GnollMine quest/Favor', 'Dungeon.level.map[i] == Terrain.WALL_DECO',
        'Dungeon.level.drop(new DarkGold(), i)', 'Blacksmith.Quest.beatBoss();')

    # Vault guards have bespoke tables. Some override createLoot directly,
    # others use Mob's ordinary class-based generator.
    vault = ('徽记门', '收集至少 10 枚矮人徽记后与门互动。确认开启会交出身上全部徽记。用过镜子后，再拾取的徽记会被丢弃。')
    for key, extra, original in (
        ('VaultSkeleton', '宝库骷髅改掉徽记，跳过骷髅的随机武器和递减计数。击杀前避开骨片。', 'm/Skeleton'),
        ('VaultDM100', '宝库型号用徽记替换随机卷轴。', 'm/DM100'),
        ('VaultShaman', '无论施加哪种减益，都改掉徽记，跳过萨满的法杖递减计数。', 'm/Shaman'),
        ('VaultDM200', '宝库型号只用徽记表，跳过 DM-200 的装备递减计数。', 'm/DM200'),
        ('VaultGhoul', '附近尸群能让它暂时倒地，复起前的倒地没有掉落。彻底死亡后才判定徽记。', 'm/Ghoul'),
        ('VaultGolem', '宝库魔像改掉徽记，跳过普通魔像的武器或护甲递减计数。', 'm/Golem'),
        ('VaultElemental', '火、冰、电三种形态都换成徽记，药剂和卷轴留给普通楼层的元素。', 'm/Elemental'),
    ):
        add(key, QUEST, '矮人徽记 1 枚 · 基础概率 100%',
            [('全等级', extra + '英雄 1～30 级均在掉落范围内。'), vault],
            'i/DwarfToken quest/VaultMirror ' + original, 'maxLvl = 30;', 'loot = DwarfToken.class;', 'lootChance = 1;')
        path = 'quest/vault/' + key
        if key in ('VaultSkeleton', 'VaultShaman', 'VaultDM200', 'VaultGolem'):
            mob(path, 'return new DwarfToken();')
        if key == 'VaultElemental' and mob(path).count('loot = DwarfToken.class;') != 3:
            raise ValueError('Recheck all vault elements')
    for key, danger in [('VaultSentry', '扫描区域'), ('VaultLaser', '激光路径')]:
        none(key, '宝库机关 · 无矮人徽记',
             f'这是免疫伤害的固定机关。绕开{danger}，寻找宝库内的巡逻守卫取得徽记。踩中机关还可能影响任务得分。',
             'quest/VaultMirror quest/VaultScore', 'extends NPC', 'boolean isInvulnerable(Class effect)',
             'Statistics.questScores[3] -= 100;')
    add('VaultBossElemental', QUEST, '击败巨型元素解封终室',
        [('奖励位置', '巨型元素死亡时解封宝库，黑曜石雕像要另行拾取。战场上散落的投掷武器可能是它甩下的旧弹药。'),
         ('带走藏品', '撤离前先确认拿到雕像，用宝库信标核对自己的战利品。带雕像撤离可拿 4,000 点任务基础分。')],
        'i/ImpStatue i/VaultBeacon quest/VaultElemental quest/VaultLoot', 'Dungeon.level.unseal()', 'PinCushion.class).grabOne()')

    none('Pylon', '摧毁能量塔 · 无邪能碎片',
         '塔的普通掉落等级上限为 0。摧毁活动能量塔可中断充能，邪能碎片来自 DM-300 本体，也可从 DM-201 取得。',
         't/topic13-3 i/MetalShard encounter/DM201', 'maxLvl = -2;', 'eliminatePylon()')
    for key, original, item in [('DKGhoul', 'Ghoul', '金币'), ('DKMonk', 'Monk', '食物'),
                                ('DKWarlock', 'Warlock', '随机药剂'), ('DKGolem', 'Golem', '随机装备')]:
        none(key, '国王召唤 · 无' + item + '掉落',
             f'召唤落地时，国王将随从的经验上限设为 −2。英雄从 1 级起就会跳过原型的{item}判定。皇冠由矮人国王本人掉落。',
             't/topic13-4 m/' + original + ' i/KingsCrown', 'extends ' + original, 'Property.BOSS_MINION')
    none('Larva', '末战召唤物 · 无普通掉落',
         '古神幼虫的普通掉落等级上限为 0。末战召唤的撕裂者、邪眼和巨蝎同样会跳过普通掉落。',
         't/topic13-5 encounter/DemonSpawner', 'maxLvl = -2;', 'Property.BOSS_MINION')
    if mob('YogDzewa').count('maxLvl = -2;') != 4:
        raise ValueError('Recheck final boss summons')
    for name in ('Burning', 'Soiled', 'Rotting', 'Rusted', 'Bright', 'Dark'):
        none(name + 'Fist', '古神之拳 · 无独立战利品',
             '六种拳头沿用同一掉落限制，英雄等级从 1 级起均跳过。拳头死亡会通知古神推进战斗，留好回复物资应对后续阶段。',
             't/topic13-5 encounter/Larva', 'extends YogFist')

    add('Ghost', QUEST, '武器、护甲二选一',
        [('阶级', '完成本层委托后找幽灵领奖。武器、护甲各抽一次阶级，二至五阶依次为 50%、30%、15%、5%。'),
         ('强化', '两件装备共用一次等级抽取。+0、+1、+2、+3 依次为 50%、30%、15%、5%，另有基础 20% 机会附带附魔或刻印。')],
        'quest/GhostReward i/ParchmentScrap i/DriedRose', 'new float[]{0,0,10,6,3,1}',
        'weapon.upgrade(itemLevel)', 'armor.upgrade(itemLevel)', '0.2f * ParchmentScrap.enchantChanceMultiplier()')
    add('RatKing', QUEST, '交出皇冠，取得鼠化术',
        [('交付条件', '保留第 20 层取得的矮人国王的皇冠，穿上想升级的护甲，回到第 5 层唤醒鼠王。再次交谈可选择鼠化术。'),
         ('获得方式', '奖励作用于已穿戴的护甲。鼠王对伤害免疫，攻击没有装备收益。')],
        'quest/RatKing i/KingsCrown ability/RATMOGRIFY', 'crown.upgradeArmor', 'new Ratmogrify()')
    none('Shopkeeper', '商店交易 · 无击杀奖励',
         '店主首次遇袭会警告，若至少行动一次后再次受害就会逃走。离开时会清走本层在售商品，物品堆中与出售无关的物品会留下。要买回误售的装备请先与店主交谈。',
         'i/Gold t/topic10-1', 'void flee()', 'Heap.Type.FOR_SALE', 'buybackItems')
    add('Wandmaker', QUEST, '交任务材料，两支法杖选一支',
        [('材料', '根据本层委托交出尸尘、元素余烬或腐莓之种。若想把材料留作其他用途，要权衡这支法杖的价值。'),
         ('品质', '两支法杖种类不同，各自解除诅咒并从随机初始等级提升一级。')],
        'quest/WandReward i/CorpseDust i/Embers i/Rotberry.Seed',
        'while (wand2.getClass() == wand1.getClass())', 'wand1.upgrade()', 'wand2.upgrade()')
    add('Blacksmith', QUEST, '采矿与击败首领 · 最多 3,000 人情',
        [mine, ('兑换', '交还镐子和矿石后，可用人情兑换强化、重铸或锻造。结算时达到 2,500 人情可免费取回镐子。剩余人情可一次性等额换成金币。')],
        'quest/Favor quest/Reforge quest/Smithing i/DarkGold', 'gold.detachAll', 'Quest.pickaxe = pick')
    add('Imp', QUEST, '从宝库带回一件自选藏品',
        [('撤离前', '用宝库信标选择自己的藏品。黑曜石雕像交给小恶魔，终室候选包括 +2～+4 板甲。带回物品的等级与数量受结算规则影响。'),
         ('后续商店', '新任务完成且撤离基础分至少 1,000，才满足小恶魔开店的任务条件。主路刷徽记的委托来自旧存档。')],
        'quest/VaultLoot quest/VaultScore quest/ImpShop i/VaultBeacon', 'rewardOptions.add', 'oldQuest || score >= 1000')
    none('Sheep', '绵羊消失时无食物掉落',
         '绵羊的寿命结束后会直接消失，适合临时堵路。找肉可以留意食人鱼与白化老鼠。',
         'i/StoneOfFlock i/WoollyBomb encounter/Piranha', 'extends NPC', 'destroy();', 'float lifespan')
    none('Bee', '金色蜜蜂无专属掉落',
         '蜜蜂围绕蜂蜜罐碎片或携带者活动。碎罐来自罐子破裂，击杀蜜蜂不会再生成一罐蜂蜜。',
         'i/Honeypot i/ElixirOfHoneyedHealing', 'extends Mob', 'potHolder', 'super.die(cause)')

    none('NecroSkeleton', '召唤骷髅无武器掉落',
         '召唤体经验上限为 −5，直接跳过普通骷髅的武器判定。想刷武器应找监狱常驻的骷髅。',
         'm/Necromancer m/Skeleton', 'extends Skeleton', 'maxLvl = -5;')
    none('DustWraith', '尸尘召来的怨灵无普通掉落',
         '沿用怨灵的等级限制。每只对英雄的第二、三次攻击各扣 100 点任务分。尽早把尸尘交给杖匠。',
         'i/CorpseDust quest/CorpseDust', 'extends Wraith', 'atkCount == 2 || atkCount == 3')
    none('MirrorImage', '镜像消散无装备掉落',
         '镜像属于己方。即使借用英雄武器的战斗表现，消散时也没有可拾取的武器副本。',
         'i/ScrollOfMirrorImage encounter/PrismaticImage', 'alignment = Alignment.ALLY;')
    none('PrismaticImage', '虹光幻像无装备掉落',
         '己方幻像在普通致命伤后进入短暂倒地状态，护甲外观随英雄变化，消散后没有护甲奖励。',
         'i/ScrollOfPrismaticImage encounter/MirrorImage', 'alignment = Alignment.ALLY;', 'deathTimer = 5;')
    none('GhostHero', '同伴倒下，装备留在玫瑰中',
         '幽灵被击败时会重置干枯玫瑰的充能并解除召唤。要取回借出的武器或护甲，打开玫瑰的装备界面。',
         'i/DriedRose encounter/Ghost', 'extends DirectableAlly', 'rose.charge = 0;', 'rose.ghost = null;')
    none('Ward', '哨卫元素无战利品',
         '由哨卫法杖建立的友方单位。消失时没有法杖或充能物品，继续向同一目标施法可以强化它。',
         'i/WandOfWarding encounter/WardSentry', 'extends NPC', 'alignment = Alignment.ALLY;')
    none('WardSentry', '哨卫结晶无战利品',
         '它与哨卫元素共用友方结算，升级后的结晶也没有可拆出的法杖或材料。',
         'i/WandOfWarding encounter/Ward', 'extends Ward')
    none('EarthGuardian', '归队时可转化为岩甲',
         '守卫归队时可将剩余生命转成英雄岩甲。该效果直接加在英雄身上，守卫死亡没有可拾取的护甲。',
         'i/WandOfLivingEarth', 'alignment = Alignment.ALLY;', 'addArmor(wandLevel, HP)')
    none('Lotus', '黄金莲消散无种子奖励',
         '黄金莲的种子收益来自存续期间的植物保种效果。莲花本身消失时没有专属种子。',
         'i/WandOfRegrowth', 'alignment = Alignment.NEUTRAL;', 'seedPreservation()')
    none('ShadowAlly', '暗影映像无装备掉落',
         '这是护甲技能召出的友军。天赋能强化映像的战斗表现，消散后没有英雄武器副本。',
         'ability/SHADOW_CLONE talent/PERFECT_COPY', 'extends DirectableAlly')
    none('NinjaLog', '木桩替身无材料掉落',
         '替身由烟幕技能的天赋产生，作用是留在原地吸引攻击。被摧毁后没有木料或装备。',
         'ability/SMOKE_BOMB talent/BODY_REPLACEMENT', 'alignment = Alignment.ALLY;', 'Talent.BODY_REPLACEMENT')
    none('HawkAlly', '灵能飞鹰无战利品',
         '可指挥的友军。技能结束或飞鹰被击败都不会留下专属物品。',
         'ability/SPIRIT_HAWK', 'extends DirectableAlly', 'void destroy()')
    none('LightAlly', '圣天誓盟无战利品',
         '由护甲技能召来的友方单位。退场时没有装备或可拾取的奖励。',
         'ability/POWER_OF_MANY', 'extends DirectableAlly')
    none('AllyNewBornElemental', '友方新生火元素无元素余烬',
         '召唤物处于友方时跳过普通掉落和敌对个体的余烬奖励。要完成老杖匠的任务，须通过仪式召出敌对个体。',
         'i/SummonElemental encounter/NewbornFireElemental quest/Ritual',
         'extends NewbornFireElemental', 'properties.remove(Property.MINIBOSS)')
    verify('items/spells/SummonElemental.java', 'Elemental.AllyNewBornElemental.class',
           'Buff.affect(elemental, InvisAlly.class)')

    if len(encounters) != 87 or set(cards) != set(index) or len(cards) != len(encounters):
        raise ValueError(f'Review encounter coverage: {set(index) ^ set(cards)}')
    # A link can name an input (e.g. Remove Curse), modifier, stolen item
    # or the parent creature. Only concrete reward references go in products.
    # Broad procedural pools are described in prose rather than claiming
    # every random item is a dedicated drop from every applicable enemy.
    generator = verify('items/Generator.java')

    def pool(category):
        pattern = category + r'\.classes\s*=\s*new Class<\?>\[\]\s*\{(.*?)\};'
        names = re.findall(r'([\w.]+)\.class', re.search(pattern, generator, re.S)[1])
        weights = re.search(category + r'\.defaultProbs\s*=\s*new float\[\]\{(.*?)\}', generator, re.S)[1]
        return [n for n, w in zip(names, weights.split(','), strict=True) if int(w) > 0]

    armor = ['LeatherArmor', 'MailArmor', 'ScaleArmor', 'PlateArmor']
    products = {
        'Albino': ['MysteryMeat'], 'HermitCrab': ['MysteryMeat', *armor],
        'CausticSlime': ['GooBlob', *pool('WEP_T2')], 'Bandit': ['Gold'],
        'SpectralNecromancer': ['ScrollOfRemoveCurse', 'PotionOfHealing', 'PotionOfShielding'],
        'ArmoredBrute': ['ScaleArmor', 'PlateArmor'], 'DM201': ['MetalShard', 'ScaleArmor', 'PlateArmor'],
        'Senior': ['Pasty'], 'ChaosElemental': ['ScrollOfTransmutation', 'ScrollOfMetamorphosis'],
        'Acidic': ['PotionOfExperience'], 'PhantomPiranha': ['PhantomMeat'],
        'FireElemental': ['PotionOfLiquidFlame', 'PotionOfDragonsBreath'],
        'FrostElemental': ['PotionOfFrost', 'PotionOfSnapFreeze'],
        'ShockElemental': ['ScrollOfRecharging', 'ScrollOfMysticalEnergy'],
        'DemonSpawner': ['PotionOfHealing', 'PotionOfShielding'], 'Piranha': ['MysteryMeat'],
        'GnollTrickster': [*pool('MIS_T2'), *pool('MIS_T3'), *pool('MIS_T4'), *pool('MIS_T5')],
        'GreatCrab': ['MysteryMeat'], 'NewbornFireElemental': ['Embers', 'PotionOfLiquidFlame', 'PotionOfDragonsBreath'],
        'RotHeart': ['Rotberry.Seed'], 'RotLasher': pool('SEED'), 'GnollGeomancer': ['DarkGold'],
        'Ghost': armor, 'Blacksmith': ['Pickaxe', 'Gold', 'MailArmor', 'ScaleArmor', 'PlateArmor'],
        'Imp': ['PlateArmor']
    }
    for key in ('RedShaman', 'BlueShaman', 'PurpleShaman', 'Wandmaker'):
        products[key] = pool('WAND')
    for key in ('Mimic', 'GoldenMimic', 'EbonyMimic'):
        products[key] = ['Gold']
    for key in ('VaultSkeleton', 'VaultDM100', 'VaultShaman', 'VaultDM200', 'VaultGhoul', 'VaultGolem', 'VaultElemental'):
        products[key] = ['DwarfToken']
    for key, card in cards.items():
        refs = ['i/' + item for item in products.get(key, [])]
        if len(refs) != len(set(refs)) or (refs and card['group'] == NONE):
            raise ValueError(f'Review drop references: {key}')
        card['products'] = refs
        card['links'] = list(dict.fromkeys(card['links'] + refs))
    targets = ({'i/' + key for key in item_names}
               | {'m/' + e['key'] for e in read('numbers')['mobs']}
               | {'t/' + e['id'] for e in read('guide')['topics']}
               | {e['id'] for file in ('heroes', 'encounters', 'quests') for e in read(file)})
    for card in cards.values():
        missing = set(card['links']) - targets
        if missing or not card['links'] or card['id'] in card['links']:
            raise ValueError(f"Review {card['id']} links: {missing}")
    return [cards[key] for key in index]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    cards = build(args.source / JAVA)
    path = DATA / 'loot.json'
    rendered = json.dumps(cards, ensure_ascii=False, indent=2) + '\n'
    if args.check:
        if path.read_text(encoding='utf-8') != rendered:
            raise SystemExit('Regenerate data/loot.json and inspect the changes')
    else:
        path.write_text(rendered, encoding='utf-8')
    print('LOOT', len(cards), dict(Counter(card['group'] for card in cards)),
          sum(len(card['links']) for card in cards), 'links OK')


if __name__ == '__main__':
    main()
