"""Build status records from a Shattered Pixel Dungeon v4.0.4 source checkout.

Usage: python3 tools/build_buffs.py /path/to/shattered-pixel-dungeon [--check]
Source 2c0f83b57a248008c7db2c54f41c8f2a39c03475, GPL-3.0-or-later.
Chinese localization © Evan Debenham and contributors. See licenses/shattered.txt.
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'

# Class, related links, representative trigger & duration, tactical implications.
# @ is the local class's DURATION, only used for sources that actually apply it.
NOTES = """
Burning|i/WandOfFireblast trap/BurningTrap buff/FireImbue buff/Levitation|踏入火场或被火焰波及。常规重新点燃为 @ 回合。|尽快踩进水中或利用药瓶溅水。飘浮时接触不到水面，久烧还有背包物品损失风险。
Poison|trap/PoisonDartTrap i/PoisonDart i/Sorrowmoss.Seed buff/ToxicImbue|毒镖或断肠苔可施毒，时长随来源变化。剩余整数回合数除以 3 向上取整，即下一次基础伤害。|剩 7 回合时，每回合基础伤害依次为 3、2、2、2、1、1、1。尽早处理可省下更多生命。
Bleeding|trap/GrippingTrap i/Tomahawk|跌落深渊、踩中捕兽类陷阱或被飞斧命中。每回合结算后在当前强度的一半至全值间重新取样。|伤害四舍五入，降至零时结束。初始强度相同也可能流血不同回合，跳楼后先看状态。
Ooze|trap/OozeTrap i/CausticBrew buff/Corrosion|淤泥陷阱或淤泥魔药可附着淤泥，常规持续 @ 回合。|尽快下水冲洗。若当前格可让药瓶溅水，也能洗掉友方身上的淤泥。
Corrosion|i/PotionOfCorrosiveGas trap/CorrosionTrap buff/Ooze|酸雾持续为目标补足至少 2 回合酸蚀，离开后剩余时间逐回合扣减。|伤害会随滞留时间上涨。先出雾区再处理残余效果，冲洗淤泥的方法对酸蚀无效。
Paralysis|i/ParalyticDart i/PotionOfParalyticGas buff/Frost|麻痹飞镖可使敌人麻痹 5 回合。气体可持续补充控制时间。|累积受伤越多，提前挣脱机会越大。用麻痹隔离敌人时先处理能行动的目标。
Frost|trap/FrostTrap buff/Chill buff/Burning|冰冻区域能使目标冻结。标准时长 @ 回合，具体施法可能只冻住数回合。|受伤立即破冰，在水中解冻还可能留下冻伤。先绕过冻结目标处理其他威胁。
Chill|i/WandOfFrost i/ChillingDart buff/FrostImbue|寒霜飞镖命中水中的目标时持续 @ 回合，其他地形持续 6 回合。冰霜法杖另算。|剩余时间越长，减速越明显。趁刚冻伤时拉开距离，点燃目标会驱散冻伤。
Cripple|i/Blindweed.Seed i/AdrenalineDart buff/Slow|普通目标踩中致盲草可残废 @ 回合，激素飞镖攻击敌人时取一半。|影响走位，原地攻击仍按原速度结算。卡门时优先还击或使用传送。
Slow|i/MysteryMeat buff/Cripple buff/Chill|生吃神秘的肉可能触发 @ 回合迟缓。|走路、攻击都会耗费更多时间，尽量先把肉烹熟。中招后可在安全处等效果消退。
Vertigo|i/Stormvine.Seed trap/ConfusionTrap|普通目标踩中风暴藤会眩晕 @ 回合，混乱气体也能连续施加。|临近悬崖时原地等待或远攻，避免随机迈入深渊。
Roots|i/PotionOfSnapFreeze i/WandOfRegrowth buff/Levitation|蜘蛛网可使目标缠绕 @ 回合，冰冻合剂等来源有独立时长。|倒计时结束后恢复移动。被困时仍可用传送脱身，提前飘浮可以绕过蛛网。
Blindness|i/Blindweed.Seed i/ScrollOfRetribution|普通目标踩中致盲草或受复仇卷轴影响时，标准时长 @ 回合。|受影响时读卷受限，保留非卷轴的应急手段。可借拐角迫使远程敌人走近。
Daze|i/Mace buff/Hex|决斗家使用硬头锤的重击武技能施加 @ 回合恍惚。|命中与闪避同时减半，趁效果还在继续压制强敌。
Hex|buff/Daze buff/Bless|萨满施法可附加 @ 回合幻惑。|利用门后伏击缓解命中损失。拉开射线，避免刚结束又被施加。
Vulnerable|i/Pickaxe ability/HEROIC_LEAP buff/Weakness|萨满的易伤术标准时长 @ 回合，英勇之跃也可造成短暂易伤。|增伤在护甲减免后计算，适合跟进高伤物理攻击。状态将结束时优先完成输出。
Weakness|trap/WeakeningTrap i/ScrollOfRetribution|萨满的虚弱术标准时长 @ 回合，陷阱有不同的持续时间。|物理伤害降低时改用伤害型法杖，待状态解除再近战。
Degrade|i/ScrollOfUpgrade i/ScrollOfRemoveCurse|矮人术士的攻击可临时压低装备等级，标准时长 @ 回合。|等倒计时结束再看真实面板，武器力量需求保持原值。
Doom|i/WandOfCorruption buff/Vulnerable|腐化法杖可施加持续到死亡的定命。|一般不会自行消退，优先集火已被定命的敌人，魔法输出也受益。
Amok|i/ScrollOfRage i/WandOfCorruption|盛怒卷轴可施加 5 回合狂乱，法杖另算。|引导多个敌人互相接近后再施放，自己退到走廊后方，避免成为最近的目标。
Charm|i/WandOfTransfusion i/ScrollOfSirensSong|魅音秘卷可触发 @ 回合魅惑，注魂法杖对适用目标取一半。|受伤通常会缩短 5 回合。先利用安全窗口撤退或集火另一个敌人。
Terror|i/ScrollOfTerror i/StoneOfFear buff/Dread|恐惧卷轴或恐惧符石可施加 @ 回合恐惧。|受伤会缩短 5 回合。只想分散敌群时，别立即追击逃跑者。
Dread|i/ScrollOfDread buff/Terror|在目标上成功施加魂飞魄散后，初始计时 @ 回合。|每次受伤缩短 5 回合。想保留掉落时要在目标逃离视野前解决战斗。
Corruption|i/WandOfCorruption buff/Amok|腐化法杖可将敌人转成友方，状态维持至死亡并持续损耗生命。|先削弱再尝试腐化，让转化后的盟友尽早接敌。全面净化会保留这种阵营转化。
SoulMark|sub/WARLOCK i/WandOfMagicMissile|术士使用法杖时有机会标记目标，时长为 @ 回合加法杖等级。|在标记消退前切换物理输出。对多个目标分散施法时留意自己的追击路线。
LostInventory|i/Ankh buff/Invulnerability|未祝福的重生十字架复活后，状态持续到找回行囊。|先定位行囊，靠保留下来的物品沿安全路径返回。全面净化会保留此状态。
Hunger|i/Food buff/WellFed buff/LockedFloor i/PotionOfCleansing|常规饥饿值达到 300 时饥饿，达到 450 时极度饥饿。进食可降低饥饿值。|极度饥饿时自然回复停止。预留一份食物给长距离探索，全面净化合剂也能补充饱腹度。
Drowsy|i/ScrollOfLullaby buff/MagicalSleep|催眠卷轴可使目标在 @ 回合后陷入魔法睡眠。|英雄受伤会中断催眠，到点满血也会避免入睡。想借睡眠疗伤，施法前先找掩体。
MagicalSleep|i/StoneOfDeepSleep buff/Drowsy|沉睡符石可直接施加，催眠倒计时结束也可能触发。|伤害能唤醒目标，英雄及盟友还会在回满血时醒来。清场时先避开睡着的敌人。
LockedFloor|i/Ankh buff/Hunger|首领战封锁楼层时生效，击败首领后解除。|饥饿暂时冻结，脱离交战后被动恢复受限。提前准备主动回复手段。
AscensionChallenge|i/Amulet|取得护符后选择返程，状态伴随上行过程。击败受强化的敌人能削弱诡咒。|留意呼唤、加速、减速和直接伤害几个阶段。诡咒加重时应先清敌再上楼。
PinCushion|i/ThrowingKnife|可嵌入目标的投掷武器命中后留在目标身上，击杀可回收。|优先击杀带有多件投武的目标，攻击会逃离视野的敌人时注意回收成本。
SwarmIntelTracker|challenge/SWARM_INTELLIGENCE|开启集群智能后，持续暴露会扩大呼援半径，最大 12 格。|短暂遮挡视野即可重置呼援范围。善用门和拐角切断追踪。
HeroDisguise|i/WandOfMagicMissile|诅咒法杖可能引发持续 @ 回合的外观变化。|倒计时结束后恢复原貌。职业技能保持原样，仍按原计划分配天赋。
GravityChaosTracker|i/WandOfMagicMissile|诅咒法杖可能扰乱整层重力，持续时间随机。|推移会反复发生，尽量背靠实墙并远离深渊。某些结果会让友方免疫推移。
Haste|i/PotionOfHaste buff/Stamina|饮用极速药剂可获得 @ 回合极速。|每步耗时缩短，适合脱离包围或赶路。留出最后几步的安全余量。
Stamina|i/PotionOfStamina buff/Haste|精力回复合剂可提供 @ 回合移动加速。|适合长距离折返。需要短时间摆脱追兵时，极速药剂的移速更高。
GreaterHaste|talent/LETHAL_HASTE buff/Haste|夺命余势天赋触发后可获得 4 或 6 步飞影。|每走一格消耗一次，步数用完即结束。用来跨过敌人射线或转移到掩体。
Adrenaline|i/AdrenalineDart buff/Cripple|激素飞镖命中盟友可提供 @ 回合增益。|让友军快速接敌，战斗开始后再施加，减少赶路浪费。
AdrenalineSurge|i/Rotberry.Seed sub/WARDEN|守望者触发腐莓植株可获得 1 点力量，@ 回合后衰减。|提前估算临时加成消退后的力量，避免关键阶段装备超重。
Levitation|i/PotionOfLevitation buff/Burning buff/Roots|饮用浮空药剂可飘浮 @ 回合。|跨越深渊后先确认落脚点安全。落地会重新触发地面效果，留意当前位置的陷阱。
Invisibility|i/PotionOfInvisibility sub/ASSASSIN buff/Preparation|隐形药剂提供 @ 回合隐形。|攻击或大部分主动魔法会提前解除。先绕到合适位置再出手。
Shadows|buff/Hunger buff/Invisibility|进入花园的庇护区域后触发，离开或接触敌人时结束。|适合等待和观察敌人走位，出手前先规划暴露后的撤退路线。
Healing|i/PotionOfHealing challenge/NO_HEALING|常规治疗药剂的基础总治疗量为生命上限的 80% 加 14 点，向下取整。每回合按剩余治疗量的 25% 四舍五入，至少 1 点，直到耗尽或回满。|治疗需要时间，预判接下来的伤害后提前饮用。开启禁用治疗药剂的挑战时会改为中毒。
WellFed|i/MeatPie challenge/NO_FOOD buff/Hunger|全肉大饼提供 450 回合饱腹，节食挑战下为 150 回合。|每隔 18 回合可额外恢复 1 点生命。适合安排长时间探索或回头炼金。
Barkskin|i/PotionOfEarthenArmor talent/BARKSKIN|大地护甲合剂提供 2 加英雄等级除以 3 向下取整的树肤强度，每 50 回合降 1 点。|强度耗尽后结束，多个来源只取最高值。尽量把高强度窗口留给近战群敌。
ArcaneArmor|i/ElixirOfArcaneArmor buff/Barkskin|抗魔秘药初始强度为 5 加英雄等级的一半向下取整，每 80 回合降 1 点。|每次抵挡 0 至当前强度的魔法伤害，强度归零后消退。仍应利用掩体避开法术。
Barrier|i/PotionOfShielding i/WandOfTransfusion|常规模式下，奥术护盾合剂提供生命上限的 60% 加 10 点护盾，向下取整。注魂法杖也能提供护盾。|护盾会随时间和受击消耗，耗尽后解除。临近接敌再获取护盾，利用短期缓冲换取攻击机会。
HoldFast|talent/HOLD_FAST buff/Combo|学习天赋后原地等待生效，移动后解除。|据守门口可同时保持护甲、连击和护盾。三级天赋会暂停相关衰减。
Invulnerability|i/Ankh buff/LostInventory|重生十字架提供的短暂无敌标准时长为 @ 回合。|复活后优先离开危险区域，趁保护还在时处理身旁威胁。
LifeLink|talent/LIFE_LINK ability/POWER_OF_MANY|矮人国王可与部下建立 100 回合联结，牧师的圣天誓盟也有对应天赋。|时间耗尽或联结对象消失后结束。考虑被分摊的伤害，优先打掉较弱的连接对象。
Bless|i/Starflower.Seed talent/BLESS|触发星陨花可获得 @ 回合赐福，牧师法术有单独时长。|适合需要反复命中的近战和投掷，等敌人靠近后再触发。
Light|i/Torch challenge/DARKNESS|点燃火把按 @ 回合的标准时长施加发光。|在黑暗区域提前照明，接近熄灭时寻找有掩体的路线。
MindVision|i/PotionOfMindVision i/ScrollOfRetribution|饮用灵视药剂后可感知全层生物，持续 @ 回合。|搭配作用于视野目标的卷轴使用，注意卷轴对自己的副作用。
MagicalSight|i/PotionOfMagicalSight buff/MindVision|魔能透视合剂持续 @ 回合。|隔墙查看周围地形和敌人，提前挑选可供射击的安全位置。
Foresight|i/ScrollOfForesight buff/MagicalSight|先见秘卷提供 @ 回合危险预知。|抓紧探索未知区域。揭示陷阱后仍须绕行，或用飘浮越过。
RevealedArea|talent/SEER_SHOT i/SpiritBow|天赋触发时揭示目标区域，持续时间为 5 回合乘以天赋等级。|监视转角和门后的敌人，在视野消退前调整站位。
BlobImmunity|i/PotionOfPurity i/PotionOfToxicGas|饮用净化药剂可提供 @ 回合环境保护。|进入毒气区前先饮用，计时结束前撤出。已中毒时还应处理身上的毒素。
MagicImmune|i/ScrollOfAntiMagic|阅读驱魔秘卷后持续 @ 回合。|戒指和法杖等也会暂时失效，先确认自身力量和退路，再用来对抗施法者。
FireImbue|i/ElixirOfDragonsBlood buff/Burning|龙血秘药提供 @ 回合烈焰之力。|对易燃敌人使用高频物理攻击。离开火场后再等增益结束，避免余火。
FrostImbue|i/ElixirOfIcyTouch buff/Chill|晶触秘药提供 @ 回合寒霜之力。|趁增益存在时连续命中并累积冻伤，减速后拉开距离。
ToxicImbue|i/ElixirOfToxicEssence buff/Poison|毒粹秘药提供 @ 回合毒素之力，结束后还有短暂毒素保护。|移动引导追兵穿过毒雾，提前让友军避开路线，别在残留毒气里久等。
Recharging|i/ScrollOfRecharging i/MagesStaff|充能卷轴提供 @ 回合充能。|在多根法杖都缺充能时使用，及时施法腾出充能空间。
ArtifactRecharge|i/ScrollOfMysticalEnergy buff/Recharging|魔能秘卷可让神器加速充能 @ 回合。|倒计时期间多观察神器的实际充能变化，尽量避开满充能时使用。
EnhancedRings|talent/ENHANCED_RINGS hero/ROGUE|戒指强化天赋在使用神器时触发，每级持续 3 回合。|戒指等级会在效果结束后恢复。把神器安排在需要戒指加成的行动之前。
PhysicalEmpower|talent/STRENGTHENING_MEAL|对应天赋进食后获得 2 或 3 次强化命中，各增加 3 点伤害。|次数用完结束。预留给高威胁目标，减少对残血敌人的溢出伤害。
WandEmpower|talent/EMPOWERING_MEAL|对应天赋进食后强化接下来 3 次伤害型法杖攻击，额外伤害为 2 或 3 点。|按攻击次数消耗，可提前进食并把加成留给远程强敌。
ScrollEmpower|talent/INSCRIBED_POWER|学习对应天赋后阅读卷轴会强化法杖，持续次数受天赋等级与触发来源影响。|用完指定施法次数后结束。优先选用等级收益明显的法杖。
PrismaticGuard|i/ScrollOfPrismaticImage|虹卫秘卷召唤的守卫在待命时显示此状态，发现敌人后转入战斗。|待命时可恢复生命，下一战前留出恢复空间，避免守卫直接陷入围攻。
Berserk|sub/BERSERKER i/BrokenSeal|狂战士受物理攻击积怒，达到 100% 后可主动狂暴。|护盾耗尽后结束并进入恢复期。生命偏低时留意护盾流失，提前准备回复手段。
Combo|sub/GLADIATOR talent/CLEAVE|角斗士命中后通常有 5 回合续接连击，部分天赋能延长窗口。|倒计时结束会清空连击。无法及时接近下个目标时，用投掷武器衔接。
Momentum|sub/FREERUNNER|疾行者移动累积动量，最多 10 点，每点支持 2 回合逸动。|停步会快速消耗动量。接敌前开启逸动可利用额外闪避，结束后需要恢复。
MonkEnergy|sub/MONK talent/COMBINED_ENERGY|武僧击败敌人后获得内力，保留至施展武功时消耗。|接近上限时先用武功腾出空间，再收割下一批敌人。
Preparation|sub/ASSASSIN i/CloakOfShadows buff/Invisibility|刺客进入隐形时开始准备，隐形第 1、3、5、9 回合进入各阶段，基础伤害加成依次为 10%、20%、35%、50%。解除隐形后结束。|确认斩杀范围后再出手，提前使用攻击性魔法可能打断蓄势。
SnipersMark|sub/SNIPER i/SpiritBow|狙击手用投掷武器命中后标记目标，基础 @ 回合，部分效果可延长。|在标记消退前使用灵能弓特殊攻击。伤害强化的狙杀耗时较长，先保证安全距离。
"""

SPECIAL_NAMES = {'Hunger': 'hungry', 'Berserk': 'berserk', 'Momentum': 'momentum'}
SPECIAL_DESCS = {
    'GravityChaosTracker': 'desc_intro', 'Berserk': 'angered_desc', 'Momentum': 'running_desc'
}
GROUPS = {'POSITIVE': '增益', 'NEGATIVE': '减益', 'NEUTRAL': '中性'}


def constant_tint(code):
    """Only accept an unconditional, single hardlight call on the outer buff."""
    code = re.sub(r'//[^\n]*|/\*.*?\*/', '', code, flags=re.S)
    channel = r'(\d+(?:\.\d+)?)[fF]?'
    pattern = (r'^\tpublic void tintIcon\(Image icon\)\s*\{\s*icon\.hardlight\(\s*'
               + r'\s*,\s*'.join([channel] * 3) + r'\s*\);\s*\}')
    match = re.search(pattern, code, re.M)
    return [float(x) for x in match.groups()] if match else None


def build(source):
    java = source / 'java/com/shatteredpixel/shatteredpixeldungeon'
    text = (source / 'assets/messages/actors/actors_zh.properties').read_text(encoding='utf-8')
    msg = dict(line.split('=', 1) for line in text.splitlines() if line.startswith('actors.buffs.'))
    icons = dict(re.findall(r'public static final int (\w+)\s*=\s*(\d+);',
                            (java / 'ui/BuffIndicator.java').read_text(encoding='utf-8')))
    healing = (java / 'items/potions/PotionOfHealing.java').read_text(encoding='utf-8')
    cures = set(re.findall(r'Buff.detach\(\s*ch,\s*(\w+)\.class', healing))
    cards = []
    for note in NOTES.strip().splitlines():
        key, refs, effect, tactic = note.split('|')
        filename = f'actors/buffs/{key}.java'
        code = (java / filename).read_text(encoding='utf-8')
        start = code.index('class ' + key + ' ')
        lineno = code.count('\n', 0, start) + 1
        symbol = next(n for n in re.findall(r'BuffIndicator\.([A-Z_]+)\b', code) if n != 'NONE')
        icon = int(icons[symbol])
        flag = re.search(r'\btype\s*=\s*(?:Buff\.)?buffType\.(\w+)', code)
        group = GROUPS[flag[1] if flag else 'NEUTRAL']
        prefix = f'actors.buffs.{key.lower()}.'
        name = msg[prefix + SPECIAL_NAMES.get(key, 'name')]
        if key == 'HoldFast':
            desc = '战士据守原地时获得额外护甲，并减缓连击与护盾的衰减。各级额外护甲分别为 1～2、2～4、3～6 点。'
        else:
            raw = msg[prefix + SPECIAL_DESCS.get(key, 'desc')]
            # Drop live counters, preserving paragraphs and literal percentages.
            lines = raw.replace('_', '').replace('%%', '％').split(r'\n')
            desc = '\n'.join(s.strip() for s in lines if not re.search(r'%(?:\d+\$)?(?:\.\d+)?[dsf]', s)).strip().replace('％', '%')
            desc = re.sub(r'\n{3,}', '\n\n', desc).removesuffix('被卡住的物品如下：').strip()
        if '@' in effect:
            effect = effect.replace('@', re.search(r'\bDURATION\s*=\s*(\d+)f;', code)[1])
        links = refs.split()
        sections = [['触发与持续', effect], ['实战提示', tactic]]
        remove = []
        if key in cures:
            remove.append('治疗药剂')
            links.append('i/PotionOfHealing')
        if group == '减益' and key != 'LostInventory' and 'extends AllyBuff' not in code:
            remove.append('全面净化合剂')
            links.append('i/PotionOfCleansing')
        if remove:
            sections.append(['解除途径', '、'.join(remove) + '可解除该状态。'])
        if not name or not desc or not 0 <= icon <= 85:
            raise ValueError(key)
        cards.append(dict(id='buff/' + key, name=name, sub=f'{group} · 状态效果', art=f'Buff_{icon}',
                          desc=desc, group=group, src=f'{filename}#L{lineno}', icon=icon,
                          tags=' '.join([key, symbol, '状态 效果 Buff'] + remove),
                          sections=sections, links=links))
        tint = constant_tint(code)
        if tint is not None:
            cards[-1]['tint'] = tint

    def read(file):
        return json.loads((DATA / (file + '.json')).read_text(encoding='utf-8'))

    known = {'i/' + row['key'] for row in read('items')}
    known.update(row['id'] for file in ['heroes', 'challenges', 'world'] for row in read(file))
    ids = {row['id'] for row in cards}
    if len(ids) != len(cards):
        raise ValueError('Duplicate buff')
    for row in cards:
        refs = set(row['links'])
        if len(refs) != len(row['links']) or refs - known - ids or row['id'] in refs:
            raise ValueError((row['id'], refs - known - ids))
    return cards


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    cards = build(args.checkout / 'core/src/main')
    path = DATA / 'buffs.json'
    output = json.dumps(cards, ensure_ascii=False, indent=2) + '\n'
    if args.check:
        if output != path.read_text(encoding='utf-8'):
            raise SystemExit('Rebuild data/buffs.json')
    else:
        path.write_text(output, encoding='utf-8')
    print(len(cards), 'buff records', dict(Counter(r['group'] for r in cards)))
