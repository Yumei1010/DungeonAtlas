#!/usr/bin/env python3
"""离线检查图鉴数据与客户端约定。支持从任意工作目录执行。"""
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEVELS = (0, 1, 3, 6, 10, 15)
TEXT_ONLY = {"Bag", "BlandfruitBush.Seed"}
EFFECTS = {"武器诅咒", "护甲诅咒", "武器附魔", "护甲刻印"}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def unique(pairs):
    out = {}
    for k, v in pairs:
        require(k not in out, f"重复键 {k!r}")
        out[k] = v
    return out


def read(name):
    path = ROOT / "data" / (name + ".json")
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    except ValueError as exc:
        raise ValueError(f"{path.name} {exc}") from exc


def same(actual, expected, label):
    actual, expected = set(actual), set(expected)
    missing = expected - actual
    extra = actual - expected
    require(not missing and not extra,
            f"{label} 缺少 {sorted(missing)[:5]}，多出 {sorted(extra)[:5]}")


@lru_cache(maxsize=None)
def image_size(path):
    with path.open("rb") as handle:
        header = handle.read(24)
    require(header[:8] == b"\x89PNG\r\n\x1a\n" and header[12:16] == b"IHDR", f"无效 PNG {path}")
    return struct.unpack(">II", header[16:24])


def check_rect(key, filename, rect):
    width, height = image_size(ROOT / "images" / filename)
    require(len(rect) == 4 and all(type(x) is int for x in rect), f"{key} 图块格式 {rect}")
    x, y, w, h = rect
    require(0 <= x < x + w <= width and 0 <= y < y + h <= height,
            f"{key} 图块越界 {rect}，图集 {filename} {width}×{height}")


def check_art(items, mobs, client):
    sprites, icons, monsters = read("items-art"), read("icons"), read("monsters-art")
    expected = {k for k, v in items.items() if v["group"] not in EFFECTS} - TEXT_ONLY
    same(sprites.keys() | icons.keys(), expected, "物品图块")
    require(sprites.keys().isdisjoint(icons), "普通物品图与识别符号重复")
    same(monsters, mobs.keys() | set(client["BOSSES"]), "怪物图块")
    for atlas, filename in [(sprites, "items/items.png"), (icons, "items/icons.png")]:
        for k, rect in atlas.items():
            check_rect(k, filename, rect)
    for k, (filename, *rect) in monsters.items():
        require(Path(filename).name == filename and filename.endswith(".png"), f"{k} 图集名无效")
        check_rect(k, "monsters/" + filename, rect)
    groups = [g for _, _, names in client["SHELVES"] for g in names]
    same(groups, {i["group"] for i in items.values()}, "首页物品分类")
    require(len(groups) == len(set(groups)), "首页物品分类重复")
    for name, icon, _ in client["SHELVES"]:
        require(icon in expected, f"{name} 分类图标 {icon} 缺失")
    return len(expected) + len(monsters)


def check_guide(items, mobs):
    guide = read("guide")
    topics = unique((t["id"], t) for t in guide["topics"])
    art = read("topic-icons")
    same(art.keys(), topics.keys(), "手册插图")
    indexed = read("items-art").keys() | read("icons").keys() | read("monsters-art").keys()
    for topic, key in art.items():
        require(key in indexed, f"{topic} 插图 {key} 缺失")
    for number, boss in enumerate(read("categories")["BOSSES"], 1):
        require(art[f"topic13-{number}"] == boss, f"{boss} 首领插图错误")
    same([t["chapter"] for t in topics.values()], range(1, len(guide["chapters"]) + 1), "章节编号")
    for key, t in topics.items():
        require(re.fullmatch(r"topic%d-[1-9]\d*" % t["chapter"], key), f"章节编号错误 {key}")
        require(t["name"] and t["plain"] and t["html"], f"空章节 {key}")
        require(not set(t["refs"]).difference(items), f"{key} 存在未知物品引用")
    for key, parts in guide["more"].items():
        require(key in items, f"补充内容对应物品缺失 {key}")
        for part in parts:
            require(part["topic"] in topics and part["html"] and part["plain"], f"{key} 补充章节无效")
            require(not set(part["refs"]).difference(items), f"{key} 补充内容存在未知物品引用")
    missing = set(read("aliases")) - items.keys() - mobs.keys() - topics.keys()
    require(not missing, f"别名对应条目缺失 {missing}")
    return len(topics)


