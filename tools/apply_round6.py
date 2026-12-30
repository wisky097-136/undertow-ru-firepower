#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round 6：Gemini 新增 4 处现实硬伤（联网核对后）的修正。

1. mi_28nm：`fcr` 从 Ka-52 的 FH01 Arbalet-52（mast:false）改为 N025 桅顶雷达（mast:true）。
   `sight` 保持 "goes451" 但加 `_sensor_note`：该字段是引擎枚举（unit_editor_schema.gd:307 只允许
   ""/"tads"/"goes451"），只决定观瞄外观，不代表机载型号；Mi-28NM 实机为 N025 + OPS-28M。
2. ru_2s40_floks：描述 "wheeled 8x8 chassis" → Ural-4320 6×6（8×8 BAZ-6910 是 2S43/2S44）；
   中文描述补底盘型号。
3. ru_iskander_m：caliber_mm 保留 300 并加 `_caliber_note` —— 9M723 实机 920 mm，
   但该值会经 ShellBurst.scale_for_caliber()/add_he_crater()/StructureDamage.for_shot() 放大
   爆炸贴图、弹坑与建筑伤害（clamp 上限 1.4），改真值会破坏平衡与视觉，故写 300 作引擎缩放妥协。
4. pantsir_sm：射程保留 20 km 并加 `_note` —— 这是 PvP 平衡上限，实机铠甲-SM 的 57E6M 约 30–40 km。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "modpack" / "undertow_ru_firepower" / "data"
changes = []


def load(n):
    return json.loads((D / n).read_text(encoding="utf-8"))


def save(n, o):
    (D / n).write_text(json.dumps(o, ensure_ascii=False, indent="\t") + "\n", encoding="utf-8")


ac = load("aircraft.json")
mi = ac["aircraft"]["mi_28nm"]
mi["fcr"] = {"name": "N025", "range_km": 10.0, "vehicles_only": True, "mast": True}
mi["_sensor_note"] = (
    "fcr = N025 桅顶雷达（mast: true）。sight 字段是引擎枚举（unit_editor_schema.gd:307 仅 "
    "''/'tads'/'goes451'），只决定观瞄外观，不代表实机型号；Mi-28NM 实机为 N025 + OPS-28M。")
changes.append("mi_28nm.fcr → N025(mast:true) + _sensor_note")

ps = ac["area_air_defence"]["pantsir_sm"]
ps["_note"] = ("射程 20 km 是 PvP 平衡上限（与原版 S1 档位对齐，配 jet_pk_scale 0.35）；"
               "实机铠甲-SM 的 57E6M 指标约 30–40 km，此处刻意压低以免中空目标无解。")
changes.append("pantsir_sm: 保留 20 km + _note 说明平衡上限")
save("aircraft.json", ac)

art = load("artillery.json")
fl = art["batteries"]["ru_2s40_floks"]
fl["description"] = fl["description"].replace(
    "on a wheeled 8x8 chassis",
    "on a Ural-4320 6x6 chassis")
fl["description_zh"] = ("120 毫米轮式迫榴炮营（Ural-4320 6×6 底盘），兼顾曲射压制与直瞄支援。"
                        "机动部署快，适合伴随机械化纵队提供近距火力。"
                        "局限：单发毁伤有限，持续射击后易暴露阵地，需防敌反炮兵还击。")
changes.append("ru_2s40_floks: 8x8 → Ural-4320 6x6（中英）")

isk = art["batteries"]["ru_iskander_m"]
isk["_caliber_note"] = ("9M723 实机弹径 920 mm；此处写 300 mm 是引擎缩放妥协：caliber_mm 会传入 "
                        "ShellBurst.scale_for_caliber()（clamp 上限 1.4）、add_he_crater() 与 "
                        "StructureDamage.for_shot()，写真值会让爆炸贴图/弹坑/建筑伤害失控。")
changes.append("ru_iskander_m: caliber_mm 保留 300 + _caliber_note")
save("artillery.json", art)

print(f"changes: {len(changes)}")
for c in changes:
    print(" -", c)
