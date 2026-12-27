"""Generate five offline boss panels, pinned to SPD v4.0.4, 2c0f83b57a248008c7db2c54f41c8f2a39c03475.

python3 tools/build_bosses.py /path/to/shattered-pixel-dungeon [--check]
"""
import argparse
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
JAVA = 'core/src/main/java/com/shatteredpixel/shatteredpixeldungeon/'
MOBS = 'actors/mobs/'


def verify(source):
    # White-space independent checks for the rules behind the arithmetic and the notes.
    checks = {
        'actors/Char': ['effectiveDamage = Math.max(effectiveDamage - dr, 0)',
                        'if (defStat >= INFINITE_EVASION)', 'if (acuStat >= INFINITE_ACCURACY)'],
        'actors/hero/Hero': ['Random.NormalIntRange(belongings.armor().DRMin(), belongings.armor().DRMax())'],
        MOBS + 'Mob': ['int defenseSkill = 0;'],
        MOBS + 'Goo': ['defenseSkill = 8;', '? 12 : 8;', 'int min = 1;', 'min*3, max*3',
                       'int attack = 10;', 'attack = 15;', 'attack *= 2;', 'HP*2 <= HT)? 1.5 : 1',
                       'Random.NormalIntRange(0,2)', 'healInc < 3', 'pumpedUp += 2',
                       'Random.Int((HP*2 <= HT) ? 2 : 5)', 'Dungeon.level.distance(enemy.pos, pos) <= 2'],
        MOBS + 'Tengu': ['defenseSkill = 15;', 'Random.NormalIntRange(6,12)', 'return 10;', 'return 20;',
                         'Random.NormalIntRange(0,5)', 'hpBracket = HT/8', 'curbracket = HP/hpBracket',
                         'HP = (curbracket-1)*hpBracket+1;', 'HP = (HT/2);',
                         '5+Dungeon.scalingDepth(),10+Dungeon.scalingDepth()*2', 'dmg -= ch.drRoll()',
                         'ch.damage(2+Dungeon.scalingDepth(), new Electricity())', 'throwFire(Tengu.this, Dungeon.hero)'],
        'levels/traps/TenguDartTrap': ['return 16;', 'return 9;'],
        'levels/traps/PoisonDartTrap': ['Random.NormalIntRange(4,8)-finalTarget.drRoll()'],
        MOBS + 'DM300': ['defenseSkill = 15;', 'return 20;', 'Random.NormalIntRange(15,25)',
                         'Random.NormalIntRange(0,10)', 'HT/4*(3-pylonsActivated)', 'HT/3*(2-pylonsActivated)',
                         'HP = threshold;', 'return supercharged ||', 'supercharged ? 2 : 1',
                         '30 + (HT - HP)/10', 'STRONGER_BOSSES) ? 2f : 3f', 'STRONGER_BOSSES) ? 7 : 9',
                         'ch.damage(Random.NormalIntRange(10,20),this)', 'ch.damage(Random.NormalIntRange(6,12),this)',
                         'Paralysis.class, Dungeon.isChallenged(Challenges.STRONGER_BOSSES) ? 5 : 3'],
        MOBS + 'Pylon': ['STRONGER_BOSSES) ? 80 : 50', 'Random.NormalIntRange(10,20)',
                         '14 + (int)(Math.sqrt(8*(dmg - 14) + 1) - 1)/2', '(targetNeighbor+5)%8'],
        'levels/CavesBossLevel': ['Random.NormalIntRange(6,12), new Electricity()'],
        MOBS + 'DwarfKing': ['defenseSkill = 22;', 'return 26;', 'Random.NormalIntRange(15,25)',
                             'Random.NormalIntRange(0,10)', 'STRONGER_BOSSES) ? 100 : 50',
                             'SECOND_PHASE_SUMMONS = 12', 'SECOND_SUMMONS_CHAL = 18', 'm.HT/totalSummons',
                             'DKBarrior.class).setShield(HT)', 'phase == 2 && shielding() == 0',
                             'shielding() <= 2*HT/3', 'shielding() <= HT/3', 'deferred.extend(dmg)',
                             'abilityCooldown -= dmgTaken/8f', 'ch.damage(Random.NormalIntRange(20,40),this)',
                             'buffs(Summoning.class).size() < 4'],
        MOBS + 'Warlock': ['int dmg = Random.NormalIntRange(12,18)', 'enemy.damage(dmg, new DarkBolt())'],
        'items/armor/glyphs/Viscosity': ['Math.max(1,(int)(damage*0.1f))', 'postpone(TICK)'],
        MOBS + 'YogDzewa': ['HP = HT = 1000;', 'return INFINITE_ACCURACY;', '1+(HT-HP)/400',
                            'Random.NormalIntRange(20,30)', 'Random.NormalIntRange(30,50)',
                            'phase == 0 || findFist() != null', 'HP = Math.max(HP,HT-300*phase)',
                            'challengeSummons.remove(0)', 'summonCooldown = -15;', 'abilityCooldown = 2;',
                            'summonCooldown = 3;', 'abilityCooldown -= dmgTaken/10f'],
        MOBS + 'YogFist': ['HP = HT = 300;', 'defenseSkill = 20;', 'return 36;', 'Random.NormalIntRange(0,15)',
                           'Random.NormalIntRange(18,36)', 'Random.NormalIntRange(22,44)', 'distance(pos,yogPos) <= 4'],
    }
    checks = {JAVA + k: v for k, v in checks.items()}
    checks['SPD-classes/src/main/java/com/watabou/utils/Random'] = ['(Float()+Float())*(max-min+1)/2f']
    code = {}
    for path, rules in checks.items():
        raw = (source / (path + '.java')).read_text(encoding='utf-8')
        stripped = ''.join(raw.split())
        for rule in rules:
            if ''.join(rule.split()) not in stripped:
                raise ValueError(f'Recheck {path} for {rule}')
        code[path] = raw
    return code


