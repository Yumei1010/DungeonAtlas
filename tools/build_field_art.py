"""Generate static reference crops from the v4.0.4 layout, without modifying PNGs."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CLASSES = ("WARRIOR", "MAGE", "ROGUE", "HUNTRESS", "DUELIST", "CLERIC")
# DungeonTileSheet.directVisuals/directFlatVisuals. Invisible overlays use their
# base tile. Water is a still excerpt, pits use the edge against a floor.
TILES = {
    "CHASM": 25, "EMPTY": 0, "EMPTY_SP": 4, "EMPTY_DECO": 1, "GRASS": 2, "HIGH_GRASS": 66,
    "FURROWED_GRASS": 67, "EMBERS": 3, "DOOR": 56, "OPEN_DOOR": 57, "LOCKED_DOOR": 58,
    "HERO_LKD_DR": 58, "CRYSTAL_DOOR": 59, "SECRET_DOOR": 48, "ENTRANCE": 16, "ENTRANCE_SP": 22,
    "EXIT": 17, "LOCKED_EXIT": 61, "UNLOCKED_EXIT": 60, "SECRET_TRAP": 0, "WELL": 18, "EMPTY_WELL": 19,
    "ALCHEMY": 64, "PEDESTAL": 20, "WALL": 48, "WALL_DECO": 49, "BARRICADE": 65,
    "BOOKSHELF": 50, "STATUE": 72, "STATUE_SP": 73, "REGION_DECO": 74, "REGION_DECO_ALT": 75,
    "CUSTOM_DECO": 0, "CUSTOM_DECO_EMPTY": 0,
}

def frame(path, index, cols=16):
    return [path + ".png", (index % cols) * 16, (index // cols) * 16, 16, 16]

def regions():
    result = {"ChallengeBadge": ["heroes/icons.png", 144, 32, 15, 12]}
    for i, name in enumerate(CLASSES):
        result["Hero_" + name] = ["heroes/avatars.png", 24 * i, 0, 24, 32]
    for row in json.loads((DATA / "heroes.json").read_text()):
        if row["id"].startswith("talent/"):
            result[row["art"]] = frame("heroes/talent_icons", row["icon"], 32)
        elif "icon" in row:
            result[row["art"]] = frame("heroes/hero_icons", row["icon"], 8)
    for idx in (58, 90, 122, 154, 186, 218):
        result[f"Talent_{idx}"] = frame("heroes/talent_icons", idx, 32)
    # Original BadgeBanner uses a sparse, eight-column sheet.
    for row in json.loads((DATA / "badges.json").read_text()):
        result[row["art"]] = frame("world/badges", row["icon"], 8)
    # BuffIndicator.SIZE_LARGE. Skip the transparent placeholder at index 127.
    for idx in range(86):
        result[f"Buff_{idx}"] = frame("world/large_buffs", idx)
    for row in json.loads((DATA / "world.json").read_text()):
        key = row["id"]
        if key.startswith("trap/"):
            result[key] = frame("world/terrain_features", row["shape"] * 16 + row["color"])
            continue
        tile = key.split("/")[1]
        if tile in ("MINE_CRYSTAL", "MINE_BOULDER"):
            variant = "crystal" if tile == "MINE_CRYSTAL" else "gnoll"
            result[key] = frame("world/tiles_caves_" + variant, 76)
        elif tile in ("WATER", "CUSTOM_DECO_WTR"):
            result[key] = frame("world/water0", 0)
        elif tile in ("TRAP", "INACTIVE_TRAP"):
            result[key] = frame("world/terrain_features", 5 * 16 + (7 if tile == "TRAP" else 8))
        else:
            result[key] = frame("world/tiles_sewers", TILES[tile])
    return result

if __name__ == "__main__":
    (DATA / "field-art.json").write_text(json.dumps(regions(), indent=2, sort_keys=True) + "\n")
