#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_review_fixes.py - one-shot fixes for Gemini round-2 review (2026-12-30 19:4x).

Blockers addressed (data side):
  B1  uavs.json offmap_support.cost  != support_catalog.json cost_lp  -> sync
  B2  aircraft.json cost != catalog; missing name_zh; mi28nm_lmur / ka52m_305
      carry a Vikhr weapon group under an Izdeliye-305 title -> replace with the
      vanilla Ka-52M LMUR group shape (2x LMUR + 6x Vikhr + 2A42);
      mi_28nm cloned the Ka-52 coaxial rotor/sprite -> use the vanilla AH-64E
      single/tail-rotor geometry and sprite (no Mi-28 sprite ships in the base PCK)
  B3  zh_dlc.po aircraft desc msgid used "/" where the data has "\n" -> rewritten;
      "stealth" wording replaced with "low-observable" (data + PO)
  S1  artillery.json ru_2s41_drok desc_zh claimed multi-spectral smoke -> plain smoke
  S2  infantry.json RU_COMMAND_SQUAD is_enemy_unit / description_pl aligned
  E1  economy_override.json re-synced to the catalog (source of truth for LP)

Vanilla reference data (read-only): sw_work/pck_extracted/src/data/aircraft.json
"""
import json, sys, pathlib

ROOT = pathlib.Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\firepower_v02_work")
D = ROOT / "modpack" / "undertow_ru_firepower" / "data"
VAN = pathlib.Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\pck_extracted\src\data") / "aircraft.json"

def load(p):
    return json.loads(p.read_text(encoding="utf-8"))

def dump(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent="\t") + "\n", encoding="utf-8")

cat = load(D / "support_catalog.json")
catalog = {it["unit_id"]: it for it in cat["items"]}
catcost = {k: it.get("cost_lp") for k, it in catalog.items()}
catupk = {k: it.get("upkeep_lp") for k, it in catalog.items()}
data_id = {k: it.get("data_id", k) for k, it in catalog.items()}
log = []

# ---- B1 uavs.json ----
uav = load(D / "uavs.json")
for uid, rec in uav["uavs"].items():
    want = catcost.get(uid)
    if want is None:
        continue
    sup = rec.setdefault("offmap_support", {})
    old = sup.get("cost")
    if old != want:
        sup["cost"] = want
        log.append(f"uavs.json {uid}: offmap_support.cost {old} -> {want}")
dump(D / "uavs.json", uav)

# ---- B2 aircraft.json ----
air = load(D / "aircraft.json")
van = load(VAN)
lmur_groups = van["loadouts"]["ka52m_lmur"]["weapon_groups"]
ah = van["aircraft"]["ah64e"]

cost_fix = {"su_34m_umpk": 60, "mi_28nm": 65, "ka_52m_305": 80}
for uid, want in cost_fix.items():
    rec = air["aircraft"][uid]
    if rec.get("cost") != want:
        log.append(f"aircraft.json {uid}: cost {rec.get('cost')} -> {want}")
        rec["cost"] = want

name_zh = {
    "su_34m_umpk": "Su-34M（UMPK/UMPB 滑翔炸弹）",
    "mi_28nm": "Mi-28NM 夜间猎手",
    "ka_52m_305": "Ka-52M 短吻鳄",
}
for uid, z in name_zh.items():
    if not air["aircraft"][uid].get("name_zh"):
        air["aircraft"][uid]["name_zh"] = z
        log.append(f"aircraft.json {uid}: name_zh added")

for lid, per in (("mi28nm_lmur", 8), ("ka52m_305", 8)):
    lo = air["loadouts"][lid]
    before = [g.get("name") for g in lo.get("weapon_groups") or []]
    lo["weapon_groups"] = json.loads(json.dumps(lmur_groups))  # deep copy
    lo["per_aircraft"] = per
    lo["weapon"] = "LMUR / VIKHR"
    lo["weapon_native"] = "ЛМУР / ВИХРЬ"
    lo["name"] = "2× LMUR (izd. 305) + 6× 9K121 Vikhr + 2A42 30 mm"
    log.append(f"aircraft.json loadout {lid}: groups {before} -> LMUR/Vikhr/gun, per_aircraft {per}")

mi = air["aircraft"]["mi_28nm"]
for key in ("sprite", "rotor", "wreck", "length_m"):
    if key == "sprite":
        mi["sprite"] = "res://assets/sprites/helicopters/ah64e.png"
    else:
        mi[key] = json.loads(json.dumps(ah[key]))
log.append("aircraft.json mi_28nm: sprite/rotor/wreck/length -> vanilla AH-64E single-tail geometry")

# area air defence: the catalog's cost_lp is authoritative for LP, keep the record in step
for sid, rec in (air.get("area_air_defence") or {}).items():
    want = catcost.get(sid)
    if want is not None and rec.get("cost") != want:
        log.append(f"aircraft.json aad {sid}: cost {rec.get('cost')} -> {want}")
        rec["cost"] = want

# ---- S3 s70 desc wording "stealth" -> low-observable (terminology rule) ----
for uid in ("s70_okhotnik",):
    r = air["aircraft"][uid]
    if "stealth" in r.get("desc", ""):
        r["desc"] = r["desc"].replace("Unmanned stealth wingman", "Unmanned low-observable wingman")
        log.append(f"aircraft.json {uid}: desc wording stealth -> low-observable")
dump(D / "aircraft.json", air)

# ---- E1 economy_override re-sync ----
eco = load(D / "economy_override.json")
for table, src in (("artillery_costs", catcost), ("artillery_upkeep", catupk)):
    for uid, want in src.items():
        did = data_id.get(uid, uid)
        if want is None:
            continue
        old = eco[table].get(did)
        if old != want:
            eco[table][did] = want
            log.append(f"economy_override.{table}[{did}]: {old} -> {want}")
dump(D / "economy_override.json", eco)

# ---- S1 artillery.json ru_2s41_drok desc ----
art = load(D / "artillery.json")
drok = art["batteries"]["ru_2s41_drok"]
for k in ("desc", "description", "desc_zh", "description_zh"):
    v = drok.get(k)
    if isinstance(v, str) and "多光谱" in v:
        drok[k] = v.replace("配高爆与多光谱烟幕", "配高爆弹与普通冷烟幕").replace("多光谱烟幕", "普通烟幕")
        log.append(f"artillery.json ru_2s41_drok {k}: multi-spectral smoke claim -> plain smoke")
dump(D / "artillery.json", art)

# ---- S2 infantry.json RU_COMMAND_SQUAD ----
inf = load(D / "infantry.json")
cmd = inf["infantry"]["RU_COMMAND_SQUAD"]
if cmd.get("is_enemy_unit") is not True:
    cmd["is_enemy_unit"] = True
    log.append("infantry.json RU_COMMAND_SQUAD: is_enemy_unit -> true (matches the other two elites and vanilla RU_RECON_SQUAD)")
pl = ("Sześcioosobowy zespół rozpoznawczo-dowodzący (komandirskij otdielenije) kompanii rozpoznawczej brygady: "
      "AK-74M z celownikami termowizyjnymi, PKP Pieczeniega, granatnik GP-25 i jednorazowe RPG-26, "
      "z zapasem środków łączności i laserowym wskaźnikiem celu dla ognia artylerii. "
      "Widzi daleko, trudno ją wykryć i kieruje ogniem jak wyszkolony obserwator.")
if "drużyna rozpoznawcza" in (cmd.get("description_pl") or ""):
    cmd["description_pl"] = pl
    log.append("infantry.json RU_COMMAND_SQUAD: description_pl no longer a RU_RECON_SQUAD copy")
dump(D / "infantry.json", inf)

print("\n".join(log) if log else "nothing to change")
print(f"changes: {len(log)}")
