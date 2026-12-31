# 说明：本脚本为 v0.4 备选方案 A 的干跑/应用工具，2026-12-31 按 D-008 已把近环值
# 回调为 0.24/0.14，与实装数据一致；重跑 --apply 为幂等操作，不会改动数值。
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.4 杠杆 C2 合入脚本（A1 + A2 + A4，只动 aircraft.json / catalog / economy / PO）。

依据：Gemini 对《航空末敏弹》的三条批准（A1/A2/A4）。
  A1  per_aircraft  4 -> 8           （一架次 8 个投放点）
  A2  cep_m        25 -> 60          （落点从"四点重叠"变"集群覆盖"）
      ring1 vehicle_hit 0.20 -> 0.24
      ring2 vehicle_hit 0.10 -> 0.14
  A4  sorties 2 -> 3 / response_turns 5 -> 3 / cost 60 -> 45
A3（扩到 7 环）按复审意见不做。B 系（改 vehicles.json）暂缓。

用法：
    python plan_v04a.py --dry-run     # 只打印差异，不写盘
    python plan_v04a.py --apply       # 落盘 + 同步 catalog / economy / PO
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\firepower_v02_work")
PACK = ROOT / "modpack" / "undertow_ru_firepower"

LOADOUT = "su35sm_rbk500_spbe"

PLAN = {
    "loadout": {
        "per_aircraft": 8,
        "cep_m": 60,
        "name": "8× RBK-500 SPBE-D cluster bombs",
        "name_zh": "8× RBK-500 SPBE-D 集束末敏炸弹",
        "description": ("Eight RBK-500 dispensers released over the target area. The engine resolves them as "
                        "eight cluster release points with a 60 m spread, each walking its blast rings for "
                        "vehicle roofs and punching an EFP into the top armour. No direct damage or "
                        "suppression against infantry; pair with HE or thermobaric fires."),
        "description_zh": ("八枚 RBK-500 集束炸弹投向目标区。引擎按八个投放点、60 m 散布结算，"
                           "逐环寻找车辆顶部并打出爆炸成型弹丸。对步兵没有直接杀伤与压制，"
                           "需与高爆弹或温压弹配合使用。"),
        "ring_vehicle_hit": {1: 0.24, 2: 0.14},
    },
    # 2026-12-31 拍板：A4 只含 sorties / response_turns，价格下调属于 v0.4 预案（B 杠杆），
    # 不得与未来降价重复叠加 → cost 保持 60。
    "aircraft": {
        "cost": 60,
        "sorties": 3,
        "response_turns": 3,
    },
}

CATALOG = {"cost_lp": 60}


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def diff(label: str, before, after) -> str:
    mark = "  " if before == after else "->"
    return f"  {label:<44} {before!r:>28} {mark} {after!r}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    if not (args.dry_run or args.apply):
        ap.error("pass --dry-run or --apply")

    air_p, cat_p, eco_p = (PACK / "data" / "aircraft.json",
                           PACK / "data" / "support_catalog.json",
                           PACK / "data" / "economy_override.json")
    air, cat, eco = load(air_p), load(cat_p), load(eco_p)

    lod = air["loadouts"][LOADOUT]
    ac = air["aircraft"]["su35sm"]
    item = next(i for i in cat["items"] if i["unit_id"] == "su_35sm")

    print("=== 载弹 su35sm_rbk500_spbe ===")
    print(diff("per_aircraft", lod.get("per_aircraft"), PLAN["loadout"]["per_aircraft"]))
    print(diff("cep_m", lod.get("cep_m"), PLAN["loadout"]["cep_m"]))
    print(diff("name", lod.get("name"), PLAN["loadout"]["name"]))
    for idx, val in PLAN["loadout"]["ring_vehicle_hit"].items():
        print(diff(f"blast_rings[{idx}].vehicle_hit",
                   lod["blast_rings"][idx].get("vehicle_hit"), val))
    print("=== 机体 su35sm ===")
    for k, v in PLAN["aircraft"].items():
        print(diff(k, ac.get(k), v))
    print("=== catalog su_35sm ===")
    print(diff("cost_lp", item.get("cost_lp"), CATALOG["cost_lp"]))

    # 红线断言
    errors = []
    pen = int(lod.get("vehicle_penetration", 0))
    if pen > 110:
        errors.append(f"vehicle_penetration {pen} > 110")
    if PLAN["loadout"]["per_aircraft"] * int(PLAN["aircraft"].get("sorties", 0)) > 24:
        errors.append("每场投放点超过 24（PvP 清排风险）")
    rings = lod["blast_rings"]
    for idx in PLAN["loadout"]["ring_vehicle_hit"]:
        if not (0.0 <= PLAN["loadout"]["ring_vehicle_hit"][idx] <= 0.0 + 1.0):
            errors.append(f"ring{idx} vehicle_hit 越界")
    if errors:
        print("RED LINE:", "; ".join(errors))
        return 2

    if args.dry_run:
        print("\n[dry-run] 未写入任何文件")
        return 0

    lod["per_aircraft"] = PLAN["loadout"]["per_aircraft"]
    lod["cep_m"] = PLAN["loadout"]["cep_m"]
    for k in ("name", "name_zh", "description", "description_zh"):
        if k in PLAN["loadout"]:
            lod[k] = PLAN["loadout"][k]
    for idx, val in PLAN["loadout"]["ring_vehicle_hit"].items():
        lod["blast_rings"][idx]["vehicle_hit"] = val
    ac.update(PLAN["aircraft"])
    item["cost_lp"] = CATALOG["cost_lp"]

    dump(air_p, air)
    dump(cat_p, cat)
    for table, key in (("artillery_costs", "su_35sm"), ("artillery_costs", "su35sm")):
        if table in eco and key in eco[table]:
            eco[table][key] = CATALOG["cost_lp"]
            break
    dump(eco_p, eco)
    print("\n[apply] aircraft.json / support_catalog.json / economy_override.json 已写入")
    return 0


if __name__ == "__main__":
    sys.exit(main())
