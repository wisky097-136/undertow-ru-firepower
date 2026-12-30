#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round 5：按 Gemini 第 4 轮（10 附件版）像素级结论做的一致性修正。

修正项：
  A. aircraft.json
     1. mi28nm_lmur / ka52m_305：LMUR 计数口径统一 —— name 2× + weapon_groups.count 2 +
        per_aircraft 8（= 2 LMUR + 6 Vikhr 的"每架次打击次数"，与原版 ka52_vikhr:12 同语义）+
        中英文案改为 "两枚 305 + 六枚 Vikhr / 双机四枚 305"。
     2. 外层 guidance 由 "LASER" 改 "MISSILE / GUN"，seeker 由 "laser" 改 "eo"
        （原版 air_operations.gd:2209 是 `guidance == "LASER"` 才走激光指示流程，
         305 是 EO/人在回路，写成 LASER 会被误当激光弹处理）。
     3. su35sm_ofab500：非制导炸弹，guidance → "UNGUIDED"（原版 su34_ofab250 同），删 seeker。
     4. mi_28nm 删掉从 ah64e 抄来的 wreck 块（tads/m230/hellfire 外观标签，纯视觉残留；
        原版 su34 也没有 wreck 字段）。
  B. artillery.json：ru_iskander_m description 改 3 发口径；_note 的 guided stock 改为 2–6。
  C. formations.json：platforms/composition 改用数据 id 大写形式（RU_COMMAND_SQUAD 等），
     与 infantry.json / encyclopedia.json 完全一致（引擎用 unit_id.to_upper() 兜底，但显式大写更稳）。
  D. mod.json：modules 补 data/encyclopedia.json。
  E. elite_infantry_attachments.json：加 _note 说明 max_targets/duration_turns_delta 是设计备忘，引擎不读。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "modpack" / "undertow_ru_firepower"
D = PACK / "data"
changes = []


def load(name):
    return json.loads((D / name).read_text(encoding="utf-8"))


def save(name, obj):
    (D / name).write_text(json.dumps(obj, ensure_ascii=False, indent="\t") + "\n", encoding="utf-8")


# ---------------- A. aircraft.json
ac = load("aircraft.json")
for lid, zh_tail in (("mi28nm_lmur", "每架两枚 305 与六枚 Vikhr，双机共四枚 305"),
                     ("ka52m_305", "每架两枚 305 与六枚 Vikhr，双机共四枚 305")):
    ld = ac["loadouts"][lid]
    ld["per_aircraft"] = 8
    ld["guidance"] = "MISSILE / GUN"
    ld["seeker"] = "eo"
    ld["description"] = ("Two product-305 LMUR and six 9K121 Vikhr per aircraft, plus the 30 mm cannon. "
                         "LMUR is a fire-and-forget top attack round with a 14 km reach; the Vikhrs cover "
                         "shorter-range targets. Four LMUR in a two-helicopter flight.")
    ld["description_zh"] = ("每架携带两枚产品-305 LMUR 与六枚 9K121 Vikhr，外加 2A42 30 mm 机炮。"
                            "305 是发射后不管的攻顶弹，射程 14 km；Vikhr 负责更近的目标。"
                            "双机编队共四枚 305。" + zh_tail)
    changes.append(f"aircraft.loadouts.{lid}: per_aircraft=8, guidance=MISSILE / GUN, seeker=eo, desc 统一")

ld = ac["loadouts"]["su35sm_ofab500"]
ld["guidance"] = "UNGUIDED"
ld.pop("seeker", None)
changes.append("aircraft.loadouts.su35sm_ofab500: guidance=UNGUIDED, seeker 删除")

mi = ac["aircraft"].get("mi_28nm")
if mi is not None and "wreck" in mi:
    mi.pop("wreck")
    changes.append("aircraft.mi_28nm: 删除继承自 ah64e 的 wreck 块（视觉残留）")
save("aircraft.json", ac)

# ---------------- B. artillery.json
art = load("artillery.json")
isk = art["batteries"].get("ru_iskander_m", {})
if isk:
    isk["description"] = ("Three 9M723 rounds per battle — the widest single strike in the package. "
                          "Ballistic, GPS-referenced: it erases one grid where it was called, "
                          "never chases a moving vehicle.")
    isk["description_zh"] = ("每场三发 9M723，是本包覆盖面最大的一击。弹道、GPS 坐标式："
                             "在呼叫时的格里清场，不会追移动车辆。")
    changes.append("artillery.ru_iskander_m: description 改 3 发口径")
note = str(art.get("_note", ""))
if "guided stock 2-4" in note:
    art["_note"] = note.replace("guided stock 2-4 per battery", "guided stock 2-6 per battery")
    changes.append("artillery._note: guided stock 2-4 → 2-6")
save("artillery.json", art)

# ---------------- C. formations.json（数据 id 大写）
fo = load("formations.json")
ren = {"ru_command_squad": "RU_COMMAND_SQUAD", "ru_recon_squad": "RU_RECON_SQUAD"}
for p in fo["packages"]:
    p["platforms"] = [ren.get(x, x) for x in p["platforms"]]
    if p.get("composition"):
        p["composition"] = [ren.get(x, x) for x in p["composition"]]
save("formations.json", fo)
changes.append("formations: platforms/composition 改为数据 id 大写（RU_COMMAND_SQUAD / RU_RECON_SQUAD）")

# ---------------- D. mod.json
mod_path = PACK / "mod.json"
mod = json.loads(mod_path.read_text(encoding="utf-8"))
mod.setdefault("modules", {})
if "encyclopedia" not in mod["modules"]:
    mod["modules"]["encyclopedia"] = "data/encyclopedia.json"
    changes.append("mod.json: modules 补 encyclopedia")
mod_path.write_text(json.dumps(mod, ensure_ascii=False, indent="\t") + "\n", encoding="utf-8")

# ---------------- E. elite note
el = load("elite_infantry_attachments.json")
el["_note"] = ("laser_designation.* 为登记表口径，实机生效值来自 artillery.json 的 "
               "laser_designation 全局字段与 infantry.json 的 laser_designator；"
               "max_targets / duration_turns_delta 是设计备忘，引擎不读取。")
save("elite_infantry_attachments.json", el)
changes.append("elite: 加 _note 说明备忘字段")

print(f"changes: {len(changes)}")
for c in changes:
    print(" -", c)
