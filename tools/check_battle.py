"""Verify battle tables, the 87 encounter references and item drops offline."""
from collections import Counter
import re

from check_data import read, require, unique


def main():
    creatures = unique((r["id"], r) for r in read("encounters"))
    loot = unique((r["id"], r) for r in read("loot"))
    ids = {"i/" + r["key"] for r in read("items")}
    ids.update("m/" + r["key"] for r in read("numbers")["mobs"])
    ids.update("t/" + r["id"] for r in read("guide")["topics"])
    for name in ["heroes", "challenges", "encounters", "world", "alchemy", "buffs", "room-guides",
                 "rooms", "badges", "plants", "quests", "scoring", "hazards", "effects", "lore"]:
        ids.update(r["id"] for r in read(name))

    def references(row):
        links = row["links"]
        require(len(links) == len(set(links)) and set(links) <= ids, f'{row["id"]} 关联 {set(links) - ids}')
        require(re.fullmatch(r'(?:actors|levels|items)/[a-zA-Z0-9_/]+\.java#L[1-9]\d*', row["src"]), row["id"])

    require(len(loot) == 87 and list(loot) == list(creatures), "特殊生物和掉落顺序")
    products = Counter()
    for key, row in loot.items():
        references(row)
        require(row["summary"].strip() and row["src"] == creatures[key]["src"], key)
        require(row["sections"] and all(len(pair) == 2 and all(x.strip() for x in pair)
                for pair in row["sections"]), key)
        rewards = row["products"]
        require(len(set(rewards)) == len(rewards) and set(rewards) <= set(row["links"]) and
                all(k.startswith("i/") for k in rewards), key + " 战利品")
        if row["group"] == "无战利品":
            require(not rewards, key + " 无掉落")
        products.update(rewards)
    require("i/GooBlob" in loot["encounter/CausticSlime"]["products"] and
            "i/MasterThievesArmband" not in loot["encounter/Albino"]["products"], "战利品与辅助道具")
    distribution = Counter(r["group"] for r in loot.values())
    require(distribution == {"普通掉落": 15, "特殊掉落": 14, "任务奖励": 20, "无战利品": 38}, "掉落分组")

    bosses = read("bosses")["bosses"]
    require([b["id"] for b in bosses] == read("categories")["BOSSES"], "首领顺序")
    stages = attacks = 0
    for index, boss in enumerate(bosses, 1):
        references(boss)
        require(boss["id"] in read("monsters-art") and boss["depth"] == 5 * index and
                "score/" + boss["id"] in boss["links"] and f"t/topic13-{index}" in boss["links"], boss["id"])
        require(len(boss["modes"]) == 2, "常规与绝命头目")
        for mode in boss["modes"]:
            hp = mode["hp"]
            for stage in mode["stages"]:
                stages += 1
                require(stage["high"] == hp and 0 < stage["low"] <= hp and
                        0 <= stage["floor"] < stage["low"], "阶段生命范围")
                if stage["rule"] == "guard":
                    require(stage["low"] == hp, "免伤阶段保持当前生命")
                else:
                    require(stage["rule"] in ("normal", "defer", "bracket"), stage["rule"])
                    hp = stage["low"] - 1
                require(stage["moves"] and stage["note"] and stage["dr"] >= 0, "攻防参数")
                for move in stage["moves"]:
                    attacks += 1
                    require(0 <= move["low"] <= move["high"] and isinstance(move["armor"], bool), "招式范围")
            require(hp == 0, "首领阶段生命覆盖")
    require(stages == 40, "首领阶段数量")
    print(f"BATTLE_DATA {len(loot)} creatures, {len(products)} products, {stages} stage states, {attacks} moves OK")


if __name__ == "__main__":
    main()
