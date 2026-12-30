#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""build_p0_fixes.py — 修 Gemini 指出的两个 P0 + 两个 P1（数据层，零脚本）。

P0-1  新增 data/infantry.json：三支精锐步兵里的新单位 RU_COMMAND_SQUAD（base_type 链），
      并给既有 RU_RECON_SQUAD / RU_SNIPER_PAIR 补 laser_designator / designate_ap / cost。
P0-2  目录 26 项 vs 实际 22 项：补 su_34m_umpk / mi_28nm / ka_52m_305（aircraft.json）
      与 pantsir_sm（aircraft.json -> area_air_defence）。
P1-1  Su-35SM 严格对标 F-16：first_look 1.0、a2a_pk 0.50、挂载回到 4 种（去掉 R-73）。
P1-2  删除引擎不读的 data/generated_overlay.json 与 data/showcase_range.json。

用法：python tools/build_p0_fixes.py   （幂等：以 engine 数据为基准重建，不依赖上次结果）
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "modpack" / "undertow_ru_firepower"
VANILLA = Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\pck_extracted\src\data")


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def dump(p, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent="\t") + "\n", encoding="utf-8")


# ---------- P0-1: infantry.json ----------
van_inf = load(VANILLA / "infantry.json")["infantry"]
recon = json.loads(json.dumps(van_inf["RU_RECON_SQUAD"]))
sniper = json.loads(json.dumps(van_inf["RU_SNIPER_PAIR"]))

recon["laser_designator"] = 120.0
recon["designate_ap"] = 1
recon["cost"] = 35
sniper["laser_designator"] = 80.0
sniper["designate_ap"] = 1
sniper["cost"] = 30

command = json.loads(json.dumps(recon))
command.update({
    "id": "RU_COMMAND_SQUAD",
    "base_type": "RU_RECON_SQUAD",
    "name": "Command Designator Team",
    "name_zh": "信号旗特勤中心引导组",
    "description": "Six-man forward air controller and designator team from the FSB signals service: "
                   "two observers with thermal optics and a laser designator, a radio operator and a small "
                   "security element. Keeps the spot for Krasnopol and Kitolov shells while the battery answers; "
                   "carries little firepower of its own and cannot survive a direct mortar correction.",
    "description_zh": "俄联邦安全局信号旗特勤中心的前沿空地引导小组：两名携带热像与激光照射器的观察手、"
                      "一名电台手和少量自卫人员。为红土地/基托洛夫制导炮弹持续指示目标，自卫火力很弱，"
                      "经不起迫击炮的定点修正。",
    "laser_designator": 120.0,
    "designate_ap": 1,
    "cost": 40,
    "role": "recon",
    "quality": "elite",
    "base_concealment": 65.0,
    "spotting_rating": 45.0,
    "is_enemy_unit": False,
})
infantry_doc = {
    "_comment": "undertow_ru_firepower: 精锐引导步兵。RU_RECON_SQUAD / RU_SNIPER_PAIR 为原版记录的整体替换"
                "（只补 laser_designator / designate_ap / cost，其余字段逐字节复制），"
                "RU_COMMAND_SQUAD 为新增（base_type 指向 RU_RECON_SQUAD，靠原版 squad_type 链解析）。",
    "infantry": {
        "RU_SNIPER_PAIR": sniper,
        "RU_RECON_SQUAD": recon,
        "RU_COMMAND_SQUAD": command,
    },
}
dump(PACK / "data" / "infantry.json", infantry_doc)
print("infantry.json: 3 records (2 replaced vanilla + 1 new)")

# ---------- P0-2 / P1-1: aircraft.json ----------
van_ac = load(VANILLA / "aircraft.json")
ac = load(PACK / "data" / "aircraft.json")

# P1-1 Su-35SM 严格对标 F-16
ac["aircraft"]["su35sm"]["first_look"] = 1.0
ac["aircraft"]["su35sm"]["flight"] = 2
ac["aircraft"]["su35sm"]["description"] = (
    "Heavy twin-engine fighter filling the same four slots as the F-16: CAP, laser strike, unguided stick and SEAD. "
    "With six R-77-1 it trades the F-16's agility for endurance and a longer sortie list, not for better odds per shot."
)
ac["aircraft"]["su35sm"]["description_zh"] = (
    "重型双发多用途战机，四个挂载位与 F-16 一一对应：制空、激光精确打击、无制导覆盖与反辐射压制。"
    "六枚 R-77-1 换来的是滞空与出动次数，而不是单发命中率——与 F-16 同档。"
)
if "su35sm_kh31p" in ac["loadouts"]:
    ac["loadouts"]["su35sm_kh31p"]["description_zh"] = "两枚 Kh-31P 反辐射导弹，专打开机雷达。"
