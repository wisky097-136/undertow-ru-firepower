#!/usr/bin/env python3
"""P0: validate the firepower DLC artillery data and remap the 8 broken
vanilla_template_refs in support_catalog.json to records that exist.

Run: python tools/p0_remap_templates.py [--apply]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "modpack" / "undertow_ru_firepower" / "data"
VANILLA = Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\pck_extracted\src\data")

# template ref -> (new ref, note)
REMAP = {
    "jltv_81mm_sp_mortar": ("ru_2s41_drok", "no 81/82mm battery in vanilla; own battery added"),
    "pbas_fpv_drone": ("fpv_drone", "vanilla record absent; nearest real FPV UAV"),
    "lav_ams_120mm": ("ru_2s42_lotos", "vanilla record absent; own 120mm gun-mortar battery added"),
    "isr_quadrotor_drone": ("isr_drone", "vanilla record absent; ISR drone template reused"),
    "m109a5_155mm": ("ru_tos_2", "vanilla record absent; thermobaric battery added (TOS-2)"),
    "m142_himars": ("ru_tornado_s", "vanilla record absent; MLRS battery added (Tornado-S)"),
    "ltv_m142_himars": ("ru_iskander_m", "vanilla record absent; single-launcher missile battery added"),
    "saab_jas_39_gripen_e": ("su34", "vanilla record absent; fixed-wing strike profile reused"),
}
SPECIAL = {
    "tos_3_drakon": "ru_tos_3",  # shares the m142_himars ref with tornado_s
    "2s43_malva": "ru_2s43_malva",
    "2s44_giatsint_k": "ru_2s44_giatsint_k",
    "2s35_koalitsiya": "ru_2s35_koalitsiya",
    "2s40_floks": "ru_2s40_floks",
}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main() -> int:
    apply = "--apply" in sys.argv
    art = load(DATA / "artillery.json")
    batteries = set(art["batteries"])
    rounds = set(art["rounds"])

    van_art = load(VANILLA / "artillery.json")
    van_bat = set(van_art["batteries"])
    van_rnd = set(van_art["rounds"])
    van_uav = set(load(VANILLA / "uavs.json")["uavs"])
    van_air = load(VANILLA / "aircraft.json")
    van_air_ids = set(van_air["aircraft"]) | set(van_air["area_air_defence"])
    van_veh = set(load(VANILLA / "vehicles.json")["vehicles"])
    van_ugv = set(load(VANILLA / "ugvs.json")["ugvs"])

    failures: list[str] = []

    # ---- data assertions -------------------------------------------------
    for bid, b in art["batteries"].items():
        for rid in b.get("ammo", {}):
            if rid not in rounds and rid not in van_rnd:
                failures.append(f"battery {bid}: unknown round {rid}")
        for key in ("guns", "base_response_turns", "quick_guns", "relocate_turns"):
            if key not in b:
                failures.append(f"battery {bid}: missing {key}")
        if b.get("side") != "OPFOR":
            failures.append(f"battery {bid}: side is not OPFOR")

    for rid, r in art["rounds"].items():
        pen = r.get("vehicle_penetration")
        if pen is not None and pen > 110:
            failures.append(f"round {rid}: penetration {pen} > 110")
        g = r.get("guidance")
        if g is not None and g not in ("LASER", "GPS"):
            failures.append(f"round {rid}: guidance {g} not LASER/GPS (no SENSOR_FUZED)")
        if r.get("smoke_type") == "multispectral":
            if r.get("smoke_turns") != 2:
                failures.append(f"round {rid}: thermal smoke must last 2 turns")
            if rid not in ("RU_THERMAL_SMOKE",):
                failures.append(f"round {rid}: unexpected multispectral round")

    # thermal smoke scarcity: at most 2 per battery
    for bid, b in art["batteries"].items():
        stock = b.get("ammo", {}).get("RU_THERMAL_SMOKE")
        if stock is not None and stock > 2:
            failures.append(f"battery {bid}: RU_THERMAL_SMOKE stock {stock} > 2")

    # keep the three NATO hard counters intact: our data must not remove smoke
    if "SMOKE" in art["rounds"]:
        failures.append("rounds must not redefine vanilla SMOKE")

    # ---- catalog remap ---------------------------------------------------
    cat_path = DATA / "support_catalog.json"
    cat = load(cat_path)
    remapped = []
    for item in cat["items"]:
        uid = item["unit_id"]
        ref = item.get("vanilla_template_ref", "")
        new = SPECIAL.get(uid) or (REMAP[ref][0] if ref in REMAP else None)
        if uid == "tos_3_drakon":
            new = "ru_tos_3"
        if new is None:
            continue
        if new in batteries:
            kind = "battery"
        elif new in van_air_ids:
            kind = "aircraft"
        elif new in van_uav or new in rounds and new in van_uav:
            kind = "uav"
        elif new in van_air_ids:
            kind = "aircraft"
        elif new in van_uav:
            kind = "uav"
        elif new in van_veh:
            kind = "vehicles"
        else:
            kind = "uav"
        if new not in batteries and new not in van_air_ids and new not in van_uav and new not in van_veh and new not in van_ugv:
            failures.append(f"catalog {uid}: remapped ref {new} does not exist anywhere")
        remapped.append((uid, ref, new, kind))
        item["vanilla_template_ref"] = new
        item["implemented_as"] = kind

    # every catalog ref must now resolve
    for item in cat["items"]:
        ref = item["vanilla_template_ref"]
        ok = (ref in batteries or ref in van_bat or ref in van_air_ids
              or ref in van_uav or ref in van_veh or ref in van_ugv)
        if not ok:
            failures.append(f"catalog {item['unit_id']}: unresolved ref {ref}")

    print(f"batteries added: {len(art['batteries'])}, rounds added: {len(art['rounds'])}")
    print(f"remapped refs: {len(remapped)}")
    for uid, old, new, kind in remapped:
        print(f"  {uid:18s} {old:22s} -> {new:20s} [{kind}]")

    if failures:
        print("\nFAIL:")
        for f in failures:
            print("  -", f)
        return 1

    if apply:
        cat_path.write_text(json.dumps(cat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("\napplied support_catalog.json")
    print("\nOK: all assertions passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
