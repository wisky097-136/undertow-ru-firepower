#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.2 平衡微调（用户 2026-12-30 19:53 指令）：价格下探 + 精确弹药窗口 + 转移冷却。

规则（全部幂等）：
- 无人机：先对齐目录价，再把负责激光标定的两型侦察机下探 —— supercam_s350 15、orlan_30_dlc 30。
  四个文件同步：uavs.json.offmap_support.cost、support_catalog.cost_lp、economy_override.
- 精锐激光步兵各降 5 LP：RU_SNIPER_PAIR 25、RU_RECON_SQUAD 30、RU_COMMAND_SQUAD 35
  （elite_infantry_attachments.json + infantry.json 的 cost，后者才是引擎实际读的）。
- data/artillery.json：精确/制导弹种备弹 +2（KRASNOPOL_M2、TOS_THERMOBARIC、9M544、ISKANDER_M）；
  转移冷却 transport/relocate 若为 2 回合 -> 1 回合。
- 不动：vehicle_penetration（≤110 红线）、RU_THERMAL_SMOKE 2 发/2 回合。
"""
import json
from pathlib import Path

D = Path(__file__).resolve().parent.parent / "modpack" / "undertow_ru_firepower" / "data"


def load(name):
    return json.loads((D / name).read_text(encoding="utf-8"))


def save(name, doc):
    (D / name).write_text(json.dumps(doc, ensure_ascii=False, indent="\t") + "\n", encoding="utf-8")


log = []

# ---- 1. 无人机价格 -------------------------------------------------------
UAV_COST = {"supercam_s350": 15, "orlan_30_dlc": 30}
uav = load("uavs.json")
for uid, want in UAV_COST.items():
    off = uav["uavs"][uid]["offmap_support"]
    if off.get("cost") != want:
        log.append(f"uavs.json {uid}: cost {off.get('cost')} -> {want}")
        off["cost"] = want
save("uavs.json", uav)

cat = load("support_catalog.json")
for it in cat["items"]:
    want = UAV_COST.get(it["unit_id"])
    if want is not None and it.get("cost_lp") != want:
        log.append(f"support_catalog {it['unit_id']}: cost_lp {it.get('cost_lp')} -> {want}")
        it["cost_lp"] = want
save("support_catalog.json", cat)

econ = load("economy_override.json")
for table in ("artillery_costs", "artillery_upkeep", "artillery_min_phase"):
    block = econ.get(table) or {}
    for uid, want in UAV_COST.items():
        if uid in block and table == "artillery_costs" and block[uid] != want:
            log.append(f"economy_override.{table}[{uid}]: {block[uid]} -> {want}")
            block[uid] = want
save("economy_override.json", econ)

# ---- 2. 精锐步兵价格 ----------------------------------------------------
ELITE_COST = {"ru_sniper_pair": 25, "ru_recon_squad": 30, "ru_command_squad": 35}
elite = load("elite_infantry_attachments.json")
for it in elite["items"]:
    want = ELITE_COST.get(it["unit_id"])
    if want is not None and it.get("cost_lp") != want:
        log.append(f"elite {it['unit_id']}: cost_lp {it.get('cost_lp')} -> {want}")
        it["cost_lp"] = want
save("elite_infantry_attachments.json", elite)

inf = load("infantry.json")
for key, rec in inf["infantry"].items():
    want = ELITE_COST.get(key.lower()) or ELITE_COST.get(key)
    if want is not None and rec.get("cost") != want:
        log.append(f"infantry.json {key}: cost {rec.get('cost')} -> {want}")
        rec["cost"] = want
save("infantry.json", inf)

# ---- 3. 精确弹药窗口 + 转移冷却 ------------------------------------------
PRECISION = {"KRASNOPOL_M2", "TOS_THERMOBARIC", "9M544", "ISKANDER_M"}
RELOC = {"ru_2s43_malva", "ru_2s44_giatsint_k", "ru_2s35_koalitsiya",
         "ru_tos_2", "ru_tos_3", "ru_tornado_s"}
art = load("artillery.json")
# 绝对值而非 +=，脚本可任意重跑（v0.3 定稿值）
PRECISION_TARGET = {
    ("ru_2s43_malva", "KRASNOPOL_M2"): 6,
    ("ru_2s44_giatsint_k", "KRASNOPOL_M2"): 6,
    ("ru_2s35_koalitsiya", "KRASNOPOL_M2"): 5,
    ("ru_tos_2", "TOS_THERMOBARIC"): 8,
    ("ru_tos_3", "TOS_THERMOBARIC"): 6,
    ("ru_tornado_s", "9M544"): 4,
    ("ru_iskander_m", "ISKANDER_M"): 3,
}
for bid, b in art["batteries"].items():
    ammo = b.get("ammo") or {}
    for rid in list(ammo):
        want = PRECISION_TARGET.get((bid, rid))
        if want is not None and ammo[rid] != want:
            log.append(f"{bid}: {rid} {ammo[rid]} -> {want}")
            ammo[rid] = want
    if bid in RELOC and int(b.get("relocate_turns", 0)) == 2:
        log.append(f"{bid}: relocate_turns 2 -> 1")
        b["relocate_turns"] = 1
save("artillery.json", art)

print(f"changes: {len(log)}")
for line in log:
    print("  " + line)