def check_recipes(items, recipes):
    names = {item["name"] for item in items.values()}
    # 破碎蜂蜜罐是蜂蜜罐使用后的状态，在图鉴中共用一个条目。
    if "Honeypot" in items:
        names.add("破碎蜂蜜罐")
    lines = defaultdict(list)
    for r in recipes:
        k = r["key"]
        require(k in items and items[k]["name"] == r["name"], f"配方产物不匹配 {k}")
        require(r["count"] > 0 and r["cost"] >= 0, f"{k} 产量或能量错误")
        for part in r["materials"].split(" + "):
            m = re.fullmatch(r"(.+) ×([1-9]\d*)", part)
            require(m and m[1] in names, f"{k} 未识别的材料 {part}")
        lines[k].append(f"{r['materials']} → {r['count']} 件，耗能 {r['cost']}")
    for k, item in items.items():
        require(Counter(item["recipe"]) == Counter(lines[k]), f"{k} 物品描述与配方表不一致")


def check_gear(items, gear):
    # 涂药飞镖共享一组通用数值，灵能弓按英雄等级而非强化等级索引。
    expected = {k for k, it in items.items() if it["tier"]} | {"TippedDart", "SpiritBow"}
    same(gear, expected, "装备数值")
    for k, data in gear.items():
        levels = data["levels"]
        bow = k == "SpiritBow"
        require(len(levels) == (31 if bow else 21), f"{k} 等级数量错误")
        if bow:
            require(levels[0] is None, "灵能弓等级起点错误")
        else:
            require(levels[0][2] == data["str"], f"{k} 初始力量需求错误")
        if data["block"] is not None:
            require(len(data["block"]) == len(levels) and
                    all(0 <= lo <= hi for lo, hi in data["block"]), f"{k} 格挡数值错误")
        for i in range(int(bow), len(levels)):
            lo, hi, strength, surprise = levels[i]
            require(0 <= lo <= hi and (surprise is None or lo <= surprise <= hi)
                    and (strength is None or strength >= 0), f"{k} 第 {i} 档数值错误")


def check_mobs(items, mobs, data, regions):
    same(read("wiki-mobs"), mobs, "怪物说明")
    floors = unique((f["floor"], f) for f in data["floors"])
    same(floors, {x for x in range(1, 5 * len(regions)) if x % 5}, "常规楼层")
    first = {}
    for i, floor in sorted(floors.items()):
        require(floor["region"] == regions[i // 5], f"第 {i} 层区域错误")
        for k, count in unique(floor["list"]).items():
            require(k in mobs and type(count) is int and count > 0, f"第 {i} 层轮换错误 {k}")
            first.setdefault(k, i)
    for k, mob in mobs.items():
        require(first.get(k) == mob["floor"] and mob["hp"] > 0 and 0 <= mob["drMin"] <= mob["drMax"],
                f"{k} 初见楼层或怪物数值错误")
    attackers = {k for k, v in mobs.items() if v["min"] is not None}
    armor = {k for k in data["gear"] if k in items and items[k]["group"] == "护甲"}
    sims = unique((tuple(row[:3]), row[3:]) for row in data["sim"])
    same(sims, product(attackers, armor, LEVELS), "试算组合")
    for key, (blocked, mean, high) in sims.items():
        require(0 <= blocked <= 100 and 0 <= high <= 100 and blocked + high <= 100.0001
                and 0 <= mean <= mobs[key[0]]["max"], f"{key} 试算结果越界")


def main():
    client = read("categories")
    require(len(client["REGIONS"]) == len(client["BOSSES"]) == 5, "首领与区域索引不一致")
    items = unique((it["key"], it) for it in read("items"))
    data = read("numbers")
    mobs = unique((m["key"], m) for m in data["mobs"])
    for k, item in items.items():
        require(k and item["name"] and item["desc"] and item["src"] and
                item["tier"] in ("", 1, 2, 3, 4, 5), f"物品字段错误 {k}")
    sprites = check_art(items, mobs, client)
    topics = check_guide(items, mobs)
    check_recipes(items, data["recipes"])
    check_gear(items, data["gear"])
    check_mobs(items, mobs, data, client["REGIONS"])
    print(f"通过 · {len(items)} 项物品 · {sprites} 个图块 · {topics} 节文章 · "
          f"{len(data['recipes'])} 条配方 · {len(data['gear'])} 组装备 · {len(data['sim'])} 组试算")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, IndexError, struct.error) as exc:
        sys.exit(f"图鉴数据检查失败 · {exc}")
