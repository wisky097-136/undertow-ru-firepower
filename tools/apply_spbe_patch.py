#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_spbe_patch.py — 末端敏感弹药（SPBE-D）数据补丁，幂等。

原版引擎事实（gen_src 反编译树，0.8.6.2）：
  * 炮兵弹种 ring 真正被读取的键只有 6 个：
      vehicle_hit / infantry_hit / fragment_penetration / vehicle_damage /
      infantry_damage / hit_location
    —— artillery_manager._accumulate_blast():1340-1365 用 vehicle_hit|infantry_hit
       掷命中；_apply_vehicle_impact():1403-1420 用 fragment_penetration 作穿深、
       vehicle_damage 作 damage_override、hit_location 决定命中部位；
       _apply_artillery_hits_to_target():1372-1389 用 infantry_damage 打步兵。
  * `suppression` 只在 round 顶层被读取（_apply_artillery_suppression():1479）；
    ring 里的 suppression / vehicle_penetration / roof_hit 对本弹种无效。
  * `_is_submunition_round()` = submunitions_per_shell > 0 → 视觉按 DPICM 走
    (_round_look():1105)，_generate_impacts():1085-1102 按
    submunition_spread_cep_m 为每发子弹生成额外落点。
  * 航空挂载：air_operations._apply_weapon_passes():917-976 把 loadout 的
    blast_rings 原样塞进同一个 _apply_damage_mission → 与炮兵 ring 语义完全一致。
  * guidance 值 "SENSOR_FUZED"/"SMART" 没有任何硬编码分支
    （laser_guidance.gd:4 只是常量），弹道按无制导飞行。
