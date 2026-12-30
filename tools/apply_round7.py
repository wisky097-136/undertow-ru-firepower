# -*- coding: utf-8 -*-
"""Round 7 — Gemini 全量复审的必改项（数据侧）。

1) italmas_54.propulsion electric -> piston（与单位简介 / 百科"活塞动力"一致）
2) kub_2e / molniya_2 单位简介与穿深数据打架 -> 重写简介，保留物理数据
3) molniya_2 百科句"lacks the penetration required against modern MBT roofs" -> 与 320 mm 矛盾，改写
4) mi28nm_lmur / ka52m_305 的 description_zh 尾部重复句 -> 重写
5) support_catalog 里 s70_okhotnik / su_57 的 name_zh 去"隐身"字样
6) RU_COMMAND_SQUAD 英文 "FSB signals service" 与中文"旅指挥部"口径统一
7) elite_infantry_attachments 补 desc_short / desc_short_zh（COPY_MANIFEST 三队描述此前为空）
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "modpack" / "undertow_ru_firepower" / "data"
log = []


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def save(name, data):
    (DATA / name).write_text(
        json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )


# ---- 1/2/3 uavs -----------------------------------------------------------
uav = load("uavs.json")
u = uav["uavs"]

u["italmas_54"]["propulsion"] = "piston"
log.append("uavs italmas_54: propulsion electric -> piston")

u["kub_2e"]["description"] = (
    "Compact loitering munition against exposed infantry, crew-served weapons and "
    "thin-skinned trucks. Its shaped charge can crack hull roofs, but frontal "
    "composite arrays and reinforced bunkers shrug it off; the slow loiter exposes "
    "it to point defence."
)
u["kub_2e"]["description_zh"] = (
    "紧凑型巡飞弹，打击露头步兵、班组武器与轻型车辆。聚能战斗部可击穿车体顶甲，"
    "但对正面复合装甲与加固工事收效有限；巡航较慢，易遭近程防空拦击。"
)
log.append("uavs kub_2e: description rewritten (3 kg HEAT vs 'weak versus armor')")

u["molniya_2"]["description"] = (
    "Expendable FPV strike drone for soft targets and attrition. Its RPG-derived "
    "shaped charge can crack hull roofs; ERA and composite arrays blunt it, and the "
    "commercial-grade control link falls apart under jamming or rifle fire."
)
u["molniya_2"]["description_zh"] = (
    "一次性FPV自杀无人机，用于袭扰软目标与消耗战。RPG 系聚能战斗部可击穿车体顶甲，"
    "但反应装甲与复合装甲会削弱效果；商业级图传在干扰下易失联，也怕轻武器。"
)
log.append("uavs molniya_2: description rewritten (320 mm pen vs 'fails against roof')")
save("uavs.json", uav)

# ---- 3b encyclopedia ------------------------------------------------------
enc = load("encyclopedia.json")
entries = enc["entries"]
old = entries["molniya_2"]["description"]
entries["molniya_2"]["description"] = old.replace(
    "Its modest warhead lacks the penetration required against modern main battle "
    "tank roofs, and",
    "Its modest warhead can crack hull roofs, though ERA and composite arrays blunt "
    "it, and",
)
assert entries["molniya_2"]["description"] != old, "molniya_2 encyclopedia sentence not found"
log.append("encyclopedia molniya_2: roof-penetration clause aligned with 320 mm data")
save("encyclopedia.json", enc)

# ---- 4 aircraft -----------------------------------------------------------
air = load("aircraft.json")
NEW_ZH = (
    "每架携带两枚产品-305 LMUR 与六枚 9K121 Vikhr，外加 2A42 30 mm 机炮。"
    "305 是发射后不管的攻顶弹，射程 14 km；Vikhr 负责更近的目标。双机编队共四枚 305。"
)
for lid in ("mi28nm_lmur", "ka52m_305"):
    cur = air["loadouts"][lid].get("description_zh", "")
    if cur != NEW_ZH:
        air["loadouts"][lid]["description_zh"] = NEW_ZH
        log.append(f"aircraft {lid}: description_zh duplicated tail removed")
save("aircraft.json", air)

# ---- 5 catalog ------------------------------------------------------------
cat = load("support_catalog.json")
renames = {
    "s70_okhotnik": "S-70 猎人-B (低可探测无人作战飞机)",
    "su_57": "Su-57 (低可探测多用途)",
}
for it in cat["items"]:
    want = renames.get(it["unit_id"])
    if want and it.get("name_zh") != want:
        log.append(f"catalog {it['unit_id']}: name_zh '{it.get('name_zh')}' -> '{want}'")
        it["name_zh"] = want
save("support_catalog.json", cat)

# ---- 6 infantry -----------------------------------------------------------
inf = load("infantry.json")
rec = inf["infantry"]["RU_COMMAND_SQUAD"]
old = rec["description"]
rec["description"] = old.replace(
    "Six-man forward air controller and designator team from the FSB signals service:",
    "Six-man forward air controller and designator team from the brigade signals service:",
)
assert rec["description"] != old, "RU_COMMAND_SQUAD description not found"
log.append("infantry RU_COMMAND_SQUAD: EN 'FSB signals service' -> 'brigade signals service'")
save("infantry.json", inf)

# ---- 7 elite copy ---------------------------------------------------------
elite = load("elite_infantry_attachments.json")
COPY = {
    "ru_sniper_pair": (
        "Two-man sniper pair with thermal optics and a heavy anti-materiel rifle; "
        "hides in cover and kills crew-served weapons and officers.",
        "双人狙击组，配热像与反器材步枪；隐蔽接敌，专打班组武器与指挥官。",
    ),
    "ru_recon_squad": (
        "Four-man recon team with a laser designator for Krasnopol and Kitolov; "
        "finds the target and keeps the spot while the battery answers.",
        "四人侦察组，带激光指示器，为红土地/基托洛夫制导炮弹持续照射；发现目标后为炮兵保持引导。",
    ),
    "ru_command_squad": (
        "Six-man forward air controller and designator team from the brigade signals "
        "service; calls precision fires and survives by not being seen.",
        "旅指挥部直属六人目标指示组，负责呼叫精确火力；靠不被发现活下来。",
    ),
}
for it in elite["items"]:
    en, zh = COPY[it["unit_id"]]
    if it.get("desc_short") != en or it.get("desc_short_zh") != zh:
        it["desc_short"] = en
        it["desc_short_zh"] = zh
        log.append(f"elite {it['unit_id']}: desc_short/desc_short_zh added")
save("elite_infantry_attachments.json", elite)

print(f"changes: {len(log)}")
for line in log:
    print("  " + line)
