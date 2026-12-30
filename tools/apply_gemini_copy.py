"""Apply Gemini's copy review (undertow_ru_firepower_copy_v0.2.json, 70 entries).

The review file is the single source of truth for player-facing text; this script
maps it onto the shippable JSON and reports every mismatch instead of guessing.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

SRC = Path(r"C:\Users\34007\Downloads\undertow_ru_firepower_copy_v0.2.json")
ROOT = Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\firepower_v02_work\modpack\undertow_ru_firepower")
TEXT_FIELDS = {"name", "name_zh", "desc", "description", "desc_zh", "description_zh",
               "description_en", "desc_short", "desc_short_zh", "short", "note"}

missing: list[str] = []
extra: list[str] = []


def load(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def save(rel: str, data: dict) -> None:
    (ROOT / rel).write_text(json.dumps(data, ensure_ascii=False, indent="\t") + "\n", encoding="utf-8")


def main() -> None:
    copy = json.loads(SRC.read_text(encoding="utf-8"))

    # ---- 1. catalog: 26 项短描述 ----
    cat = load("data/support_catalog.json")
    for it in cat["items"]:
        c = copy["catalog"].get(it["unit_id"])
        if not c:
            extra.append(f"catalog data item {it['unit_id']} has no copy entry")
            continue
        it["desc_short"] = c["desc_short"]
        it["desc_short_zh"] = c["desc_short_zh"]
    for uid in copy["catalog"]:
        if uid not in {i["unit_id"] for i in cat["items"]}:
            missing.append(f"copy.catalog {uid} not in data")
    save("data/support_catalog.json", cat)

    # ---- 2. artillery: 10 营名 + 简介 ----
    art = load("data/artillery.json")
    for bid, c in copy["artillery"].items():
        if bid not in art["batteries"]:
            missing.append(f"copy.artillery {bid} not in data")
            continue
        art["batteries"][bid]["name_zh"] = c["name_zh"]
        art["batteries"][bid]["description_zh"] = c["description_zh"]
    # ---- 3. rounds: 6 弹种 ----
    for rid, c in copy["rounds"].items():
        if rid not in art["rounds"]:
            missing.append(f"copy.rounds {rid} not in data")
            continue
        art["rounds"][rid]["name_zh"] = c["name_zh"]
        art["rounds"][rid]["description_zh"] = c["description_zh"]
    save("data/artillery.json", art)

    # ---- 4. aircraft: 3 机 ----
    air = load("data/aircraft.json")
    for aid, c in copy["aircraft"].items():
        if aid not in air["aircraft"]:
            missing.append(f"copy.aircraft {aid} not in data")
            continue
        air["aircraft"][aid]["name_zh"] = c["name_zh"]
        air["aircraft"][aid]["description"] = c["description"]
        air["aircraft"][aid]["description_zh"] = c["description_zh"]
    for lid, c in copy["loadouts"].items():
        if lid not in air["loadouts"]:
            missing.append(f"copy.loadout {lid} not in data (dropped on purpose?)")
            continue
        air["loadouts"][lid]["description"] = c["description"]
        air["loadouts"][lid]["description_zh"] = c["description_zh"]
    for lid in air["loadouts"]:
        if lid not in copy["loadouts"] and lid.startswith(("su35sm_", "su57_", "s70_")):
            extra.append(f"data loadout {lid} has no copy entry")
    save("data/aircraft.json", air)

    # ---- 5. uavs: 9 条 ----
    uav = load("data/uavs.json")
    for uid, c in copy["uavs"].items():
        if uid not in uav["uavs"]:
            missing.append(f"copy.uavs {uid} not in data")
            continue
        uav["uavs"][uid]["description"] = c["description"]
        uav["uavs"][uid]["description_zh"] = c["description_zh"]
    save("data/uavs.json", uav)

    # ---- 6. elite: 3 支（EN 名 from copy，ZH 名对齐文档标题）----
    zh_names = {
        "ru_sniper_pair": "阿尔法特勤中心狙击组",
        "ru_recon_squad": "第 45 近卫特种旅侦察组",
        "ru_command_squad": "信号旗特勤中心引导组",
    }
    el = load("data/elite_infantry_attachments.json")
    for item in el["items"]:
        uid = item["unit_id"]
        c = copy["elite"].get(uid)
        if not c:
            missing.append(f"copy.elite {uid} not in elite list")
            continue
        item["name"] = c["name"]
        item["name_zh"] = zh_names.get(uid, c.get("name_zh", item.get("name_zh", "")))
        item["description_en"] = c["description_en"]
        item["description_zh"] = c["description_zh"]
    save("data/elite_infantry_attachments.json", el)

    # ---- 7. 靶场 meta ----
    mp = load("maps/ru_firepower_range.json")
    r = copy["meta"]["range"]
    mp["meta"]["name"] = r["name"]
    mp["meta"]["name_zh"] = r["name_zh"]
    mp["meta"]["description"] = r["description"]
    mp["meta"]["description_zh"] = r["description_zh"]
    save("maps/ru_firepower_range.json", mp)

    # ---- 8. mod 元信息 ----
    mod = load("mod.json")
    mod["name"] = copy["mod"]["name"]
    mod["description"] = copy["mod"]["description"]
    mod["description_zh"] = copy["mod"]["description_zh"]
    save("mod.json", mod)

    print(f"applied: catalog {len(copy['catalog'])} / artillery {len(copy['artillery'])} / rounds {len(copy['rounds'])}")
    print(f"         aircraft {len(copy['aircraft'])} / loadouts {len(copy['loadouts'])} / uavs {len(copy['uavs'])}")
    print(f"         elite {len(copy['elite'])} / meta.range / mod")
    if missing:
        print("\ncopy entries with no data record:")
        for m in missing:
            print("  -", m)
    if extra:
        print("\ndata records with no copy entry:")
        for e in extra:
            print("  -", e)


if __name__ == "__main__":
    main()
