# -*- coding: utf-8 -*-
"""Build the "Firepower Test Range" scenario file for undertow_ru_firepower.

The vanilla TRAINING RANGE entry is a fixed tutorial scenario (its map is
hard-coded in src/data/tutorial_scenario.gd), so a mod map can never appear
there.  The only mod-facing map entry list is the SCENARIOS board, which scans
user://scenarios (ScenarioFile.USER_DIR) plus res://src/data/scenarios.

This tool writes modpack/undertow_ru_firepower/scenarios/firepower_test_range.scenario.json
and optionally copies it into the live user://scenarios directory.

Run:
    python tools/build_range_scenario.py            # write pack copy only
    python tools/build_range_scenario.py --deploy   # also copy to user://scenarios
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACK = HERE.parent / "modpack" / "undertow_ru_firepower"
MAP_REL = "maps/ru_firepower_range.json"
PACK_MAP_URI = "user://mods/undertow_ru_firepower/" + MAP_REL
OUT_REL = Path("scenarios") / "firepower_test_range.scenario.json"
TITLE = "火力支援测试靶场"
TITLE_EN = "Firepower Test Range"

OPEN, LIGHT_FOREST, DENSE_FOREST, HILL = 1, 2, 3, 7


def load_map() -> dict:
    with open(PACK / MAP_REL, encoding="utf-8") as handle:
        return json.load(handle)


def build_grid(map_data: dict):
    width = int(map_data["grid"]["width"])
    height = int(map_data["grid"]["height"])
    tiles = map_data["tiles"]
    free = set()

    def usable(hex_x: int, hex_y: int) -> bool:
        if not (0 <= hex_x < width and 0 <= hex_y < height):
            return False
        tile = tiles.get("%d,%d" % (hex_x, hex_y))
        if tile is None:
            return False
        return int(tile.get("t", OPEN)) in (OPEN, LIGHT_FOREST, DENSE_FOREST, HILL)

    def pick(center: tuple[int, int], used: set, radius: int = 5) -> tuple[int, int]:
        cx, cy = center
        for ring in range(radius + 1):
            for dx in range(-ring, ring + 1):
                for dy in range(-ring, ring + 1):
                    if max(abs(dx), abs(dy)) != ring:
                        continue
                    x, y = cx + dx, cy + dy
                    if (x, y) in used:
                        continue
                    if usable(x, y):
                        return (x, y)
        raise SystemExit("range map: no usable hex near %s" % (center,))

    return width, height, usable, pick, free


PLAYER_TANKS = ["t_72b3", "t_72b3", "t_72b3", "t_72b3"]
PLAYER_SLOTS = [
    {"vehicle": "", "passenger": "RU_COMMAND_SQUAD", "loadout": "", "upgrade": ""},
    {"vehicle": "", "passenger": "RU_SNIPER_PAIR", "loadout": "", "upgrade": ""},
    {"vehicle": "", "passenger": "RU_RECON_SQUAD", "loadout": "", "upgrade": ""},
    {"vehicle": "", "passenger": "RU_SNIPER_PAIR", "loadout": "", "upgrade": ""},
]
ENEMY_ROSTER = [
    {"kind": "vehicle", "vehicle_id": "m113a2_lit", "name": "M113A2", "count": 2,
     "band": 1, "grade": -1, "upgrade": "", "color": "apc"},
    {"kind": "vehicle", "vehicle_id": "rosomak", "name": "Rosomak", "count": 2,
     "band": 1, "grade": -1, "upgrade": "", "color": "ifv"},
    {"kind": "infantry", "infantry_id": "US_AIRBORNE_RIFLE_SQUAD", "name": "US Airborne Rifle Squad", "count": 5,
     "band": 1, "grade": -1, "upgrade": "", "color": "inf"},
    {"kind": "infantry", "infantry_id": "US_JAVELIN_TEAM", "name": "US Javelin Team", "count": 2,
     "band": 1, "grade": -1, "upgrade": "", "color": "atgm"},
]
SUPPORT = [
    "ru_2s41_drok", "ru_2s43_malva", "ru_2s35_koalitsiya",
    "ru_tos_2", "ru_tos_3", "ru_tornado_s", "ru_iskander_m",
]
LANES = {
    "soft": (6, 9),
    "armor": (12, 9),
    "hq": (19, 9),
    "thermal": [(26, 7), (26, 11), (26, 15)],
}
PLAYER_SPAWN = {
    "RU_COMMAND_SQUAD": (18, 23),
    "RU_SNIPER_PAIR": (12, 23),
    "RU_RECON_SQUAD": (15, 23),
}


def build_scenario(map_data: dict) -> dict:
    width, height, usable, pick, used = build_grid(map_data)
    placements = []

    # Player tanks behind the overlooking ridge.
    for index, tank in enumerate(PLAYER_TANKS):
        hex_xy = pick((14 + index, 25), used)
        used.add(hex_xy)
        placements.append({"facing": None, "hex": list(hex_xy), "side": "player",
                           "unit": {"kind": "vehicle", "nth": index, "type": tank}})

    # Player elite infantry on the overlook meta data.
    nth = {}
    for slot in PLAYER_SLOTS:
        team = slot["passenger"]
        hex_xy = pick(PLAYER_SPAWN[team], used)
        used.add(hex_xy)
        index = nth.get(team, 0)
        nth[team] = index + 1
        placements.append({"facing": None, "hex": list(hex_xy), "side": "player",
                           "unit": {"kind": "infantry", "nth": index, "type": team}})

    # Enemy targets in their lanes.
    targets = [
        ("soft", "infantry", "US_AIRBORNE_RIFLE_SQUAD", 2),
        ("armor", "vehicle", "m113a2_lit", 2),
        ("hq", "vehicle", "rosomak", 2),
        ("soft", "infantry", "US_JAVELIN_TEAM", 2),
    ]
    enemy_nth = {}
    for lane, kind, unit_type, count in targets:
        for _ in range(count):
            center = LANES[lane]
            hex_xy = pick(center, used, radius=3)
            used.add(hex_xy)
            index = enemy_nth.get(unit_type, 0)
            enemy_nth[unit_type] = index + 1
            placements.append({"facing": None, "hex": list(hex_xy), "side": "enemy",
                               "unit": {"kind": kind, "nth": index, "type": unit_type}})

    # Thermobaric comparison groups: three squads along one lane.
    for index, center in enumerate(LANES["thermal"]):
        hex_xy = pick(center, used, radius=2)
        used.add(hex_xy)
        nth_index = 2 + index
        enemy_nth["US_AIRBORNE_RIFLE_SQUAD"] = max(
            enemy_nth.get("US_AIRBORNE_RIFLE_SQUAD", 0), nth_index)
        placements.append({"facing": None, "hex": list(hex_xy), "side": "enemy",
                           "unit": {"kind": "infantry", "nth": nth_index,
                                    "type": "US_AIRBORNE_RIFLE_SQUAD"}})

    objectives = []
    for lane, name, name_en in (("armor", "装甲纵队", "Armour Column"),
                                ("hq", "指挥节点", "Command Node"),
                                ("thermal", "温压靶组", "Thermobaric Group")):
        center = LANES[lane][1] if lane == "thermal" else LANES[lane]
        hex_xy = pick(center, used, radius=2)
        used.add(hex_xy)
        objectives.append({"hex": list(hex_xy), "name": name, "name_en": name_en})

    return {
        "format": "steel_wolverines_scenario",
        "version": 1,
        "meta": {
            "title": TITLE,
            "title_en": TITLE_EN,
            "author": "undertow_ru_firepower",
            "description": "独立靶场：测试俄军图外炮兵营、无人机照射、战机架次与温压三档对照。无战役进度与剧本事件。",
            "description_en": "Standalone range for Russian off-map batteries, UAV designation, aircraft sorties and the thermobaric comparison lane. No campaign progression or scripted events.",
            "source": {"kind": "new", "id": ""},
        },
        "briefing": {
            "situation": "北约两排分守三条靶道，后方设一个指挥节点。俄军特战组在观察高地上，炮兵营与战机在场外待命。",
            "orders": "用支援栏里的炮营逐条靶道验证效果：先打软目标靶道，再打装甲纵队，最后用温压三档对照。注意低云、烟幕与电子战对激光照射的影响。",
            "enemy": "北约：2 辆 M113A2、2 辆 Rosomak、4 个空中突击步枪班、2 个标枪小组。",
            "friendly": "俄军：4 辆 T-72B3、指挥班、狙击组、侦察组与狙击组各一，7 类图外炮兵营可选。",
            "operation_date": "2026-12-30",
            "operation_hour": "09:00",
            "operation_location": "火力靶场",
        },
        "objectives": objectives,
        "placements": placements,
        "reinforcements": [],
        "deployment": {"player": [19, 26], "enemy": [5, 15]},
        "rules": {"turn_limit": 12, "objectives_held_by": None},
        "battle_config": {
            "map_file": PACK_MAP_URI,
            "player_side": "russia",
            "enemy_side": "nato",
            "mission": 1,
            "time_of_day": "day",
            "weather": "clear",
            "platoon_tanks": PLAYER_TANKS,
            "additional_slots": PLAYER_SLOTS,
            "artillery_support": SUPPORT,
            "enemy_force_mode": "build",
            "enemy_force_roster": ENEMY_ROSTER,
            "player_deploy_rows": [19, 26],
            "enemy_deploy_rows": [5, 15],
            "turn_limit": 12,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deploy", action="store_true")
    args = parser.parse_args()

    map_data = load_map()
    scenario = build_scenario(map_data)

    out = PACK / OUT_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(scenario, ensure_ascii=False, indent="\t"), encoding="utf-8")
    print("scenario  :", out, out.stat().st_size, "B")
    print("placements:", len(scenario["placements"]), "objectives:", len(scenario["objectives"]))

    if args.deploy:
        appdata = Path(os.environ["APPDATA"]) / "Godot" / "app_userdata" / \
            "Steel Wolverines- Modern Armored Combat" / "scenarios"
        appdata.mkdir(parents=True, exist_ok=True)
        target = appdata / OUT_REL.name
        if target.exists():
            backup = target.with_suffix(target.suffix + ".bak")
            shutil.copy2(target, backup)
            print("backup    :", backup)
        shutil.copy2(out, target)
        print("deployed  :", target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