def move(name, low, high, accuracy, armor=True):
    return dict(name=name, low=low, high=high, accuracy=accuracy, armor=armor)


def stage(name, low, high, evasion, dr, moves, note, rule='normal', floor=0):
    return dict(name=name, low=low, high=high, evasion=evasion, dr=dr, moves=moves,
                note=note, rule=rule, floor=floor)


def goo(hard, hp):
    stages = []
    for enraged in (False, True):
        top = 12 if enraged else 8
        acc = 15 if enraged else 10
        notes = ('生命降至一半或更低，蓄力概率升至 1/2。' if enraged else '选择攻击时有 1/5 概率开始蓄力。')
        notes += ('蓄力只预警一次。连续在水上治疗依次回复 1、2、3 点，之后每次 3 点。'
                  if hard else '蓄力有两步预警。受伤后每次在水上行动回复 1 点。')
        notes += '退到 3 格外或切断往返弹道。回到半血以上，面板恢复初始值。'
        stages.append(stage('狂暴' if enraged else '常态', 1 if enraged else hp//2 + 1,
                            hp//2 if enraged else hp, 12 if enraged else 8, 2,
                            [move('普通攻击', 1, top, str(acc)), move('蓄力攻击', 3, top*3, str(acc*2))], notes))
    return stages