ac["aircraft"]["su35sm"]["loadouts"] = ["su35sm_r77", "su35sm_kab500l", "su35sm_ofab500", "su35sm_kh31p"]
for lo_id in ("su35sm_r77", "su35sm_kab500l", "su35sm_ofab500"):
    if lo_id in ac["loadouts"]:
        ac["loadouts"][lo_id].setdefault("description_zh", ac["loadouts"][lo_id].get("description", ""))
        ac["loadouts"][lo_id]["a2a_pk"] = 0.50 if "a2a_pk" in ac["loadouts"][lo_id] else ac["loadouts"][lo_id].get("a2a_pk", 0.50)
ac["loadouts"].pop("su35sm_r73", None)

# su_34m_umpk ← 原版 su34 克隆
su34m = json.loads(json.dumps(van_ac["aircraft"]["su34"]))
su34m.update({
    "name": "Su-34M Fullback (UMPK)",
    "short": "Su-34M",
    "support_faction": "",
    "cost": 95,
    "flight": 2,
    "sorties": 2,
    "first_look": 0.9,
    "loadouts": ["su34m_umpk_fab", "su34m_kh31p"],
    "description": "Su-34M strike variant working the UMPK glide-bomb corridor: two FAB-500 with planning kits, "
                   "released from stand-off and corrected by GLONASS. Wide stocking with little anti-armour bite; "
                   "a pair of Kh-31P is carried when the corridor has to be opened first.",
    "description_zh": "Su-34M 的 UMPK 滑翔炸弹构型：两枚挂滑翔套件的 FAB-500，防区外投放、卫星修正。"
                      "覆盖面广但反装甲穿透有限；需要先开走廊时换挂两枚 Kh-31P。",
})
su34m.pop("description_pl", None)
umpk = json.loads(json.dumps(van_ac["loadouts"]["su34_kab500l"]))
umpk.update({
    "name": "2× FAB-500 UMPK",
    "weapon": "FAB-500 UMPK",
    "weapon_native": "ФАБ-500 УМПК",
    "description": "Two 500 kg bombs with UMPK planning kits, released from stand-off and corrected by GLONASS. "
                   "One grid, wide blast, thin anti-armour effect; the release point keeps the aircraft outside most short-range SAM.",
    "description_zh": "两枚 500 公斤滑翔套件炸弹，防区外投放、卫星修正。覆盖广、后劲足但穿甲弱；"
                      "投放点能让飞机避开多数近程防空。",
    "guidance": "GPS",
    "seeker": "gps",
    "guided": True,
    "guided_hit_chance": 0.88,
    "release_km": 40.0,
    "per_aircraft": 2,
})
umpk.pop("description_pl", None)
sead = json.loads(json.dumps(van_ac["loadouts"]["su34_kh31p"]))
sead.pop("description_pl", None)
sead["description_zh"] = "两枚 Kh-31P 反辐射导弹，压掉开机的搜索雷达。"
ac["loadouts"]["su34m_umpk_fab"] = umpk
ac["loadouts"]["su34m_kh31p"] = sead
ac["aircraft"]["su_34m_umpk"] = su34m

# mi_28nm ← 原版 ka52 克隆（rotary）
mi28 = json.loads(json.dumps(van_ac["aircraft"]["ka52"]))
mi28.update({
    "name": "Mi-28NM Night Hunter",
    "short": "Mi-28NM",
    "support_faction": "",
    "cost": 95,
    "flight": 2,
    "sorties": 2,
    "turnaround_turns": 4,
    "loadouts": ["mi28nm_lmur", "mi28nm_ataka"],
    "description": "Mi-28NM attack-helicopter pair with the LMUR heavy missile: one guided hit can finish a tank, "
                   "but the pair must hold a position with sight lines and stays exposed while it works.",
    "description_zh": "Mi-28NM 武装直升机双机，挂产品-305 重型导弹：一次命中即可解决坦克，"
                      "但双机必须停在有视线的位置，且作业期间持续暴露。",
})
mi28.pop("description_pl", None)
lmur = json.loads(json.dumps(van_ac["loadouts"]["ka52_vikhr"]))
lmur.update({
    "name": "8× Izdeliye-305",
    "weapon": "Izdeliye-305",
    "weapon_native": "Изделие-305",
    "description": "Eight LMUR guided missiles per pair: one guided hit per tank, with the launcher kept at stand-off.",
    "description_zh": "双机各挂八枚产品-305制导导弹：对坦克一次命中即可，发射距离保持在防区外。",
    "guidance": "LASER",
    "seeker": "laser",
    "guided": True,
    "per_aircraft": 8,
})
lmur.pop("description_pl", None)
ataka = json.loads(json.dumps(van_ac["loadouts"]["ka52_mixed"]))
ataka.update({"description_zh": "Ataka 反坦克导弹与火箭弹混挂，兼顾车辆与软目标。"})
ataka.pop("description_pl", None)
ac["loadouts"]["mi28nm_lmur"] = lmur
ac["loadouts"]["mi28nm_ataka"] = ataka
ac["aircraft"]["mi_28nm"] = mi28

