#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate the decoupled firing-range / player showcase map:
modpack/undertow_ru_firepower/maps/ru_firepower_range.json

Matches the verified 32x32 tile schema from audit_2245/maps/ru1_a.json.
Terrain codes verified from build_ru1a_map.py:
  t=1 (m=100): open ground
  t=2 (m=140): light woods / brush
  t=3 (m=180): forest (concealed overlook)
  t=7 (m=130): field (visual lane divider)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "modpack" / "undertow_ru_firepower" / "maps" / "ru_firepower_range.json"
WIDTH, HEIGHT = 32, 32


def build_map() -> dict:
    tiles = {}
    for y in range(HEIGHT):
        for x in range(WIDTH):
            t, e, m = 1, 0, 100
            # Concealed forest overlook strip for the 3 elite infantry squads
            if 22 <= y <= 25 and 10 <= x <= 21:
                t, m = 3, 180
            # Light brush framing the left/right edges of the range
            elif x <= 1 or x >= WIDTH - 2 or y <= 1 or y >= HEIGHT - 2:
                t, m = 2, 140
            # Subtle field stripes separating the 4 target lanes (visual guide, low cost)
            elif 4 <= y <= 15 and x in (9, 16, 23):
                t, m = 7, 130
            tiles[f"{x},{y}"] = {"t": t, "e": e, "m": m, "urb": False}

    return {
        "meta": {
            "node_id": "ru_firepower_range",
            "location": "俄军火力体验靶场（独立展示/验收关）",
            "center_latlon": [0.0, 0.0],
            "size_km": 3.2,
            "meters_per_hex": 100,
            "generator": "tools/build_showcase_range_map.py",
            "attribution": "undertow_ru_firepower decoupled showcase map",
            "entry_mode": "vanilla_mission_list",
            "no_custom_ui": True,
            "range_design": {
                "player_spawn_overlook": {
                    "ru_sniper_pair": [12, 23],
                    "ru_recon_squad": [15, 23],
                    "ru_command_squad": [18, 23],
                },
                "player_ugv_compare": {
                    "kurier_rpo": [15, 20],
                },
                "target_lanes": {
                    "lane_soft_cover": {"center": [6, 9], "note": "步兵与掩体组"},
                    "lane_armor_column": {"center": [12, 9], "note": "轻/重装甲车纵队"},
                    "lane_hq_point": {"center": [19, 9], "note": "高价值指挥节点（龙卷风-S vs 伊斯坎德尔-M）"},
                    "lane_thermobaric_compare": {
                        "centers": [[26, 7], [26, 11], [26, 15]],
                        "note": "温压三档对照靶组（kurier_rpo < TOS-2 < TOS-3）",
                    },
                },
            },
        },
        "grid": {"width": WIDTH, "height": HEIGHT},
        "tiles": tiles,
        "road_paths": [],
        "river_paths": [],
        "river_kinds": [],
        "bridges": [],
        "trail_paths": [],
        "trail_bridges": [],
        "road_vectors": [],
        "rail_paths": [],
        "rail_bridges": [],
        "pontoon_bridges": [],
    }


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    data = build_map()
    OUT_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Wrote {OUT_PATH} ({len(data['tiles'])} tiles, {WIDTH}x{HEIGHT}).")


if __name__ == "__main__":
    main()
