"""Rebuild the offline hero index from a local Shattered Pixel Dungeon v4.0.4 checkout.

Run python3 tools/build_heroes.py /path/to/shattered-pixel-dungeon
Pinned revision 2c0f83b57a248008c7db2c54f41c8f2a39c03475. Localized text and
artwork © Evan Debenham and contributors, GPL-3.0-or-later. See licenses/shattered.txt.
"""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
HERO = "actors/hero/"
# Presentation order follows HeroClass.initHero. Items marked identify() without
# collect() belong to the knowledge list, not the starting inventory.
KIT = {
    "WARRIOR": ("WornShortsword ThrowingStone BrokenSeal", "PotionOfHealing ScrollOfRage",
                "破旧的短剑、投石 ×3，破损纹章附在布甲上。换甲时可以转移纹章及它携带的一级升级。"),
    "MAGE": ("MagesStaff WandOfMagicMissile", "ScrollOfUpgrade PotionOfLiquidFlame",
             "法师魔杖，初始已灌注魔弹法杖。魔杖比普通法杖多 1 点充能上限，自动充能也更快。"),
    "ROGUE": ("Dagger CloakOfShadows ThrowingKnife", "ScrollOfMagicMapping PotionOfInvisibility",
              "匕首、暗影斗篷、飞刀 ×3。斗篷已装备并激活。"),
    "HUNTRESS": ("Gloves SpiritBow", "PotionOfMindVision ScrollOfLullaby",
                 "镶钉手套和灵能弓。灵能弓的魔法箭矢可重复发射，随英雄等级成长。"),
    "DUELIST": ("Rapier ThrowingSpike", "PotionOfStrength ScrollOfMirrorImage",
                "刺剑和飞刺 ×2。刺剑的武技会随时间恢复充能。"),
    "CLERIC": ("Cudgel HolyTome", "PotionOfPurity ScrollOfRemoveCurse",
               "权杖和神圣法典。法典已装备并激活，初始可施放神导之光、神圣武器和神圣护甲。"),
}
COST_NOTES = {
    "HEROIC_LEAP": "二段跳跃在连跳窗口内按投入点数再乘 0.84 的对应次方。",
    "CHALLENGE": "连续淘汰在前一场决斗结束后的窗口内按投入点数再乘 0.84 的对应次方。",
    "SMOKE_BOMB": "隐形时，烟幕潜行按投入点数额外乘 0.84 的对应次方。此时跳过致盲和其他天赋效果。",
    "DEATH_MARK": "触发双重印记时，额外乘以 0.707 的对应天赋点数次方。",
    "SHADOW_CLONE": "分身在场时，下达指令的充能消耗为 0。",
    "SPIRIT_HAWK": "灵能飞鹰在场时，下达指令的充能消耗为 0。",
    "POWER_OF_MANY": "圣天誓盟在场时，下达指令的充能消耗为 0。",
    "WARP_BEACON": "返回时扣除充能。跨层返回需投入长途传送天赋，消耗额外乘以（1.833 − 0.333 × 天赋点数）。",
    "TRINITY": "实际消耗依模拟效果而变。基础值为 25。虚空锁链、先见护符、时光沙漏乘 1.4，"
               "稀有附魔与刻印、焰浪与再生法杖、干枯玫瑰、无序魔典、骷髅钥匙乘 2。位格法术另消耗法典充能。",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def messages(path):
    entries = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith(("actors.hero.", "items.wands.")):
            continue
        key, text = line.split("=", 1)
        entries[key.removeprefix("actors.hero.")] = text.replace(r"\n", "\n").replace("_", "").strip()
    return entries


def anchor(file, source, start):
    return file + "#L" + str(source.count("\n", 0, start) + 1)


def talent_effects(text, cap):
    # Both blank-line and single-line separators appear in the Chinese file.
    pieces = re.split(r"(?m)^\+([1-4])[：:]", text)
    require(pieces[1::2] == list("1234"[:cap]), "Unexpected rank layout " + text)
    sections = []
    for rank, effect in zip(pieces[1::2], pieces[2::2]):
        effect, _, notes = effect.strip().partition("\n\n")
        sections.append(["+" + rank, effect])
        if notes:
            sections.append(["触发细节", notes])
    effects = [effect for title, effect in sections if title.startswith("+")]
    require(len(set(effects)) == cap and all(effects), "Blank or repeated talent effect " + text)
    # Compare normalized paragraphs to catch lost introductions or shared notes.
    joined = [pieces[0].strip()] + [(title if title.startswith("+") else "") + val for title, val in sections]
    def plain(value):
        return re.sub(r"\s+", "", re.sub(r"(\+[1-4])[：:]", r"\1", value))

    require(plain("".join(joined)) == plain(text), "Missing talent text " + text)
    return pieces[0].strip(), sections


def build(source):
    java = source / "java/com/shatteredpixel/shatteredpixeldungeon"
    msgdir = source / "assets/messages"
    zh = messages(msgdir / "actors/actors_zh.properties")
    wand_text = messages(msgdir / "items/items_zh.properties")
    items = {item["key"]: item for item in json.loads((DATA / "items.json").read_text(encoding="utf-8"))}
    def read(name):
        return (java / name).read_text(encoding="utf-8")

    hero_file, sub_file, talent_file = [HERO + name + ".java" for name in ("HeroClass", "HeroSubClass", "Talent")]
    heroes, subs, talents = map(read, (hero_file, sub_file, talent_file))
    icons = dict(re.findall(r"public static final int (\w+)\s*=\s*(\d+);", read("ui/HeroIcon.java")))
    enum = talents[:talents.index("public static class")]
    talent_defs = {}
    for m in re.finditer(r"\b([A-Z_]+)\((\d+)(?:,\s*(\d+))?\)", enum):
        key, number, cap = m.groups()
        talent_defs[key] = (int(number), int(cap or 2), anchor(talent_file, talents, m.start()))
    require(len(talent_defs) == 160 and "0, 2, 7, 13, 21, 31" in talents, "Check v4.0.4 talents")
    starting = defaultdict(list)
    for key, choices in re.findall(r"case (\w+):(?: default:)?\s*Collections.addAll\(tierTalents, ([A-Z, _]+)\);", talents):
        starting[key].append(choices.split(", "))
    specs = list(re.finditer(r"\b([A-Z]+)\( HeroSubClass\.(\w+), HeroSubClass\.(\w+) \)", heroes))
    branches = re.findall(r"return new ArmorAbility\[\]\{(.+?)\};", heroes)
    require(len(specs) == len(branches) == 6, "Unexpected class count")
    armor = read(HERO + "abilities/ArmorAbility.java")
    default_cost = int(re.search(r"baseChargeUse = (\d+)", armor)[1])
    pages = {}
    parents = defaultdict(list)
    tiers = {}

    def add(ref, title, caption, img, fallback, description, group, src, tags="", **fields):
        require(ref not in pages, "Duplicate card " + ref)
        pages[ref] = dict(id=ref, name=title, sub=caption, art=img, fallback=fallback, desc=description,
                          group=group, src=src, tags=tags, sections=[], links=[], **fields)
        return pages[ref]

    def assign(page, tier, keys):
        for key in keys:
            require(key in talent_defs and tiers.setdefault(key, tier) == tier, key)
            parents[key].append(page)
            page["links"].append("talent/" + key)

    def wand_effects(page, field):
        effects = []
        for key, item in items.items():
            if key.startswith("WandOf"):
                effects.append("【" + item["name"] + "】" + wand_text[f"items.wands.{key.lower()}.{field}"])
        require(len(effects) == 13, "Missing imbue effects")
        page["sections"].append(["十三种灌注效果", "\n\n".join(effects)])
        page["links"] += ["i/MagesStaff", "t/topic8-4"]

    def ability(hero_id, name, group, fallback):
        rat = not hero_id
        prefix = "" if rat else hero_id.lower() + "/"
        file = HERO + "abilities/" + prefix + name + ".java"
        code = read(file)
        key = re.search(r"return HeroIcon\.([A-Z_]+);", code)[1]
        icon = int(icons[key])
        match = re.search(r"baseChargeUse\s*=\s*(\d+)", code)
        cost = int(match[1]) if match else default_cost
        msg = "abilities." + prefix.replace("/", ".") + name.lower()
        owner = "鼠王" if rat else group
        title = zh[msg + ".name"]
        loc = anchor(file, code, code.index("public class " + name))
        page = add("ability/" + key, title, owner + " · 护甲技能", "HeroIcon_" + str(icon),
                   fallback, zh[msg + ".desc"], group, loc, name + " 皇冠 英雄护甲", icon=icon, cost=cost)
        siblings = re.search(r"return new Talent\[\]\s*\{([^}]+)\}", code)[1]
        skills = re.findall(r"Talent\.([A-Z_]+)", siblings)
        require(len(skills) == 4 and skills[-1] == "HEROIC_ENERGY", name)
        assign(page, 4, skills)
        note = COST_NOTES.get(key, "")
        energy_title = "阴勇能量" if rat else "英勇能量"
        page["sections"] = [
            ["获得方式", "穿上护甲，把矮人国王的皇冠交给鼠王，确认以鼠化术改造护甲。" if rat
             else "穿上护甲后使用矮人国王的皇冠，在本职业的三项护甲技能中选择" + title + "。"],
            ["护甲充能", f"基础消耗 {cost} 点。{energy_title}每级的消耗倍率依次为 0.88、0.77、0.68、0.60。" + note],
            ["充能回复", "新制英雄护甲拥有 50 点充能，上限 100。自然恢复生效时每回合基础回复 0.2 点，受能量之戒影响。"]
        ]
        if key == "ELEMENTAL_BLAST":
            wand_effects(page, "eleblast_desc")
        if key == "ELEMENTAL_STRIKE":
            page["sections"].append(["无附魔时", zh[msg + ".generic_desc"]])
        if hero_id:
            page["links"] += ["hero/" + hero_id, "i/" + fallback]
        page["links"] += ["i/KingsCrown", "i/RingOfEnergy"]
        return page["id"]

    for spec, branch in zip(specs, branches):
        key, sub_a, sub_b = spec.groups()
        base = "heroclass." + key.lower()
        group = zh[base]
        fallback = key.title() + "Armor"
        kit, identified, initial = KIT[key]
        kit, known = kit.split(), ["ScrollOfIdentify"] + identified.split()
        method = heroes.index("private static void init" + key.title() + "(")
        source_link = anchor(hero_file, heroes, method)
        body = heroes[method:].split("\n\t}", 1)[0]
        require(all("new " + x + "(" in body for x in kit + known[1:]), "Check starting inventory " + key)
        hero = add("hero/" + key, group, "初始职业 · 英雄", "Hero_" + key, fallback,
                   zh[base + "_desc_short"], group, source_link, key.title() + " 职业 开局 装备")
        unlock = zh[base + "_unlock"].rstrip("。") + "。"
        if key == "DUELIST":
            unlock = "力量达标时装备一把 2 阶或更高阶的近战武器。若武器尚未鉴定，力量还须达到其 +0 时的需求。"
        hero["kit"] = kit
        hero["identified"] = known
        hero["sections"] = [
            ["解锁条件", unlock],
            ["开局装备", initial + "常规开局另有布甲、口粮、水袋和绒布包。"],
            ["开局已鉴定", "、".join(items[k]["name"] for k in known) + "。这些是已知外观，背包里不会额外获得这些消耗品。"],
            ["天赋点数", "常规升级每级获得 1 点，按阶分别分配。\n一阶  2–6 级，共 5 点\n二阶  7–12 级，共 6 点\n三阶  13–20 级，共 8 点，需选定专精\n四阶  21–30 级，共 10 点，需选定护甲技能。\n神意启发合剂可为选定的阶层额外提供 2 点，每阶限一次。"],
        ]
        if key == "CLERIC":
            for spell in ("guidinglight", "holyweapon", "holyward"):
                tag = "spells." + spell
                hero["sections"].append([zh[tag + ".name"], zh[tag + ".desc"]])
        for profession in (sub_a, sub_b):
            msg = "herosubclass." + profession.lower()
            icon = int(icons[profession])
            loc = anchor(sub_file, subs, subs.index(profession + "(HeroIcon."))
            page = add("sub/" + profession, zh[msg], group + " · 专精", "HeroIcon_" + str(icon),
                       fallback, zh[msg + "_desc"], group, loc, profession + " 子职业 转职 天狗 面具", icon=icon)
            page["sections"].append(["选择专精", "击败天狗后使用天狗的面具，从" + group + "的两个专精中选择一个。三项专精天赋和两项职业三阶天赋共用三阶点数。"])
            assign(page, 3, starting[profession][0])
            page["links"] += ["hero/" + key, "i/TengusMask", "t/topic13-2"]
            if profession == "BATTLEMAGE":
                wand_effects(page, "bmage_desc")
            hero["links"].append(page["id"])
        for name in re.findall(r"new (\w+)\(\)", branch):
            hero["links"].append(ability(key, name, group, fallback))
        hero["links"].append("ability/RATMOGRIFY")
        require([len(x) for x in starting[key]] == [4, 5, 2], key)
        for tier, keys in enumerate(starting[key], 1):
            assign(hero, tier, keys)
        hero["links"] += ["i/" + k for k in kit + known + ["ClothArmor", "Food", "Waterskin", "VelvetPouch"]]
        hero["links"] += ["i/TengusMask", "i/KingsCrown", "i/PotionOfDivineInspiration", "i/ScrollOfMetamorphosis"]
    ability(None, "Ratmogrify", "通用", "KingsCrown")
    gates = {1: "常规点数来自 2–6 级。", 2: "常规点数来自 7–12 级。",
             3: "选定专精后可分配 13–20 级的三阶点数。", 4: "选定护甲技能后可分配 21–30 级的四阶点数。"}
    for key, (number, cap, loc) in talent_defs.items():
        tier = tiers[key]
        owner = parents[key][0]
        kind = owner["id"].split("/")[0]
        group, fallback, label = owner["group"], owner["fallback"], owner["name"]
        energy = key == "HEROIC_ENERGY"
        if energy:
            label, fallback, group = "护甲通用", "KingsCrown", "通用"
        tag = "talent." + key.lower()
        intro, levels = talent_effects(zh[tag + ".desc"], cap)
        tags = key + " " + key.replace("_", " ").title() + " " + label
        page = add("talent/" + key, zh[tag + ".title"], f"{label} · T{tier} · 上限 +{cap}",
                   f"Talent_{number}", fallback, intro or gates[tier], group, loc, tags,
                   tier=tier, icon=number, maxPoints=cap)
        page["sections"] = levels
        if key in ("DOUBLE_JUMP", "ELIMINATION_MATCH"):
            page["sections"].append(["计算细节", "原版中文说明将 +3 的减耗写作 40%。触发后每点天赋将消耗乘以 0.84，"
                                    "所以 +3 实际减耗约 40.73%。"])
        page["links"] = [entry["id"] for entry in parents[key]]
        if energy:
            page["sections"].append(["鼠王分支", "选择鼠化术后，游戏将这个天赋显示为“" +
                                        zh[tag + ".rat_title"] + "”，充能减免比例相同。"])
            page["tags"] += " " + zh[tag + ".rat_title"]
        elif kind == "hero":
            if tag + ".meta_desc" in zh:
                page["sections"].append(["蜕变效果", zh[tag + ".meta_desc"]])
            page["links"].append("i/ScrollOfMetamorphosis")
        elif group != "通用":
            page["links"].append(next(p["id"] for p in pages.values()
                                      if p["id"].startswith("hero/") and p["name"] == group))
    kinds = ["hero", "sub", "ability", "talent"]
    counts = Counter(key.split("/")[0] for key in pages)
    require(counts == dict(zip(kinds, [6, 12, 19, 160])), counts)
    all_ids = set(pages) | {"i/" + k for k in items}
    all_ids.update("t/" + t["id"] for t in json.loads((DATA / "guide.json").read_text(encoding="utf-8"))["topics"])
    talent_pages = [page for page in pages.values() if "maxPoints" in page]
    require(sum(p["maxPoints"] for p in talent_pages) == 484, "Missing talent ranks")
    require(len({p["icon"] for p in talent_pages}) == 160, "Unexpected shared talent icon")
    for entry in pages.values():
        require(len(set(entry["links"])) == len(entry["links"]) and set(entry["links"]) <= all_ids, entry["id"])
        require(entry["desc"] and entry["name"] and entry["fallback"] in items, entry["id"])
        require(not re.search(r"%\d*\$?[dsf]", entry["desc"] + str(entry["sections"])), entry["id"])
    return [p for kind in kinds for k, p in pages.items() if k.startswith(kind + "/")]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--check", action="store_true", help="Compare the rebuilt data with data/heroes.json")
    args = parser.parse_args()
    cards = build(args.checkout / "core/src/main")
    path = DATA / "heroes.json"
    output = json.dumps(cards, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        require(path.read_text(encoding="utf-8") == output, "Rebuild data/heroes.json")
    else:
        path.write_text(output, encoding="utf-8")
    print(len(cards), "hero pages verified")