def tengu(hard, hp):
    shots = [move('远距手里剑', 6, 12, '20'), move('贴身手里剑', 6, 12, '10')]
    return [
        stage('牢房', hp//2+1, hp, 15, 5, shots + [move('毒镖直伤', 4, 8, '陷阱')],
              f'每档 {hp//8} 点生命，按当前生命整除档宽划档。单击最多进入下一档，降到 {hp//2} 点转场。'
              f'毒镖另附 {16 if hard else 9} 点中毒强度，持续伤害另计。', 'bracket', hp//2),
        stage('竞技场', 1, hp//2, 15, 5, shots + [move('炸弹', 15, 30, '范围'), move('电击装置', 12, 12, '范围', False)],
              f'仍按 {hp//8} 点划档。炸弹、装置按第 10 层计算。优先投弹，再用电击装置，投放失败时可改用火焰。'
              + ('成功投出炸弹或装置时还会尝试喷火。' if hard else '火焰与中毒按持续效果另行结算。'), 'bracket')
    ]


def dm(hard, hp):
    stages = []
    melee = move('近战', 15, 25, '20')
    rock = move('落石', 10 if hard else 6, 20 if hard else 12, '范围', False)
    for i in range(hp // 100):
        high = hp - i*100
        floor = high - 100
        note = (f'降至 {floor} 点即锁血并启动第 {i+1} 座能量塔。' if floor else '能量塔已解除，直接攻击本体。')
        note += (f'技能基础冷却 5～{7 if hard else 9} 回合。落石附加 {5 if hard else 3} 回合麻痹。'
                 '追击时踩上未通电导线可获得 30 加已损生命十分之一向下取整的护盾。')
        stages.append(stage(f'交战 {i+1}' if floor else '收尾', floor+1, high, 15, 10, [melee, rock], note, floor=floor))
        if floor:
            stages.append(stage(f'过载 {i+1}', floor, floor, 15, 10, [
                move('能量塔放电', 10, 20, '范围', False), move('带电地面', 6, 12, '范围', False), melee],
                f'本体免伤，启动耗时 {2 if hard else 3} 回合，移动速度翻倍。先拆亮起的塔（{80 if hard else 50} 生命）。'
                f'塔每轮电击周围 {3 if hard else 2} 格，单次高伤会被压缩，例如 36 点只结算 20 点。', 'guard'))
    return stages


def king(hard, hp):
    gate, count = (100, 18) if hard else (50, 12)
    melee = move('国王近战', 15, 25, '26')
    servants = [move('王庭术士法术', 12, 18, '法术', False), move('占据召唤位', 20, 40, '范围', False)]
    return [
        stage('王庭', gate+1, hp, 22, 10, [melee] + servants,
              f'每损失 8 点生命，召唤和技能冷却各缩短 1 回合。降至 {gate} 点转入王座阶段，清除此前的臣民及生命链接。', floor=gate),
        stage('王座', gate, gate, 22, 10, servants,
              f'国王停止普攻，获得 {hp} 点护盾。分三波共召唤 {count} 名臣民，每个有效标记解除时削减 25 点护盾。'
              f'护盾降至 {2*hp//3}、{hp//3} 点后可进入下一波。'
              + ('最后一波还有两只魔像。' if hard else '最后一波有术士、武僧和两只尸群。'), 'guard'),
        stage('狂怒', 1, gate, 22, 10, [melee] + servants,
              '护盾耗尽，恢复行动并加速召唤，最多同时准备 4 次。直接伤害转为延迟伤害，首次等待 1 回合，'
              '之后每次结算剩余池的 10% 向下取整，最低 1 点。', 'defer')
    ]


def yog(hard, hp):
    stages = []
    beam = move('死亡射线', 30 if hard else 20, 50 if hard else 30, '无限', False)
    for i in range(3):
        high = hp - 300*i
        floor = high - 300
        stages.append(stage(f'本体 {i+1}', floor+1, high, 0, 0, [beam],
                            f'降到 {floor} 点锁血，召唤 {2 if hard else 1} 只拳头。每损失 10 点生命，两项冷却各缩短 1 回合。'
                            '每损失 400 点生命，预瞄射线增加 1 束。若封死所有落点会撤掉最后一束。同轮交叉只结算一次。',
                            floor=floor))
        stages.append(stage(f'召拳 {i+1}', floor, floor, 0, 0, [
            beam, move('拳头近战', 18, 36, '36'), move('锈蚀之拳近战', 22, 44, '36'),
            move('光暗拳远程', 10, 20, '法术', False)],
            f'场上有拳头时本体免伤。本轮 {2 if hard else 1} 只拳头，各有 300 生命、20 闪避、0～15 基础减伤。'
            '把拳头引到离本体至少 5 格再打。近战试算只计直接伤害，拳头各自的特殊效果另看下方详情。', 'guard'))
    stages.append(stage('终局', 1, 100, 0, 0, [beam],
                        '最后一批拳头倒下后会集中召唤。射线和召唤的剩余冷却分别压到至多 2 和 3 回合。'
                        '本体剩 100 生命，优先避开瞄准线。普通闪避挡不住射线，无限闪避效果优先。'))
    return stages


def build(source):
    code = verify(source)
    rows = []
    for n, (key, name, normal, hard, phases, extra) in enumerate([
        ('Goo', '粘咕', 100, 120, goo, ['terrain/WATER']),
        ('Tengu', '天狗', 200, 250, tengu, ['trap/TenguDartTrap']),
        ('DM300', 'DM-300', 300, 400, dm, ['encounter/Pylon']),
        ('DwarfKing', '矮人国王', 300, 450, king, ['encounter/DKWarlock', 'encounter/DKMonk', 'encounter/DKGhoul', 'encounter/DKGolem']),
        ('YogDzewa', 'Yog-Dzewa', 1000, 1000, yog, ['encounter/' + k + 'Fist' for k in ('Burning', 'Soiled', 'Rotting', 'Rusted', 'Bright', 'Dark')])
    ], 1):
        text = code[JAVA + MOBS + key]
        pattern = f'STRONGER_BOSSES) ? {hard} : {normal};' if normal != hard else 'HP = HT = 1000;'
        line = next(i for i, item in enumerate(text.splitlines(), 1) if pattern in item)
        modes = [dict(hp=normal, stages=phases(False, normal)), dict(hp=hard, stages=phases(True, hard))]
        for m in modes:
            active = [s for s in m['stages'] if s['rule'] != 'guard']
            assert [v for s in active for v in range(s['high'], s['low'] - 1, -1)] == list(range(m['hp'], 0, -1))
        links = [f't/topic13-{n}', 'score/' + key, f'badge/BOSS_CHALLENGE_{n}', 'challenge/STRONGER_BOSSES'] + extra
        rows.append(dict(id=key, name=name, depth=n*5, src=MOBS + key + f'.java#L{line}', modes=modes, links=links))
    return {'bosses': rows}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = build(args.source)
    out = DATA / 'bosses.json'
    encoded = json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n'
    if args.check:
        if out.read_text(encoding='utf-8') != encoded:
            raise SystemExit('Outdated boss panels')
    else:
        out.write_text(encoded, encoding='utf-8')
    print('BOSS_DATA', len(data['bosses']), 'bosses,', sum(len(m['stages']) for b in data['bosses'] for m in b['modes']), 'stages OK')
