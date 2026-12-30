#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第三轮复审后的收尾修正（幂等）。

包含：
1. data/formations.json overlay —— 让 RU_COMMAND_SQUAD（原版 formations 无引用）进 PvP 编组列表；
   只追加 DLC 自己的两个包，不与原版 id 撞重（`ru_firepower_command_squad` / `ru_firepower_laser_section`）。
2. mi28nm_lmur 的 per_aircraft 8 → 4（与 "eight per pair" 文案口径统一：每架 4 枚、双机 8 枚）。
3. infantry.json：补 3 支精锐的 description_zh / name_zh；RU_COMMAND_SQUAD 视野 45 → 58（不该低于侦察班）。
4. elite_infantry_attachments.json：重写为与 infantry.json 一致的登记表（旧表数值 82/66/72 已过期）。
5. mod.json：登记 formations 模块。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "modpack" / "undertow_ru_firepower"
D = PACK / "data"
changes = []


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def dump(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent="\t") + "\n", encoding="utf-8")


# ---------------------------------------------------------------- 1. formations overlay
FORMATIONS = {
    "_comment": [
        "Undertow: Russian Firepower — battle group packages for the DLC laser-designation teams.",
        "ModContent merges this file's `packages` list on top of src/data/formations.json (core/mod_content.gd:18).",
        "Only DLC-owned ids are appended here; vanilla package ids are never touched.",
        "faction tag 'russia' matches the faction row in src/data/factions.json (formations: ['russia']).",
    ],
    "packages": [
        {
            "id": "ru_firepower_command_squad",
            "name": "Command Designator Team",
            "echelon": "SECTION",
            "kind": "team",
            "faction": "russia",
            "count": 1,
            "platforms": ["ru_command_squad"],
        },
        {
            "id": "ru_firepower_laser_section",
            "name": "Laser Designation Section",
            "echelon": "SECTION",
            "kind": "team",
            "faction": "russia",
            "count": 1,
            "platforms": ["ru_command_squad"],
            "composition": ["ru_command_squad", "ru_recon_squad"],
        },
    ],
}
fp = D / "formations.json"
old = load(fp) if fp.exists() else None
if old != FORMATIONS:
    dump(fp, FORMATIONS)
    changes.append("data/formations.json: 2 个 DLC 编组包（command squad + laser section）")

# ---------------------------------------------------------------- 2. Mi-28NM per_aircraft
ap = D / "aircraft.json"
air = load(ap)
lo = air["loadouts"].get("mi28nm_lmur")
if lo and int(lo.get("per_aircraft", 0)) != 4:
    lo["per_aircraft"] = 4
    lo["description"] = ("Four LMUR guided missiles per aircraft — eight in a pair — one guided hit per vehicle, "
                         "with the launcher kept at stand-off.")
    lo["description_zh"] = "每架 4 枚产品-305 制导弹，双机共 8 枚；每枚打一个目标，发射后保持防区外。"
    dump(ap, air)
    changes.append("data/aircraft.json: mi28nm_lmur per_aircraft 8 -> 4（与 eight per pair 统一）")

# ---------------------------------------------------------------- 3. infantry.json
ip = D / "infantry.json"
inf_doc = load(ip)
inf = inf_doc["infantry"]
ZH = {
    "RU_SNIPER_PAIR": {
        "name_zh": "狙击双人组",
        "description_zh": (
            "俄军旅属狙击排的双人狙击组：狙击手携 SV-98 7.62×54mmR 步枪，观察手配 AK-12、观瞄镜与热像仪。"
            "有效射程约 1000 米，观察手同时兼任训练有素的炮击观察员，可为制导弹提供 80 格以内的目标照射。"
            "双人组目标特征极小、隐蔽极好，是前沿最不容易被发现的一双眼睛；代价是近战生存力低，一旦被炮火或烟幕盖住就只能撤。"
        ),
    },
    "RU_RECON_SQUAD": {
        "name_zh": "侦察班",
        "description_zh": (
            "旅侦察连的六人侦察班：AK-74M 配热像仪、PKP 佩切涅格通用机枪、GP-25 榴弹发射器与一次性 RPG-26。"
            "它的价值不在火力而在“看得远、藏得住、能引导”——班组可为 120 格内的制导弹照目标，"
            "把一次炮击观察直接变成精确打击。人数少、阵地坚守能力弱，转移时容易被热像仪抓到。"
        ),
    },
    "RU_COMMAND_SQUAD": {
        "name_zh": "指挥指示组",
        "description_zh": (
            "旅指挥部的六人指挥与目标指示组，人员与侦察班同源，但观瞄、通信与激光器材更好，专门为图外精确火力做末端照射。"
            "它能在 120 格距离维持激光光斑，是俄军精确打击链条上射程最远的一环；目标特征略大于侦察班，"
            "必须依托地形、烟幕或装甲掩护，否则一旦被反炮兵或无人机发现就会迅速失去照射能力。"
        ),
    },
}
for uid, patch in ZH.items():
    rec = inf[uid]
    for k, v in patch.items():
        if rec.get(k) != v:
            rec[k] = v
            changes.append(f"data/infantry.json: {uid}.{k} 更新")