"""
import json
import sys
from pathlib import Path

PACK = Path(__file__).resolve().parents[1] / "modpack" / "undertow_ru_firepower"
DATA = PACK / "data"

# ---------------------------------------------------------------- 火炮弹种


def ring(vhit, frag, dmg):
    return {
        "vehicle_hit": vhit,
        "fragment_penetration": frag,
        "vehicle_damage": dmg,
        "infantry_hit": 0.0,
        "infantry_damage": 0,
        "hit_location": "hull_roof",
    }


ROUND = {
    "id": "9M55K1_SPBE",
    "code": "9M55K1",
    "name": "9M55K1 cluster rocket (SPBE-D)",
    "short": "9M55K1",
    "name_zh": "9M55K1 集束火箭弹（SPBE-D）",
    "guidance": "SENSOR_FUZED",
    "blast_as": "SMART",
    "blast_rings": [
        ring(0.30, 78, 62),
        ring(0.16, 76, 62),
        ring(0.06, 72, 50),
        ring(0.02, 68, 38),
        ring(0.0, 64, 30),
    ],
    "submunitions_per_shell": 5,
    "submunition_spread_cep_m": 140,
    "shells_per_gun": 1,
    "suppression": 0,
    "anti_armour": True,
    "ammo_code": "SPBE",
    "signature": 1.15,
    "_note": (
        "300 mm Tornado-S rocket carrying five SPBE-D sensor-fuzed submunitions: "
        "each submunition scans for a hot vehicle under its parachute and fires an "
        "EFP straight down into the roof. Modelled as a submunition round whose "
        "rings only touch vehicles (hull_roof) and do almost nothing to infantry. "
        "Laid down like an unguided rocket: the submunitions search the impact "
        "footprint, they do not track a vehicle that has left it."
    ),
    "description_zh": (
        "300 毫米集束末敏火箭弹：每发携带 5 枚 SPBE-D 末端敏感子弹，伞降扫描热源后向车顶"
        "垂直起爆成型装药。只对装甲目标有效，对散兵几乎无伤；按无制导方式覆盖落区，"
        "不能跟踪已驶离落区的车辆。"
    ),
}

BATTERY_AMMO = {"9M55K1_SPBE": 18}

# ---------------------------------------------------------------- 航空挂载

AIR_LOADOUT = {
    "id": "su35sm_rbk500_spbe",
    "name": "4× RBK-500 SPBE-D cluster bombs",
    "name_zh": "4× RBK-500 SPBE-D 集束末敏炸弹",
    "role": "cas",
    "guidance": "UNGUIDED / CLUSTER",
    "guided": False,
    "seeker": "",
    "per_aircraft": 4,
    "cep_m": 25,
    "attack_radius_hexes": 4,
    "vehicle_penetration": 78,
    "vehicle_damage": 62,
    "suppression": 0,
    "blast_radius_hexes": 4,
    "blast_rings": [
        ring(0.24, 78, 62),
        ring(0.12, 76, 62),
        ring(0.05, 72, 50),
        ring(0.02, 68, 38),
        ring(0.0, 64, 30),
    ],
    "description": (
        "Four RBK-500 dispensers, each releasing fifteen SPBE-D sensor-fuzed "
        "submunitions over the target area: the submunitions hunt for vehicle "
        "roofs on their own and punch an EFP into the top armour. Almost nothing "
        "against infantry, and the footprint lands where it was released."
    ),
    "description_zh": (
        "4 具 RBK-500 集束弹箱，每具抛撒 15 枚 SPBE-D 末端敏感子弹，子弹自行搜索车顶并"
        "向下打出成型装药弹丸。对步兵几乎无伤，落区固定、不追踪移动单位。"
    ),
}

AIR_LOADOUT_ADD = ("su35sm", AIR_LOADOUT["id"])


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    art_path = DATA / "artillery.json"
    art = load(art_path)
    art["rounds"][ROUND["id"]] = ROUND
    bat = art["batteries"]["ru_tornado_s"]
    for k, v in BATTERY_AMMO.items():
        bat["ammo"][k] = v
    save(art_path, art)
    print(f"artillery.json: rounds+1, ru_tornado_s.ammo={bat['ammo']}")

    air_path = DATA / "aircraft.json"
    air = load(air_path)
    air["loadouts"][AIR_LOADOUT["id"]] = AIR_LOADOUT
    lst = air["aircraft"]["su35sm"]["loadouts"]
    if AIR_LOADOUT["id"] not in lst:
        lst.append(AIR_LOADOUT["id"])
    save(air_path, air)
    print(f"aircraft.json: loadouts={len(air['loadouts'])}, su35sm.loadouts={lst}")

    # 百科
    enc_path = DATA / "encyclopedia.json"
    enc = load(enc_path)
    e = enc["entries"]
    t = e["ru_tornado_s"]
    t["description"] += (
        " Its Tornado-S upgrade also fires the 9M55K1 cluster rocket, whose five "
        "SPBE-D submunitions search the impact area for armour on their own and "
        "drive an EFP into the vehicle roof."
    )
    t["description_zh"] += "龙卷风-S 升级后还可发射 9M55K1 集束末敏火箭弹：5 枚 SPBE-D 子弹自行搜索落区装甲目标，向车顶打击成型装药。"
    s = e["su35sm"]
    s["description"] += (
        " The SPBE-D loadout adds four RBK-500 dispensers: sixty sensor-fuzed "
        "submunitions that hunt vehicle roofs on their own."
    )
    s["description_zh"] += "另可挂 4 具 RBK-500 SPBE-D 集束弹箱，共 60 枚末端敏感子弹自行搜索车顶。"
    save(enc_path, enc)
    print("encyclopedia.json: ru_tornado_s / su35sm updated")

    # 目录说明
    cat_path = DATA / "support_catalog.json"
    cat = load(cat_path)
    for it in cat["items"]:
        if it.get("unit_id") == "ru_tornado_s":
            it["munition_guidance_note"] = (
                "9M544 卫星修正（锁坐标）+ 9M55K1 SPBE-D 末敏集束（5 枚子弹/发）"
            )
            it["desc_short"] += " Also fires 9M55K1 SPBE-D sensor-fuzed cluster rockets."
            it["desc_short_zh"] += "可发射 9M55K1 SPBE-D 末敏集束火箭弹。"
        if it.get("unit_id") == "su_35sm":
            it["munition_guidance_note"] = (
                "R-77-1/R-73 制空 + KAB-500L 激光制导 + OFAB-500 无制导 + "
                "Kh-31P 反辐射 + RBK-500 SPBE-D 末敏集束"
            )
            it["desc_short"] += " SPBE-D cluster-bomb loadout available."
            it["desc_short_zh"] += "可挂 RBK-500 SPBE-D 末敏集束炸弹。"
    save(cat_path, cat)
    print("support_catalog.json: notes updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
