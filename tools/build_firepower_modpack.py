#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate undertow_ru_firepower modpack overlay JSON from base game data.

Strictly reuses vanilla ARTILLERY_ORDER templates and applies the hard
"cheaper (-20%~-30%), faster (-1 delay/cd), stronger (+15%~+35% power/ammo)"
doctrine from support_catalog.json. Never touches base PCK or campaign saves.

Usage:
    python3 tools/build_firepower_modpack.py --base-dir <pck_extracted/src/data>
"""
import argparse
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOD_DIR = ROOT / "modpack" / "undertow_ru_firepower"
CATALOG_PATH = MOD_DIR / "data" / "support_catalog.json"


def pct(value_str: str) -> float:
    return float(str(value_str).strip().rstrip("%")) / 100.0


def apply_doctrine(base_rec: dict, item: dict) -> dict:
    rec = copy.deepcopy(base_rec)
    rec["id"] = item["unit_id"]
    rec["name"] = item["name_zh"]
    rec["name_zh"] = item["name_zh"]
    rec["tier"] = item["tier"]
    rec["unlock_node"] = item["unlock_node"]
    if "recon_vision_tier" in item:
        rec["recon_vision_tier"] = item["recon_vision_tier"]
        rec["recon_vision_delta_hex"] = int(item["recon_vision_delta_hex"])
    if "laser_designation" in item:
        rec["laser_designation"] = item["laser_designation"]
    for k in ("role_archetype", "blast_radius_delta_hex", "blast_damage_mult", "precision_guided", "munition_guidance_type", "munition_guidance_note", "laser_guided_eligible", "thermobaric_vfx_source_ref", "thermobaric_tier", "thermobaric_blast_anchor", "thermobaric_blast_radius_delta_vs_anchor", "thermobaric_vfx_clone_required"):
        if k in item:
            rec[k] = item[k]
    rec["min_phase"] = int(item["min_phase"])
    rec["cost_lp"] = int(item["cost_lp"])
    rec["upkeep_lp"] = int(item["upkeep_lp"])
    rec["portrait"] = f"assets/portraits/{item['unit_id']}.png"

    # Speed multipliers (clamp safely to >= 0 / >= 1)
    for k in ("call_delay", "response_turns", "delay_turns"):
        if k in rec and isinstance(rec[k], (int, float)):
            rec[k] = max(0, int(rec[k]) + int(item.get("call_delay_delta", -1)))
    for k in ("cooldown", "cooldown_turns", "reload_turns"):
        if k in rec and isinstance(rec[k], (int, float)):
            rec[k] = max(1, int(rec[k]) + int(item.get("cooldown_delta", -1)))

    # Power & ammo multipliers
    p_mult = 1.0 + pct(item.get("power_bonus_pct", "+0%"))
    a_mult = 1.0 + pct(item.get("ammo_bonus_pct", "+0%"))
    for k in ("damage", "power", "suppression", "blast_power", "penetration"):
        if k in rec and isinstance(rec[k], (int, float)):
            rec[k] = round(rec[k] * p_mult, 2)
    for k in ("ammo", "salvo_size", "rounds", "sorties", "charges"):
        if k in rec and isinstance(rec[k], (int, float)):
            rec[k] = max(1, int(round(rec[k] * a_mult)))
    return rec


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-dir", default="", help="Path to extracted src/data folder (optional).")
    args = parser.parse_args()

    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    base_support = {}
    if args.base_dir:
        bd = Path(args.base_dir)
        for candidate in ("support.json", "artillery.json", "vehicles.json"):
            p = bd / candidate
            if p.is_file():
                raw = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    base_support.update(raw.get("support", raw.get("artillery", raw.get("vehicles", {}))))

    out = {
        "mod_id": catalog["mod_id"],
        "schema_version": catalog["schema_version"],
        "artillery_order_add": [i["unit_id"] for i in catalog["items"]],
        "economy": {
            "artillery_costs": {i["unit_id"]: i["cost_lp"] for i in catalog["items"]},
            "artillery_upkeep": {i["unit_id"]: i["upkeep_lp"] for i in catalog["items"]},
            "artillery_min_phase": {i["unit_id"]: i["min_phase"] for i in catalog["items"]},
        },
        "support_records": {},
    }
    for item in catalog["items"]:
        tpl_id = item["vanilla_template_ref"]
        tpl = base_support.get(tpl_id, {"template_ref": tpl_id})
        out["support_records"][item["unit_id"]] = apply_doctrine(tpl, item)

    dest = MOD_DIR / "data" / "generated_overlay.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Wrote {dest} ({len(out['support_records'])} entries).")


if __name__ == "__main__":
    main()
