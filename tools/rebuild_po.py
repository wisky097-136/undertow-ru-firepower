#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rebuild_po.py - regenerate docs/locale/zh_dlc.po from the pack data (exact msgids).

Why: the hand-built PO had drifted from the JSON - old long UAV blurbs, " / " instead
of "\\n" in three aircraft `desc` strings, and a few Chinese lines that still used the
word "隐身" (the pack's terminology rule is "低可探测"). A PO whose msgid is not
byte-identical to the data string never matches, so the line silently stays English.

Rule: every entry is produced FROM the data, so msgid == the exact string the engine
looks up. Chinese comes from the sibling `*_zh` field when the data has one; `desc`
has no _zh sibling, so the six aircraft captions are supplied explicitly below.
"""
import json, pathlib

ROOT = pathlib.Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\firepower_v02_work")
DATA = ROOT / "modpack" / "undertow_ru_firepower" / "data"
PO = ROOT / "docs" / "locale" / "zh_dlc.po"

DESC_ZH = {
    "Russian Air Force · flight of two\nPick the loadout: CAP, CAS or SEAD":
        "俄罗斯空天军 · 双机编队\n可选挂载：制空、近距空中支援或防空压制",
    "Low-observable flight · two aircraft\nPick the loadout: CAP, strike or SEAD":
        "低可探测编队 · 双机\n可选挂载：制空、精确打击或防空压制",
    "Unmanned low-observable wingman · pair\nCAP or strike; cannot designate targets":
        "无人低可探测僚机 · 双机编队\n可执行制空或对地打击，无法提供激光引导",
    "Russian strike aircraft · flight of 2\nPick the loadout: CAS or SEAD":
        "俄罗斯打击航空兵 · 双机\n可选挂载：近距空中支援或防空压制",
    "Russian attack helicopters · pair\nHold a battle position for several turns":
        "俄罗斯攻击直升机 · 双机\n需在阵位上停留数回合",
    "Russian attack helicopters · Ka-52M (all-LMUR) · pair\nLMUR beyond line of sight; hold a battle position for several turns":
        "俄罗斯攻击直升机 · Ka-52M（全 LMUR） · 双机\n可超视距发射 LMUR；需在阵位上停留数回合",
}

LOADOUT_ZH = {
    "6× R-77M": "6× R-77M（中距空空导弹）",
    "6× R-73": "6× R-73（近距格斗弹）",
    "4× Kh-38ME": "4× Kh-38ME（空地导弹）",
    "4× R-77-1": "4× R-77-1（中距空空导弹）",
    "2× KAB-500L": "2× KAB-500L（激光制导炸弹）",
    "4× OFAB-500": "4× OFAB-500（常规炸弹）",
    "2× Kh-31P": "2× Kh-31P（反辐射导弹）",
    "4× R-77M": "4× R-77M（中距空空导弹）",
    "4× KAB-500Kr": "4× KAB-500Kr（电视制导炸弹）",
    "2× Kh-58UShK": "2× Kh-58UShK（反辐射导弹）",
    "2× FAB-500 UMPK": "2× FAB-500 UMPK（滑翔制导炸弹）",
    "8× LMUR (izd. 305) + 2A42 30 mm": "8× LMUR（产品305）+ 2A42 30mm 机炮",
    "8× 9M120 Ataka + 2A42 30 mm": "8× 9M120 阿塔卡 + 2A42 30mm 机炮",
    "12× 9K121 Vikhr + 2A42 30 mm": "12× 9K121 旋风 + 2A42 30mm 机炮",
    "8× OFAB-500 (no cannon)": "8× OFAB-500（无航炮）",
}
UAV_ZH = {
    "Supercam S350 Recon UAV": "超级相机 S350 侦察无人机",
    "Orlan-30 Recon UAV (DLC)": "海雕-30 侦察无人机（DLC）",
    "Forpost-RU Recon/Strike UAV": "前哨-RU 侦察/打击无人机",
    "Orion (Inokhodets) UCAV": "猎户座（步行者）察打一体无人机",
    "Molniya-2 FPV": "闪电-2 FPV",
    "Kub-2E Loitering Munition": "立方体-2E 巡飞弹",
    "Lancet-3 (Izdeliye-52)": "柳叶刀-3（产品52）",
    "Italmas (Izdeliye-54)": "伊塔尔马斯（产品54）",
    "Izdeliye-53 Folding-Wing Lancet": "产品53 折叠翼柳叶刀",
}
COMMON_ZH = {
    "Off-map drone team from a mod pack":
        "非开局部署兵力：侦察型第 1 回合、打击及巡飞弹第 2 回合自己方底边飞入，到位后按 TAB 切换控制。",
    "[color=#6699cc]Off-map drones launched: %d inbound, first on station turn %d[/color]":
        "[color=#ffb000][b]━━ 场外无人机已出动：%d 架飞赴阵位，首架第 %d 回合自己方底边入场 ━━[/b][/color]",
    "[color=#6699cc]%s on station - TAB cycles to UAV control[/color]":
        "[color=#ffb000][b]━━ 无人机到位：%s 已进入阵位，按 TAB 切换控制 ━━[/b][/color]",
}

pairs = []          # (msgid, msgstr)
seen = set()

def add(en, zh, where):
    if not isinstance(en, str) or not en.strip():
        return
    if not isinstance(zh, str) or not zh.strip():
        return
    # terminology rule: the pack never calls a low-observable airframe 隐身/隐形
    zh = zh.replace("隐身", "低可探测").replace("隐形", "低可探测")
    if en in seen:
        return
    for old_en, old_zh in pairs:
        if old_zh == zh and old_en != en:
            return
    seen.add(en)
    pairs.append((en, zh))

def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))

def walk(table, pairs_key):
    data = load(table)
    for key in pairs_key:
        t = data.get(key) or {}
        recs = t if isinstance(t, list) else list(t.values())
        for rec in recs:
            add(rec.get("name"), rec.get("name_zh"), table)
            add(rec.get("description"), rec.get("description_zh"), table)
            add(rec.get("description_en"), rec.get("description_zh"), table)
            add(rec.get("desc_short"), rec.get("desc_short_zh"), table)
            d = rec.get("desc")
            if isinstance(d, str) and d in DESC_ZH:
                add(d, DESC_ZH[d], table + " desc")

walk("artillery.json", ("batteries", "rounds"))
walk("aircraft.json", ("aircraft", "area_air_defence", "loadouts"))
walk("uavs.json", ("uavs",))
walk("infantry.json", ("infantry",))
walk("elite_infantry_attachments.json", ("items",))
walk("support_catalog.json", ("items",))

def add_names():
    a = load("aircraft.json")
    for d in (a.get("loadouts") or {}).values():
        n = d.get("name")
        if n in LOADOUT_ZH:
            add(n, LOADOUT_ZH[n], "loadout")
    u = load("uavs.json")
    for d in (u.get("uavs") or {}).values():
        n = d.get("name")
        if n in UAV_ZH:
            add(n, UAV_ZH[n], "uav")


add_names()
for _en, _zh in COMMON_ZH.items():
    add(_en, _zh, "common")

HEADER_PARTS = [
    "Content-Type: text/plain; charset=UTF-8",
    "Content-Transfer-Encoding: 8bit",
    "Language: zh",
    "X-Language-Name: 中文",
    "Plural-Forms: nplurals=2; plural=(n != 1);",
]
header = 'msgid ""\n' + 'msgstr ""\n' + "".join('"' + s + '\\n"\n' for s in HEADER_PARTS)
body = []
for en, zh in pairs:
    body.append("msgid " + json.dumps(en, ensure_ascii=False) + "\n"
                + "msgstr " + json.dumps(zh, ensure_ascii=False))
with open(PO, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(header + "\n" + "\n\n".join(body) + "\n")
print(f"{PO} entries: {len(pairs)}  bytes: {PO.stat().st_size}")
unmatched = [d for d in DESC_ZH if d not in seen]
print("desc captions without translation:", unmatched)
def add_names():
    a = load("aircraft.json")
    for d in (a.get("loadouts") or {}).values():
        n = d.get("name")
        if n in LOADOUT_ZH:
            add(n, LOADOUT_ZH[n], "loadout")
    u = load("uavs.json")
    for d in (u.get("uavs") or {}).values():
        n = d.get("name")
        if n in UAV_ZH:
            add(n, UAV_ZH[n], "uav")


add_names()
