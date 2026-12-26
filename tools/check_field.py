"""Check offline navigation, topic attribution, talent ranks and sprite sheets."""
from collections import Counter
from pathlib import Path
import re
import sys
from check_data import check_rect, read, require, same, unique, ROOT
from build_field_art import CLASSES, regions

def check(source=None):
    records = unique((row["id"], row) for kind in ("heroes", "challenges", "encounters", "world", "alchemy", "buffs", "room-guides", "rooms")
                     for row in read(kind))
    kinds = Counter(key.split("/")[0] for key in records)
    expected = {"hero": 6, "sub": 12, "ability": 19, "talent": 160, "challenge": 9, "trap": 33, "terrain": 40,
                "formula": 84, "encounter": 87}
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
            require(java.is_file() and (not src[2] or 1 <= int(src[2]) <= len(java.read_text().splitlines())), f"{key} 源码定位无效")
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