# ka_52m_305 ← 原版 ka52m 克隆 + 产品-305 挂载
ka52m = json.loads(json.dumps(van_ac["aircraft"].get("ka52m", van_ac["aircraft"]["ka52"])))
ka52m.update({
    "name": "Ka-52M Alligator (Izdeliye-305)",
    "short": "Ka-52M",
    "support_faction": "",
    "cost": 105,
    "loadouts": ["ka52m_305", "ka52m_vikhr_m"],
    "description": "Ka-52M pair carrying the long-range Izdeliye-305: the heaviest helicopter punch in the pack, "
                   "and the least forgiving position to hold.",
    "description_zh": "Ka-52M 双机挂产品-305 远程导弹：本包最重的直升机火力，也是最难守的阵地。",
})
ka52m.pop("description_pl", None)
k305 = json.loads(json.dumps(van_ac["loadouts"]["ka52_vikhr"]))
k305.update({
    "name": "4× Izdeliye-305",
    "weapon": "Izdeliye-305",
    "weapon_native": "Изделие-305",
    "description": "Four LMUR missiles per airframe, launched from beyond the reach of short-range SAM.",
    "description_zh": "每架四枚产品-305，在近程防空射程外发射。",
    "guided": True,
    "guidance": "LASER",
    "seeker": "laser",
    "per_aircraft": 4,
})
k305.pop("description_pl", None)
kvikh = json.loads(json.dumps(van_ac["loadouts"]["ka52_vikhr"]))
kvikh.update({"description_zh": "Vikhr 反坦克导弹阵列，密度换精度。"})
kvikh.pop("description_pl", None)
ac["loadouts"]["ka52m_305"] = k305
ac["loadouts"]["ka52m_vikhr_m"] = kvikh
ac["aircraft"]["ka_52m_305"] = ka52m

# pantsir_sm ← 原版 pantsir_s1 克隆（area_air_defence）
pantsir = json.loads(json.dumps(van_ac["area_air_defence"]["pantsir_s1"]))
pantsir.update({
    "name": "Pantsir-SM",
    "short": "PANTSIR-SM",
    "support_faction": "",
    "cost": 85,
    "desc": "Off-map short-range SAM\nRadar · 20 km · 24 missiles",
    "description": "Pantsir-SM battery behind Russian lines: the longer-ranged Pantsir variant, 20 km reach and "
                   "a 24-missile load. It punishes helicopters and low-level strike runs, and still cannot reach a "
                   "medium-altitude jet releasing glide bombs from stand-off.",
    "description_zh": "俄军后方的铠甲-SM 营：射程 20 公里、备弹 24 发，专治直升机与低空突入；"
                      "但够不到在中空防区外投弹的喷气机。",
    "range_km": 20.0,
    "ceiling_km": 12.0,
    "missiles": 24,
    "shots": 3,
    "reaction_s": 4,
    "salvo_s": 2,
    "missile_speed_ms": 1000,
})
pantsir.pop("description_pl", None)
ac.setdefault("area_air_defence", {})
ac["area_air_defence"]["pantsir_sm"] = pantsir

dump(PACK / "data" / "aircraft.json", ac)
print("aircraft.json: aircraft=%d loadouts=%d aad=%d" % (
    len(ac["aircraft"]), len(ac["loadouts"]), len(ac["area_air_defence"])))

# ---------- P1-2: 删除引擎不读的文件 ----------
for name in ("generated_overlay.json", "showcase_range.json"):
    p = PACK / "data" / name
    if p.exists():
        p.unlink()
        print("removed:", p.name)

# ---------- catalog: implemented_as 对齐 ----------
cat_path = PACK / "data" / "support_catalog.json"
cat = load(cat_path)
fix = {
    "su_34m_umpk": ("aircraft", "data/aircraft.json -> aircraft.su_34m_umpk"),
    "mi_28nm": ("aircraft", "data/aircraft.json -> aircraft.mi_28nm"),
    "ka_52m_305": ("aircraft", "data/aircraft.json -> aircraft.ka_52m_305"),
    "pantsir_sm": ("area_air_defence", "data/aircraft.json -> area_air_defence.pantsir_sm"),
    "ru_command_squad": ("infantry", "data/infantry.json -> infantry.RU_COMMAND_SQUAD"),
}
for it in cat["items"]:
    if it["unit_id"] in fix:
        it["implemented_as"], it["data_layer"] = fix[it["unit_id"]]
print("catalog: implemented_as updated for", sum(1 for it in cat["items"] if it["unit_id"] in fix))
dump(cat_path, cat)
print("done")
