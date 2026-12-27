"""Supplement the 75 visible effects with internal mechanisms and champion variants.

Usage: python3 tools/build_effects.py /path/to/shattered-pixel-dungeon [--check]
Shattered Pixel Dungeon v4.0.4, 2c0f83b57a248008c7db2c54f41c8f2a39c03475.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

DATA = Path(__file__).resolve().parents[1] / 'data'
JAVA = 'core/src/main/java/com/shatteredpixel/shatteredpixeldungeon'


def build(source):
    cards = []
    folder = source / 'actors/buffs'
    champion = (folder / 'ChampionEnemy.java').read_text(encoding='utf-8')
    order = re.findall(r'buffCls = (\w+)\.class;', champion)
    if order != ['Blazing', 'Projecting', 'AntiMagic', 'Giant', 'Blessed', 'Growing']:
        raise ValueError('Review champion roll table')

    def add(key, name, art, kind, desc, tags, sections, links, *checks):
        base = 'ChampionEnemy' if key in order else key
        code = (folder / (base + '.java')).read_text(encoding='utf-8')
        declaration = re.search(r'\bclass ' + key + r' extends \w+ \{', code)
        if declaration is None:
            raise ValueError(f'Missing class {key}')
        line = code.count('\n', 0, declaration.start()) + 1
        body = code[declaration.end():]
        if key in order:
            body = body.split('public static class ', 1)[0]
        for token in checks:
            if token not in body:
                raise ValueError(f'Recheck {key}: {token}')
        row = dict(id='effect/' + key, name=name, sub=kind + ' · ' + group, art=art, desc=desc, group=group,
                   src=f'actors/buffs/{base}.java#L{line}', tags=f'状态机制 {key} {kind} {tags}',
                   sections=sections, links=links.split())
        if key in order:
            color = re.search(r'color = 0x([0-9A-F]{6});', body)[1]
            row['tint'] = [round(c / 255, 6) for c in bytes.fromhex(color)]
            row['links'].extend(['effect/ChampionEnemy', 'challenge/CHAMPION_ENEMIES'])
        cards.append(row)

    group = '状态机制'
    add('ChampionEnemy', '精英强敌的六种词缀', 'RatSkull', '抽象基类',
        '开启精英强敌挑战后，先看光环。橙色防火，紫色防长手，绿色换物理输出，蓝色找窄路，黄色找伏击位，红色尽早处理。',
        '精英怪 光环 词条 强敌 光芒 六种颜色',
        [('何时出现', '从开局计数 1 开始，每次参与精英判定减 1。到零后若敌人合格，六种词缀等概率选一种，计数再加一个间隔。第 1 层间隔为 8，第 11 层为 7，第 21 层起为 6，中间保留小数。'),
         ('哪些敌人会跳过', '按生成时的难度层数，螃蟹到第 3 层、盗贼到第 4 层、监狱守卫到第 7 层、蝙蝠到第 9 层都受保护。跳过时保留待触发的计数。'),
         ('先看周围', '精英免疫转化为盟友的效果。常规精英生成时进入游荡状态，准备好退路再开门。')],
        ' '.join('effect/' + name for name in order) + ' challenge/CHAMPION_ENEMIES effect/AllyBuff t/topic12-1',
        'immunities.add(AllyBuff.class)', '8 - Math.min(20, Dungeon.scalingDepth()-1)/10f')
    add('Regeneration', '自然回血的节奏', 'ChaliceOfBlood', '常驻机制',
        '一般情况下每 10 个时间单位恢复 1 点生命。生命已满、正在挨饿或封锁层已暂停恢复时，等待不会积累自然回复量。',
        '自然恢复 休息 回血 圣杯 再生 饥饿',
        [('为什么刚休息就回血', '每次更新累加一小份回复量，攒够 1 点才加到生命值。余量保留并随存档保存，开始休息时可能已接近下一次回复。'),
         ('圣杯与盐晶立方', '无其他修正时，诅咒圣杯会把基础间隔拉到 15。正常圣杯按等级缩短间隔，+10 时约为 2，还受神器充能速度影响。盐晶立方的修正只在没有封锁层状态时加入。')],
        'buff/Hunger buff/LockedFloor i/ChaliceOfBlood i/SaltCube t/topic6-4 buff/Healing',
        'REGENERATION_DELAY = 10', 'partialRegen += 1f / delay', '1.33f + chaliceLevel*0.667f')
    add('ShieldBuff', '多层护盾先消耗哪一层', 'Buff_20', '抽象基类',
        '护盾按使用优先级从高到低吸收伤害。前一层耗尽后，剩余伤害才交给下一层。饥饿造成的伤害直接绕过这一步。',
        '优先级 吸收伤害 护盾值 破盾 叠盾',
        [('算一次破盾', '假设先消耗的临时护盾有 4 点，普通屏障有 10 点。到达护盾阶段的伤害为 7 时，先耗尽 4 点，再扣 3 点屏障，剩下 7 点。'),
         ('刷新与增加', '基础接口 setShield 取现值和新值中较高的一项，incShield 才是追加。战士点出受衅怒火后，一层盾被耗尽即可触发对应追踪，即使还有其他护盾。')],
        'buff/Barrier buff/Hunger talent/PROVOKED_ANGER i/PotionOfShielding t/topic2-7',
        'src instanceof Hunger', 'b.shieldUsePriority - a.shieldUsePriority', 'Talent.PROVOKED_ANGER')
    add('Awareness', '觉察之泉的物堆感知', 'terrain/WELL', '短时状态',
        '英雄踏入觉察之泉后，获得 2 个时间单位的物堆感知。先打开地图看远处物品集中在哪里，再决定去向。',
        '井水 物品 觉察 感知 地图 WaterOfAwareness',
        [('能看见什么', '观察时将本层各物堆和周围八格加入感知范围。远处孤立的物堆能提示房间的位置，途中仍要寻找通路。'),
         ('何时结束', '感知结束会重新计算视野并刷新迷雾，换层前也会移除。井水揭开隐藏地形的效果在喝水时已经处理。')],
        't/topic11-3 room/MagicWellRoom terrain/WELL buff/MindVision room/GuideExplore', 'DURATION = 2f')
    add('TimeStasis', '诅咒法杖的时间停滞', 'TimekeepersHourglass', '短时状态',
        '诅咒法杖的石化效果可施加 100 个时间单位的停滞。英雄暂时隐形并失去行动能力，周围角色仍会行动。',
        '石化 时间静止 沙漏 Petrify CursedWand 时停',
        [('停滞时的保护', '英雄受伤入口会跳过伤害，也会挡住新施加的负面状态。若尚未挨饿，停滞过程还有饥饿补偿。'),
         ('恢复行动后', '停滞结束会撤回它叠加的隐形和麻痹计数，再次观察地图。先确认周围敌人的新位置。这一效果有自己的计时，区别于时光沙漏的神器能力。')],
        'i/TimekeepersHourglass buff/Invisibility buff/Paralysis buff/Hunger t/topic8-3',
        'target.invisible++', 'target.paralysed++', '!hunger.isStarving()')
    add('AllyBuff', '转化盟友也会计击杀吗', 'WandOfCorruption', '抽象基类',
        '部分转化会同时结算战利品与击杀。想拿无击杀类徽章时，先确认这次转化是否走带奖励的流程。',
        '转化 友军 腐化 无击杀 经验 掉落 affectAndLoot',
        [('转化本身', '附加成功后改为友方阵营，并解除中矢状态。精英强敌免疫这类转化。'),
         ('带奖励的转化', '通过 affectAndLoot 成功转化敌人或宝箱怪时，立即尝试掉落、登记击杀并取消本层无击杀资格。是否取得经验还看英雄等级。')],
        'buff/Corruption i/WandOfCorruption buff/PinCushion badge/NO_MONSTERS_SLAIN effect/ChampionEnemy',
        'target.alignment = Char.Alignment.ALLY', 'Statistics.qualifiedForNoKilling = false')

    group = '精英词缀'
    add('Blazing', '烈焰精英', 'Buff_36', '橙色光环',
        '近战伤害乘 1.25，自身免疫燃烧。攻击特效结算时，目标所在格若没有水就会被点燃。',
        '精英强敌 橙色 火焰 自燃 引燃',
        [('水边交战', '把水格留给自己，尽量让敌人也站在水中。水格会阻止这次点燃，同时减少击杀时周边的火源。'),
         ('最后一击先退开', '词缀移除时，所在格和周围八格中非实心、非水的格子会起火。非飞行目标掉进深坑可跳过这次引燃。')],
        'terrain/WATER buff/Burning terrain/CHASM t/topic11-2', 'return 1.25f', 'immunities.add(Burning.class)')
    add('Projecting', '索敌精英', 'Buff_36', '紫色光环',
        '近战伤害乘 1.25。若能沿可用于伸手攻击的格子在 4 步内触到英雄，它就可以隔空发动近战。',
        '精英强敌 紫色 长手 隔墙 投射 攻击距离',
        [('拐角也有风险', '额外攻击范围会绕开实心格与其他角色寻找短路径。仅仅绕出直线视野，拐角另一侧仍可能在攻击范围里。'),
         ('怎么拉开', '面对原本只会近战的敌人，拉到至少 5 格，或借连续墙角让最短路径超过 4 步。原本的远程能力仍需另防。')],
        't/topic2-8 t/topic2-3 buff/Haste', 'return 1.25f', 'PathFinder.distance[target.pos] <= 4')
    add('AntiMagic', '敌法精英', 'Buff_36', '绿色光环',
        '进入精英减伤阶段的伤害减半，结果向上取整。它还免疫敌法刻印抗性清单中的效果。',
        '精英强敌 绿色 抗魔 魔法免疫 法杖 敌法刻印',
        [('先省下法杖充能', '魔弹、雷霆、解离法杖的直接伤害来源都在清单内，魔法睡眠、魅惑与虚弱也在其中。优先考虑普通投掷武器、物理近战或绕行。'),
         ('减伤举例', '若有 9 点物理伤害进入这一步，折半后向上取整为 5。敌法精英的免疫清单与英雄穿戴敌法刻印后的减伤方式有别。')],
        'i/AntiMagic i/WandOfMagicMissile buff/MagicalSleep t/topic4-6', 'return 0.5f', 'glyphs.AntiMagic.RESISTS')
    add('Giant', '巨型精英', 'Buff_36', '蓝色光环',
        '变成大型生物，近战最远可达 2 格。进入精英减伤阶段的伤害只保留四分之一，向上取整。',
        '精英强敌 蓝色 巨人 减伤 75% 80% 狭窄 门道',
        [('窄门该站在哪里', '利用大型生物进不去的狭窄地形挡住它，自己再退一步。若两者只隔一个空门格，仍在 2 格额外近战范围内。'),
         ('为何两处描述不同', '挑战说明写着减伤 80%。v4.0.4 实际计算乘 0.25，即减伤 75%。例如进入这一步的 9 点伤害保留 3 点，1 点伤害仍保留 1 点。')],
        't/topic2-8 t/topic2-7 effect/Projecting', 'return 0.25f', 'PathFinder.distance[target.pos] <= 2')
    add('Blessed', '天佑精英', 'Buff_36', '黄色光环',
        '精准与闪避判定值都乘 4。与它互相平砍时，既容易挥空，也更容易被打中。',
        '精英强敌 黄色 天佑 命中率 伏击 四倍',
        [('四倍加在哪', '倍率作用于双方判定时的掷值。最终命中机会还要和对方的掷值比较，伤害数值本身也没有四倍加成。'),
         ('别和它赌闪避', '利用门和草丛制造满足条件的伏击，或选能稳定命中的攻击。行动前确认自身装备需力与目标是否仍在追踪你。')],
        't/topic2-5 t/topic2-6 i/WandOfMagicMissile', 'return 4f')
    add('Growing', '成长精英', 'Buff_36', '红色光环',
        '拖得越久，近战、精准与闪避越高，受到的伤害越少。先确定能否快速解决，再决定交战或绕行。',
        '精英强敌 红色 成长型 成长速度 时间叠加',
        [('多久长一次', '初值 1.19，首次更新升到 1.20。每次更新增加 0.01，再按当前倍率乘 3 四舍五入安排下一次。初期约隔 4 回合，倍率升高后间隔也变长。'),
         ('同时增强攻防', '倍率为 1.5 时，近战、精准和闪避各乘 1.5，受伤乘 1/1.5 再向上取整。进入这一阶段的 12 点伤害会剩 8 点。')],
        't/topic2-2 t/topic2-7 t/topic2-8', 'multiplier = 1.19f', 'multiplier += 0.01f', 'Math.round(3f*multiplier)')

    group = '内部规则'
    add('SuperNovaTracker', '超新星的爆炸倒计时', 'Bomb', '事件追踪',
        '诅咒法杖可能在弹道落点留下超新星。倒计时从 10 开始，预警区域逐渐扩展，视野投射半径最多为 8 格。',
        '诅咒法杖 超新星 黄光 爆炸 CursedWand',
        [('要躲多远', '爆发时，范围内每个可见且非实心的格子各引爆一枚魔法炸弹。边缘外一格仍有可能被相邻爆炸波及。尽早借厚墙遮挡，继续远离亮起的边缘。'),
         ('换层只会暂停', '追踪器会保存楼层、分支、位置与剩余时间。在其他楼层或分支时倒计时暂停，回来仍要看预警。只有触发限定为正面效果的版本才会额外保护友方。')],
        'i/Bomb t/topic8-3 buff/GravityChaosTracker effect/TimeStasis',
        'turnsLeft = 10', 'DIST = 8', 'branch != Dungeon.branch', 'new Bomb.ConjuredBomb().explode(i)')
    add('Sleep', '睡眠免疫标记', 'Buff_30', '基础判定',
        'Sleep 用于判断目标能否被催眠。实际的魔法睡眠另有状态条目，普通怪物的自然沉睡还受自身行动逻辑控制。',
        '沉睡 催眠 睡眠免疫 睡着',
        [('投符石前先看目标', '魔法睡眠在附加前会先检查目标对 Sleep 的免疫。带有固定行动属性的目标会免疫这一类睡眠。'),
         ('恢复生命看哪个条目', '魔法睡眠里的友方每次更新恢复 1 点生命，回满后醒来。恢复逻辑由 MagicalSleep 处理。')],
        'buff/MagicalSleep i/StoneOfDeepSleep buff/Drowsy effect/FlavourBuff', 'target.sprite.idle()')
    add('Speed', '旧版行动加速标记', 'Buff_41', '旧有类型',
        'Speed 保留了持续 10 个时间单位的常量与行动耗时修正。查当前极速药剂和疾速之戒，分别看极速与戒指条目。',
        '旧版 加快 移速 行动速度 极速',
        [('读懂代码', '角色若带有此标记，公共耗时计算中的速度系数乘 2，其他条件相同的行动耗时减半。这里描述的是该内部类型生效时的运算。'),
         ('哪些资料可查', '极速药剂对应 Haste。移动加速与所有行动耗时缩短会产生不同的攻击节奏，实战请按具体来源核对。')],
        'buff/Haste i/PotionOfHaste i/RingOfHaste t/topic2-2', 'DURATION = 10f')
    add('Fury', '旧版愤怒标记', 'Buff_18', '旧有类型',
        'Fury 保留了低血量检查和物理伤害加成。当前狂战士的怒气积累、爆发和恢复请查「狂暴」。',
        '旧版 狂怒 愤怒 狂战士 低血量',
        [('生命门槛', '此标记已经存在时，每次更新检查当前生命。严格高于生命上限的 50% 时移除，正好一半仍保留。低血量本身不会主动添加该标记。'),
         ('伤害修正', '角色攻击流程对已带 Fury 的攻击者施加 1.5 倍伤害修正。狂暴与受衅怒火分别使用自己的机制。')],
        'buff/Berserk sub/BERSERKER talent/PROVOKED_ANGER', 'target.HP > target.HT * LEVEL')
    add('Buff', '同名状态为什么有时会叠加', 'Guidebook', '通用基类',
        '状态附加时先检查目标免疫。成功附加后，如何叠加、持续多久、是否显示图标，都取决于具体状态和施加方式。',
        '状态叠加 重复 刷新 免疫 图标 append affect prolong',
        [('重复施加', 'append 会新建实例，允许同类状态并存。affect 会先寻找已有实例，找到后直接复用。是否额外增加层数，还要看随后对实例的操作。'),
         ('图标与持续时间', '通用基类默认隐藏图标，内部计数也能挂在角色身上。带时长参数的定时效果还要先乘目标对该状态的抗性系数。')],
        'effect/FlavourBuff effect/CounterBuff effect/TargetActTriggerBuff t/topic11-5',
        'target.isImmune( getClass() )', 'return BuffIndicator.NONE', 'duration * target.resist(buffClass)')
    add('FlavourBuff', '续时与刷新怎样区分', 'TimekeepersHourglass', '计时基类',
        '这类状态通常等待到指定时间再解除。重复施加时，使用的接口决定剩余时间是继续累加，还是延后到指定时点。',
        '叠加 刷新 持续时间 计时 affect prolong',
        [('还剩 3，再加 5', '假设没有抗性和额外修正，按内部计时计算。带时长的 affect 会在原计时上加 5，得到 8。prolong 则保留较晚的结束时刻，此时还剩 5。'),
         ('为何显示时间有差异', '很多状态的行动顺序在英雄之后，因此默认展示时间在内部剩余量上加 1。具体状态可以自行改写显示方式。')],
        'effect/Buff effect/TargetActTriggerBuff buff/Haste t/topic2-2', 'detach();', 'visualcooldown()')
    add('CounterBuff', '隐藏计数如何保存', 'RingOfWealth', '计数基类',
        '计数器专门记录累计量，能增也能减，还能保存小数。它不会自动按回合倒数。',
        '计数器 隐藏计数 财富戒 掉落 备用口粮',
        [('财富之戒的例子', '财富之戒用两份独立记录追踪额外掉落和装备掉落的进度。出现一次额外掉落后，还要单独判断这次是否给装备。'),
         ('读档与复活', '保存时会写入当前计数，读档时恢复。复活后是否保留由子类指定，财富之戒的两种掉落记录都设为保留。')],
        'i/RingOfWealth t/topic8-2 talent/CACHED_RATIONS talent/WAND_PRESERVATION', 'count += inc', 'count = bundle.getFloat(COUNT)')
    add('TargetActTriggerBuff', '持续到下次行动是多久', 'Talent_133', '行动追踪',
        '有些短时效果等角色再次行动时才触发。快慢不同的角色经过的时间可以不同，判断时先看轮到谁行动。',
        '目标行动 计时器 额外回合 钢铁之胃 液蕴机敏',
        [('先等行动，再算延长', '默认在目标下次行动时移除。如果提前设定了正的额外时间，就在那一刻启动倒计时，时间到再解除。期间再次行动也不会重置这一段计时。'),
         ('对照天赋', '钢铁之胃的进食保护和液蕴机敏的闪避部分都采用这一类追踪。液蕴机敏的精准部分另有计时和次数，查看天赋详情时分开读。')],
        'talent/IRON_STOMACH talent/LIQUID_AGILITY effect/FlavourBuff t/topic2-2', 'extraTime = Math.max(0, time)', 'spend(extraTime)')

    support = {
        'actors/Char': ['dmg *= 1.5f', 'timeScale *= 2.0f', 'Math.ceil(dmg * buff.damageTakenFactor())'],
        'actors/Actor': ['this.time < now + time'],
        'actors/buffs/MagicalSleep': ['!target.isImmune(Sleep.class)'],
        'actors/blobs/WaterOfAwareness': ['Awareness.DURATION'],
        'actors/hero/Hero': ['buff(TimeStasis.class) != null'],
        'actors/hero/Talent': ['LiquidAgilEVATracker extends TargetActTriggerBuff', 'WarriorFoodImmunity extends TargetActTriggerBuff'],
        'items/wands/CursedWand': ['TimeStasis.class, 100f', 'nova.pos = bolt.collisionPos'],
        'items/rings/RingOfWealth': ['TriesToDropTracker extends CounterBuff', 'DropsToEquipTracker extends CounterBuff'],
        'items/armor/glyphs/AntiMagic': ['RESISTS.add( WandOfMagicMissile.class )', 'RESISTS.add( MagicalSleep.class )'],
        'ui/BuffIndicator': ['CORRUPT     = 36', 'FURY        = 18']
    }
    for path, markers in support.items():
        text = (source / (path + '.java')).read_text(encoding='utf-8')
        if any(marker not in text for marker in markers):
            raise ValueError(f'Recheck {path}')
    return cards


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    records = build(args.checkout / JAVA)
    path = DATA / 'effects.json'
    output = json.dumps(records, ensure_ascii=False, indent=2) + '\n'
    if args.check:
        if output != path.read_text(encoding='utf-8'):
            raise SystemExit('Rebuild data/effects.json')
    else:
        path.write_text(output, encoding='utf-8')
    print(len(records), 'effect guides', dict(Counter(r['group'] for r in records)))
