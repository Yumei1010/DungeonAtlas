"""Check offline navigation, topic attribution, talent ranks and sprite sheets."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys
from check_data import check_rect, read, require, same, unique, ROOT
from build_field_art import CLASSES, regions
from build_badges import SCOPE


def check_badges(rows, atlas):
    # v4.0.4 skips placeholder 0 and leaves gaps between the metal groups.
    ranges = {"青铜": range(1, 25), "白银": range(32, 58), "黄金": range(64, 88),
              "铂金": range(96, 112), "钻石": range(120, 128)}
    expected = {i: group for group, indices in ranges.items() for i in indices}
    require(unique((r["icon"], r["group"]) for r in rows) == expected, "徽章图标与分类")
    require(Counter(r["scope"] for r in rows) == {"LOCAL": 81, "GLOBAL": 9, "JOURNAL": 8}, "徽章记录范围")
    sheet = ROOT / "images/world/badges.png"
    require(sha256(sheet.read_bytes()).hexdigest() == "f83721c75a37d8d8e788e00e81845d3019f6644be71cde25d9b7f32273201df3",
            "徽章图集与 v4.0.4 原图不符")
    roster = read("heroes")
    heroes = [r["id"] for r in roster if r["id"].startswith("hero/")]
    subclasses = [r["id"] for r in roster if r["id"].startswith("sub/")]
    steps = {"badge/BOSS_SLAIN_1_ALL_CLASSES": heroes, "badge/VICTORY_ALL_CLASSES": heroes,
             "badge/BOSS_SLAIN_3_ALL_SUBCLASSES": subclasses}
    same((r["id"] for r in rows if "steps" in r), steps, "职业徽章清单")
    for row in rows:
        key, icon, links = row["id"], row["icon"], row["links"]
        require(re.fullmatch(r"badge/[A-Z][A-Z0-9_]*", key) and re.fullmatch(r"Badges\.java#L[1-9]\d*", row["src"]), key)
        require(row["art"] == f"Badge_{icon}" and
                atlas[row["art"]] == ["world/badges.png", icon % 8 * 16, icon // 8 * 16, 16, 16], f"{key} 徽章图块")
        label, note = SCOPE[row["scope"]]
        require(row["sub"] == row["group"] + "徽章 · " + label and ["记录范围", note] in row["sections"], key)
        require(links and len(links) == len(set(links)), f"{key} 缺少关联或链接重复")
        if key in steps:
            require(row["scope"] == "GLOBAL" and row["steps"] == steps[key] and set(steps[key]) <= set(links),
                    f"{key} 职业或专精清单与关联不符")
    summary = "badge/DEATH_FROM_ALL"
    deaths = [r for r in rows if r["id"].startswith("badge/DEATH_FROM_") and r["id"] != summary]
    require(len(deaths) == 9 and all(summary in r["links"] for r in deaths), "死因徽章汇总")
    links = next((r["links"] for r in rows if r["id"] == summary), [])
    same(links, (r["id"] for r in deaths), "死因徽章明细")


def check_journal(ids):
    sections = read("journal")
    slots = unique((s["key"], s["rows"]) for s in sections)
    items = unique((row[0], row) for s in sections for row in s["rows"])
    require(len(slots) == 33 and len(items) == 508, "日志分类和发现项数量")
    counts = Counter(s["group"] for s in sections for _ in s["rows"])
    require(counts == {"装备": 171, "消耗品": 164, "生物与环境": 150, "指南": 23}, "日志分组")
    require(len(slots["RARE"]) == 15 and len(slots["PLANT"]) == 16 and len(slots["TRAP"]) == 31,
            "稀有敌人、植物与陷阱日志")
    gear = [s for s in sections if s["group"] == "装备" and s["key"] not in {"GLYPHS", "ENCHANTMENTS"}]
    require(len(gear) == 8, "百武精通类别")
    for sid, row in items.items():
        guide = sid.startswith("journal/")
        require(len(row) == (3 if guide else 2) and row[1].strip(), f"日志名称 {sid}")
        require(re.fullmatch(r"[a-z]+/[A-Za-z0-9_.-]+", sid), f"日志标识 {sid}")
        require((row[2] if guide else sid) in ids, f"日志跳转 {sid}")


def check_guides(records, ids):
    check_journal(ids)
    guide_types = {"plants": "plant/", "quests": "quest/", "scoring": "score/", "hazards": "hazard/", "effects": "effect/", "lore": "lore/"}
    for source, prefix in guide_types.items():
        for row in read(source):
            key = row["id"]
            require(key.startswith(prefix) and row["sections"] and "#L" in row["src"], key)
            require(row["links"] and len(set(row["links"])) == len(row["links"]), "关联重复或缺少 " + key)
    for sid, _ in next(g["rows"] for g in read("journal") if g["key"] == "PLANT"):
        require([x[0] for x in records[sid]["sections"][:2]] == ["普通触发", "守望者"], sid)
    require(sum(r["group"] == "任务" for r in read("scoring")) == 4, "任务得分")
    pages = unique((row["id"] + "." + key, title) for row in read("lore") for key, title in row["pages"])
    require(len(pages) == 36 and all(len(row["pages"]) == 6 for row in read("lore")), "故事页收集")
    require(all(title.strip() and re.fullmatch(r"lore/[A-Za-z0-9_.-]+", key) for key, title in pages.items()), "故事页标识")
    require(sum(r["group"] == "精英词缀" for r in read("effects")) == 6, "精英词缀")
    for effect in read("effects"):
        if effect["group"] == "精英词缀":
            require(len(effect["tint"]) == 3 and all(0 <= c <= 4 for c in effect["tint"]), "精英配色")
    for hazard in read("hazards"):
        require(hazard["src"].split("#")[0] == "actors/blobs/" + hazard["id"].split("/")[1] + ".java",
                hazard["id"] + " 环境类")
    for key in ["score/Overview", "score/Million", "quest/Reforge", "quest/VaultScore", "plant/Sungrass"]:
        require(key in records, key)


def check(source=None):
    records = unique((row["id"], row) for kind in ("heroes", "challenges", "encounters", "world", "alchemy", "buffs", "room-guides", "rooms", "badges", "plants", "quests", "scoring", "hazards", "effects", "lore")
                     for row in read(kind))
    kinds = Counter(key.split("/")[0] for key in records)
    expected = {"hero": 6, "sub": 12, "ability": 19, "talent": 160, "challenge": 9, "trap": 33, "terrain": 40,
                "formula": 84, "encounter": 87, "badge": 98, "plant": 20, "quest": 24, "score": 18, "hazard": 23, "effect": 20, "lore": 6}
    for key, value in expected.items():
        require(kinds[key] == value, f"{key} 数量异常 {kinds[key]}")
    require(sum(key.startswith("formula/") and "-" not in key for key in records) == 14, "动态炼金规则")
    require(sum(row["maxPoints"] for key, row in records.items() if key.startswith("talent/")) == 484, "天赋等级")
    same(kinds, set(expected) | {"buff", "room"}, "路由前缀")
    require(kinds["buff"] == 75 and kinds["room"] == 191, "状态与房间")
    require(len(read("rooms")) == 172 and len(read("room-guides")) == 19, "房间与区域数量")
    if source:
        same((r["id"] for r in read("rooms")), {"room/" + f.stem for f in (Path(source)/"levels/rooms").rglob("*.java")}, "房间类覆盖")
    for row in read("buffs"):
        require(row["id"].startswith("buff/") and row["art"].startswith("Buff_"), "状态标识")
        if "tint" in row:
            require(len(row["tint"]) == 3 and all(0 <= c <= 4 for c in row["tint"]), "RGB " + row["id"])
    same({v["group"] for k,v in records.items() if k.startswith("buff/")}, {"增益","减益","中性"}, "状态分类")
    for area in ("Sewers", "Prison", "Caves", "City", "Halls"):
        require(records["room/Guide" + area]["group"] == "区域与事件", area)
        require((ROOT / "images" / "world" / (area.lower() + ".jpg")).stat().st_size > 1000, area)
    for key in ("buff/Burning","buff/Poison","buff/Haste","buff/Hunger","room/CrystalChoiceRoom"):
        require(key in records, key)
    ids = set(records) | {"i/"+r["key"] for r in read("items")} | {"m/"+r["key"] for r in read("numbers")["mobs"]} | {"t/"+r["id"] for r in read("guide")["topics"]}
    atlas = read("field-art")
    require(atlas == regions(), "请重新运行 tools/build_field_art.py")
    check_badges(read("badges"), atlas)
    check_guides(records, ids)
    extra = read("encounter-art")
    for key, (file, *rect) in atlas.items():
        require(re.fullmatch(r"(heroes|world)/[a-z0-9_]+\.png", file), f"图集路径 {file}")
        check_rect(key, file, rect)
    for key, (file, *rect) in extra.items():
        require(key in records and key.startswith("encounter/") and Path(file).name == file, key)
        check_rect(key, "monsters/" + file, rect)
    keys = set(atlas) | set(extra) | set(read("items-art")) | set(read("icons")) | set(read("monsters-art"))
    for cls in CLASSES:
        require((ROOT / "images" / "heroes" / (cls.lower() + ".jpg")).stat().st_size > 1000, cls)
    ranks = Counter()
    for key, row in records.items():
        require(all(isinstance(row[field], str) and row[field].strip() for field in ("name","sub","group","desc","art","src")), key)
        require(key in keys or row["art"] in keys, f"{key} 缺少图标 {row['art']}")
        links = row.get("links", [])
        require(not set(links).difference(ids) and key not in links, f"{key} 链接错误 {set(links).difference(ids)}")
        for section in row.get("sections", []):
            require(len(section) == 2 and all(isinstance(t, str) and t.strip() for t in section), f"{key} 空段落")
        src = re.fullmatch(r"([A-Za-z0-9_/]+\.java)(?:#L([0-9]+))?", row["src"])
        require(src and not row["src"].startswith("/"), f"{key} 源码路径 {row['src']}")
        if source:
            java = Path(source) / src[1]
            require(java.is_file(), f"{key} 缺少源码 {java}")
            if src[2]:
                lines = java.read_text().splitlines()
                number = int(src[2])
                require(1 <= number <= len(lines), f"{key} 源码定位无效")
                if key.startswith("badge/"):
                    require(re.search(r"Badge\." + key.split("/")[1] + r"\b", lines[number-1]), f"{key} 徽章行号错误")
        if key.startswith("talent/"):
            require(row["maxPoints"] in (2, 3, 4), key)
            ranks[row["tier"]] += 1
            same([s[0] for s in row["sections"] if s[0].startswith("+")],
                 ["+"+str(i+1) for i in range(row["maxPoints"])], key)
        if key.startswith("hero/"):
            for item in row["kit"] + row["identified"]:
                require("i/" + item in links and item in keys, f"{key} 初始物品 {item}")
            branches = Counter(target.split("/")[0] for target in links)
            require(branches["sub"] == 2 and branches["ability"] == 4 and branches["talent"] == 11, key)
        if key.startswith(("hero/", "sub/", "ability/")):
            for target in links:
                if target.startswith("talent/"):
                    require(key in records[target]["links"], f"{key} 缺少天赋反向链接 {target}")
    require(ranks == {1:24, 2:30, 3:48, 4:58}, f"天赋分布 {ranks}")
    same((v["mask"] for k,v in records.items() if k.startswith("challenge/")), (1<<i for i in range(9)), "挑战标记")
    same((v["terrainId"] for k,v in records.items() if k.startswith("terrain/")), range(40), "地形编号")
    print("FIELD_DATA", len(records), dict(kinds), "OK")

if __name__ == "__main__":
    check(sys.argv[1] if len(sys.argv)>1 else None)