if float(inf["RU_COMMAND_SQUAD"].get("spotting_rating", 0)) < 56.0:
    inf["RU_COMMAND_SQUAD"]["spotting_rating"] = 58.0
    changes.append("data/infantry.json: RU_COMMAND_SQUAD.spotting_rating 45 -> 58（不再低于侦察班）")
dump(ip, inf_doc)

# ---------------------------------------------------------------- 4. elite attachments 重写
ELITE = {
    "schema_version": "0.2",
    "_comment": [
        "DLC registry for the three laser-designation infantry teams.",
        "Numbers here mirror data/infantry.json — that file is what the engine reads; this one is the design record.",
        "Kept out of MERGED_COLLECTIONS on purpose: the engine has no reader for it (see docs/DECISIONS.md D-006).",
    ],
    "mod_id": "undertow_ru_firepower",
    "placement_note": "地面步兵配属池（battle group roster），不放入 ARTILLERY_ORDER 场外支援栏。",
    "items": [
        {
            "unit_id": "ru_sniper_pair",
            "data_id": "RU_SNIPER_PAIR",
            "name_zh": "狙击双人组",
            "status": "vanilla_existing_overridden",
            "cost_lp": 25,
            "role": "反步兵/反器材/前出观察",
            "base_concealment": 74.0,
            "spotting_rating": 62.0,
            "laser_designation": {
                "enabled": True,
                "tier": "basic",
                "range_hexes": 80,
                "max_targets": 1,
                "duration_turns_delta": 0,
                "note": "轻装前出观察/照射；射程 80 格，单目标。",
            },
            "portrait": "assets/portraits/ru_sniper_pair.png",
        },
        {
            "unit_id": "ru_recon_squad",
            "data_id": "RU_RECON_SQUAD",
            "name_zh": "侦察班",
            "status": "vanilla_existing_overridden",
            "cost_lp": 30,
            "role": "前出侦察/目标指示",
            "base_concealment": 62.0,
            "spotting_rating": 56.0,
            "laser_designation": {
                "enabled": True,
                "tier": "standard",
                "range_hexes": 120,
                "max_targets": 1,
                "duration_turns_delta": 1,
                "note": "主力前出照射：120 格，单目标，入射窗口比狙击组更宽。",
            },
            "portrait": "assets/portraits/ru_recon_squad.png",
        },
        {
            "unit_id": "ru_command_squad",
            "data_id": "RU_COMMAND_SQUAD",
            "name_zh": "指挥指示组",
            "status": "dlc_new_unit",
            "cost_lp": 35,
            "role": "远端照射/指挥协同",
            "base_concealment": 65.0,
            "spotting_rating": 58.0,
            "laser_designation": {
                "enabled": True,
                "tier": "advanced",
                "range_hexes": 120,
                "max_targets": 2,
                "duration_turns_delta": 2,
                "note": "精确打击链最远一环：120 格，可同时照顾两个目标，窗口最长。",
            },
            "portrait": "assets/portraits/ru_command_squad.png",
        },
    ],
}
ep = D / "elite_infantry_attachments.json"
if load(ep) != ELITE:
    dump(ep, ELITE)
    changes.append("data/elite_infantry_attachments.json: 重写为与 infantry.json 一致的登记表（去掉过期数值与 phase1_v02 旗标）")

# ---------------------------------------------------------------- 5. mod.json
mp = PACK / "mod.json"
mod = load(mp)
if "formations" not in mod["modules"]:
    mod["modules"]["formations"] = "data/formations.json"
    dump(mp, mod)
    changes.append("mod.json: 登记 formations 模块")

print(f"changes: {len(changes)}")
for c in changes:
    print("  -", c)
