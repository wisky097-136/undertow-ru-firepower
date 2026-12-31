#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""undertow_ru_firepower v0.2 自检：数据接线、价格、经济表、立绘、泄漏。

检查的是“引擎实际会读到什么”，不是文档口径：
- PvP/遭遇战支援列表由 data 记录驱动（battle_group_creator.gd:1031 _read_mod_battery_entries、
  :998 _air_support_entries），要求记录里有 cost / support_faction，且 batteries 由 _mod_pack 标记
  （ModContent.merge_overlay 自动打标，这里只校验字段齐全）。
- 战役路径价格来自 campaign.json 的 economy.artillery_costs/upkeep/min_phase（campaign_manager.gd:2487-2498），
  由 economy_override.json 在安装阶段合并。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOD_DIR = ROOT / "modpack" / "undertow_ru_firepower"
D = MOD_DIR / "data"
PORTRAITS = MOD_DIR / "assets" / "portraits"

errors = []
warnings = []

cat = json.loads((D / "support_catalog.json").read_text(encoding="utf-8"))
man = json.loads((D / "image_manifest.json").read_text(encoding="utf-8"))
art = json.loads((D / "artillery.json").read_text(encoding="utf-8"))
air = json.loads((D / "aircraft.json").read_text(encoding="utf-8"))
elite = json.loads((D / "elite_infantry_attachments.json").read_text(encoding="utf-8"))
econ = json.loads((D / "economy_override.json").read_text(encoding="utf-8"))

VANILLA_GAME_DATA = Path(
    r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\pck_extracted\src\data")
VANILLA_ROUNDS = set()
_vanilla_art = VANILLA_GAME_DATA / "artillery.json"
if _vanilla_art.is_file():
    VANILLA_ROUNDS = set(json.loads(_vanilla_art.read_text(encoding="utf-8")).get("rounds", {}))
else:
    warnings.append("vanilla artillery.json not found; ammo-id check degraded")

items = cat.get("items", [])
PENDING_PORTRAIT = set()  # 2026-12-30: su_35sm 立绘已由用户照片生成，无待补项

if len(items) != 26:
    errors.append(f"catalog: expected 26 items, got {len(items)}")
ids = [i["unit_id"] for i in items]
if len(ids) != len(set(ids)):
    errors.append("catalog: duplicate unit_id")
if int(cat.get("count", 0)) != len(items):
    errors.append(f"catalog: count field {cat.get('count')} != {len(items)}")

for i in items:
    uid = i["unit_id"]
    for key in ("cost_lp", "upkeep_lp", "min_phase", "tier", "category"):
        if key not in i:
            errors.append(f"{uid}: catalog missing {key}")
    if uid in PENDING_PORTRAIT:
        warnings.append(f"{uid}: portrait pending (user must supply a photo)")
    elif uid not in man.get("items", {}):
        errors.append(f"{uid}: missing image URL in image_manifest.json")

present = {p.stem for p in PORTRAITS.glob("*.png")}
for uid in man.get("items", {}):
    if uid not in present:
        errors.append(f"{uid}: manifest entry has no portrait PNG")

# ---- 炮兵营 ----
BATTERY_IDS = [b for b in art.get("batteries", {})]
for bid, b in art["batteries"].items():
    if not isinstance(b.get("cost"), int) or b["cost"] <= 0:
        errors.append(f"battery {bid}: missing positive cost (PvP list shows 50 LP default otherwise)")
    if b.get("support_faction") != "russia":
        errors.append(f"battery {bid}: support_faction must be 'russia' (empty/all tag = every faction can buy it)")
    if str(b.get("type","")).upper() == "MLRS":
        errors.append(f"battery {bid}: type MLRS has no icon case in _listed_symbol_id; use SPG or SP MORTAR")
    ammo = b.get("ammo", [])
    if not ammo:
        errors.append(f"battery {bid}: empty ammo table")
    for round_id in ammo:
        if round_id not in art.get("rounds", {}) and round_id not in VANILLA_ROUNDS:
            errors.append(f"battery {bid}: ammo {round_id} found in neither our rounds nor vanilla")
    if not isinstance(b.get("caliber_mm"), int):
        errors.append(f"battery {bid}: caliber_mm must be int")

tos = art["rounds"].get("TOS_THERMOBARIC", {})
if tos.get("fill") != "thermobaric":
    errors.append("TOS_THERMOBARIC: fill must be thermobaric")
if int(tos.get("dust_turns", 0)) <= 0:
    errors.append("TOS_THERMOBARIC: dust_turns must be > 0 (this is the only visual signature we have)")
if "look" in tos:
    errors.append("TOS_THERMOBARIC: 'look' is a dead hook field -- remove it (data-only decision)")
# ---- 飞机 ----
for aid, a in air["aircraft"].items():
    if not isinstance(a.get("cost"), int) or a["cost"] <= 0:
        errors.append(f"aircraft {aid}: missing positive cost")
    if a.get("support_faction") != "russia":
        errors.append(f"aircraft {aid}: support_faction must be a real tag 'russia' (empty = never offered by _ids_for_faction)")
    lo = a.get("loadouts", [])
    if not lo:
        errors.append(f"aircraft {aid}: no loadouts (invisible in support list)")
    for lid in lo:
        if lid not in air.get("loadouts", {}):
            errors.append(f"aircraft {aid}: loadout {lid} not defined")

# ---- 精锐步兵 ----
if len(elite.get("items", [])) != 3:
    errors.append(f"elite: expected 3 items, got {len(elite.get('items', []))}")
for e in elite.get("items", []):
    eid = e.get("data_id") or e.get("unit_id")
    if not eid:
        errors.append("elite: item without data_id/unit_id")
        continue
    if not (e.get("laser_designation") or {}).get("enabled"):
        errors.append(f"elite {eid}: laser_designation must be enabled")


# ---- 无人机（uavs.json）----
VAL = json.loads((D / "uavs.json").read_text(encoding="utf-8"))["uavs"]
if len(VAL) != 9:
    errors.append(f"uavs: expected 9 records, got {len(VAL)}")
FIXED_WING = {"supercam_s350", "orlan_30_dlc", "forpost_ru", "orion_ucav"}
for uid, rec in VAL.items():
    sup = rec.get("offmap_support")
    if not isinstance(sup, dict) or not sup:
        errors.append(f"uav {uid}: offmap_support required for the PvP drone list (battle_group_creator.gd:918)")
        continue
    if not isinstance(sup.get("cost"), int):
        errors.append(f"uav {uid}: offmap_support.cost missing")
    alloc = sup.get("enemy_allocation", {})
    if set(alloc) != {"low", "medium", "high"} or any(float(v) != 0.0 for v in alloc.values()):
        errors.append(f"uav {uid}: enemy_allocation must be all zeros (AI isolation, main.gd:5242)")
    sprite = str(rec.get("sprite_path", ""))
    if not sprite:
        errors.append(f"uav {uid}: sprite_path missing")
    if "fpv_drone" in sprite or "rotor" in sprite:
        errors.append(f"uav {uid}: quad-rotor sprite {sprite} not allowed")
    if uid in FIXED_WING:
        if rec.get("airframe") != "fixed_wing":
            errors.append(f"uav {uid}: airframe must be fixed_wing")
        if "/uav/" not in sprite:
            errors.append(f"uav {uid}: fixed-wing sprite expected under assets/sprites/uav/")

# ---- 精锐步兵数据（infantry.json，Gemini P0-1）----
INFANTRY_PATH = D / "infantry.json"
if not INFANTRY_PATH.exists():
    errors.append("infantry.json missing: RU_COMMAND_SQUAD cannot enter the game without it")
    INF = {}
else:
    INF = json.loads(INFANTRY_PATH.read_text(encoding="utf-8")).get("infantry", {})
    if len(INF) != 3:
        errors.append(f"infantry.json: expected 3 records, got {len(INF)}")
    for iid, rec in INF.items():
        if int(rec.get("laser_designator", 0)) <= 0:
            errors.append(f"infantry {iid}: laser_designator must be > 0")
        # designate_ap 是全局字段（artillery_manager.gd:2043 读 laser_designation.designate_ap），
        # 记录级同名键引擎不读；只做提示，不参与判定，避免假阳性。
        if "designate_ap" in rec and int(rec.get("designate_ap", 0)) <= 0:
            warnings.append(f"infantry {iid}: per-unit designate_ap is ignored by the engine "
                            f"(designate_ap is global, artillery_manager.gd:2043)")
        if not isinstance(rec.get("cost"), int) or rec["cost"] <= 0:
            errors.append(f"infantry {iid}: missing positive cost (PvP list default)")
    cmd = INF.get("RU_COMMAND_SQUAD", {})
    if not cmd:
        errors.append("infantry: RU_COMMAND_SQUAD missing")
    elif cmd.get("base_type") != "RU_RECON_SQUAD":
        errors.append("infantry RU_COMMAND_SQUAD: base_type must be RU_RECON_SQUAD "
                      "(squad_type_for_data_id walks base_type, infantry_squad.gd:696)")

# ---- 目录覆盖：26 项每一个都必须真的落在生效 JSON 里（Gemini P0-2）----
implemented = set(art.get("batteries", {})) | set(art.get("rounds", {}))
implemented |= set(air.get("aircraft", {})) | set(air.get("area_air_defence", {}))
implemented |= set(VAL)
implemented |= {k.lower() for k in INF} | {k.upper() for k in INF}
implemented |= {e.get("unit_id", "") for e in elite.get("items", [])}
for it in items:
    uid = it.get("data_id", it["unit_id"])
    if uid not in implemented and uid.upper() not in implemented:
        errors.append(f"catalog {it['unit_id']}: implemented_as={it.get('implemented_as')} but no matching data record "
                      "(either write the data or move it to Phase 2)")

# ---- 经济表一致性 ----
data_ids = (set(art["batteries"]) | set(air["aircraft"])
            | set(air.get("area_air_defence", {})) | set(VAL))
for table in ("artillery_costs", "artillery_upkeep", "artillery_min_phase"):
    missing = sorted(data_ids - set(econ.get(table, {})))
    if missing:
        errors.append(f"economy_override.{table}: missing ids {missing}")
for bid, b in art["batteries"].items():
    if econ["artillery_costs"].get(bid) != b.get("cost"):
        errors.append(f"economy_override.artillery_costs[{bid}] != battery cost {b.get('cost')}")
for aid, a in air["aircraft"].items():
    if econ["artillery_costs"].get(aid) != a.get("cost"):
        errors.append(f"economy_override.artillery_costs[{aid}] != aircraft cost {a.get('cost')}")
for sid, s in air.get("area_air_defence", {}).items():
    if econ["artillery_costs"].get(sid) != s.get("cost"):
        errors.append(f"economy_override.artillery_costs[{sid}] != air-defence cost {s.get('cost')}")

# ---- 目录 vs 生效数据的 LP 价格对账（Gemini round-2 阻断 1/2）----
# PvP reads the record's own cost field (batteries/aircraft/area_air_defence = "cost",
# uavs = offmap_support.cost), while the campaign story mode reads economy_override.
# support_catalog.cost_lp is the declared source of truth, so all three must agree.
for it in items:
    did = it.get("data_id", it["unit_id"])
    want = it.get("cost_lp")
    impl = it.get("implemented_as")
    got = None
    src = ""
    if did in art["batteries"]:
        got, src = art["batteries"][did].get("cost"), "artillery.json battery cost"
    elif did in air["aircraft"]:
        got, src = air["aircraft"][did].get("cost"), "aircraft.json aircraft cost"
    elif did in air.get("area_air_defence", {}):
        got, src = air["area_air_defence"][did].get("cost"), "aircraft.json aad cost"
    elif did in VAL:
        got, src = VAL[did].get("offmap_support", {}).get("cost"), "uavs.json offmap_support.cost"
    if got is not None and want is not None and got != want:
        errors.append(f"catalog {it['unit_id']}: cost_lp {want} != {src} {got}")
    if got is not None and want is not None and econ["artillery_costs"].get(did) != want:
        errors.append(f"catalog {it['unit_id']}: cost_lp {want} != economy_override.artillery_costs "
                      f"{econ['artillery_costs'].get(did)}")

# ---- 打包泄漏 ----
# ---- 本地化词表 vs 数据原文（Gemini round-2 阻断 3：msgid 必须逐字节等于数据串）----
PO_PATH = ROOT / "docs" / "locale" / "zh_dlc.po"
if not PO_PATH.is_file():
    errors.append("docs/locale/zh_dlc.po missing")
else:
    po_ids = []
    for line in PO_PATH.read_text(encoding="utf-8").splitlines():
        if line.startswith('msgid "'):
            po_ids.append(json.loads(line[len("msgid "):]))
    if len(po_ids) < 20:
        errors.append(f"zh_dlc.po: only {len(po_ids)} msgid(s), expected the full DLC vocabulary")
    ui_strings = set()
    for table in (art, air, elite, json.loads((D / "uavs.json").read_text(encoding="utf-8")),
                  json.loads((D / "infantry.json").read_text(encoding="utf-8")), cat):
        for key, val in table.items():
            recs = val if isinstance(val, list) else (list(val.values()) if isinstance(val, dict) else [])
            if key in ("items", "loadouts", "rounds", "batteries", "aircraft",
                       "area_air_defence", "uavs", "infantry") or isinstance(recs, list):
                for rec in recs:
                    if not isinstance(rec, dict):
                        continue
                    for k in ("name", "desc", "description", "description_en", "desc_short"):
                        v = rec.get(k)
                        if isinstance(v, str) and v.strip():
                            ui_strings.add(v)
    # These three are vanilla UI strings that the pack deliberately overrides
    # (battle_group_creator.gd:1060 card caption + core/main.gd:10737/10779 arrival logs).
    # They never appear inside our own JSON, so they are expected external keys.
    external_ok = {
        "Off-map drone team from a mod pack",
        "[color=#6699cc]Off-map drones launched: %d inbound, first on station turn %d[/color]",
        "[color=#6699cc]%s on station - TAB cycles to UAV control[/color]",
    }
    orphans = [m for m in po_ids if m and m not in ui_strings and m not in external_ok]
    for m in orphans:
        errors.append(f"zh_dlc.po msgid does not match any data string (translation will never show): {m[:70]!r}")

for bad in ("dev_tools", "rejected_overrides", ".bak_"):
    for p in MOD_DIR.rglob(f"*{bad}*"):
        errors.append(f"leak: {p.relative_to(ROOT)} must not ship")

# ---- 百科全书：key 必须等于数据 id，且 29 个随包单位一个都不能少（Gemini round-3 阻断）----
enc_path = MOD_DIR / "data" / "encyclopedia.json"
if not enc_path.exists():
    errors.append("data/encyclopedia.json missing")
else:
    enc = (json.loads(enc_path.read_text(encoding="utf-8")) or {}).get("entries", {})
    enc_valid = set(BATTERY_IDS) | set(air.get("aircraft", {})) | set(air.get("area_air_defence", {})) \
        | set(VAL) | set(INF)
    for key in enc:
        if key not in enc_valid:
            errors.append(f"encyclopedia key {key!r} is not a data id — the page will silently fall back to defaults")
    missing_enc = sorted(enc_valid - set(enc))
    if missing_enc:
        errors.append(f"encyclopedia misses {len(missing_enc)} units: {missing_enc}")
    for key, ent in enc.items():
        photo = (ent or {}).get("photo") or {}
        rel = str(photo.get("file", "")).split("portraits/")[-1]
        if rel and not (MOD_DIR / "assets" / "portraits" / rel).exists():
            errors.append(f"encyclopedia {key}: portrait file missing ({rel})")
        if not str((ent or {}).get("description_zh") or "").strip():
            errors.append(f"encyclopedia {key}: description_zh is empty")
        if not ent.get("id"):
            errors.append(f"encyclopedia {key}: entry.id missing")

# ---- 编组 overlay（data/formations.json）：只允许 DLC 自己的 id，平台必须在册 ----
fp = MOD_DIR / "data" / "formations.json"
if not fp.exists():
    errors.append("data/formations.json missing — RU_COMMAND_SQUAD cannot appear in the PvP battle group list")
else:
    pkgs = (json.loads(fp.read_text(encoding="utf-8")) or {}).get("packages", [])
    if len(pkgs) != 2:
        errors.append(f"formations.json: expected 2 DLC packages, got {len(pkgs)}")
    seen_ids = set()
    for pkg in pkgs:
        pid = str(pkg.get("id", ""))
        if not pid.startswith("ru_firepower_"):
            errors.append(f"formations.json: package id {pid!r} must be DLC-owned (ru_firepower_*)")
        if pid in seen_ids:
            errors.append(f"formations.json: duplicate package id {pid!r}")
        seen_ids.add(pid)
        if str(pkg.get("faction", "")) != "russia":
            errors.append(f"formations.json {pid}: faction must be 'russia'")
        for plat in list(pkg.get("platforms", [])) + list(pkg.get("composition", [])):
            if str(plat).upper() not in INF and str(plat) not in INF:
                errors.append(f"formations.json {pid}: platform {plat!r} has no infantry.json record")
    all_plats = {str(p).upper() for pkg in pkgs for p in pkg.get("platforms", [])}
    if "RU_COMMAND_SQUAD" not in all_plats:
        errors.append("formations.json: RU_COMMAND_SQUAD must be reachable from a DLC package")

# ---- 靶场想定：是它唯一能让 mod 地图进游戏的入口（TRAINING RANGE 是写死的教程场景）----
scen_path = MOD_DIR / "scenarios" / "firepower_test_range.scenario.json"
range_map_path = MOD_DIR / "maps" / "ru_firepower_range.json"
if not scen_path.is_file():
    errors.append("scenarios/firepower_test_range.scenario.json missing — the range map would have no entry in game")
elif not range_map_path.is_file():
    errors.append("maps/ru_firepower_range.json missing — the range scenario would point at nothing")
else:
    scen = json.loads(scen_path.read_text(encoding="utf-8"))
    range_map = json.loads(range_map_path.read_text(encoding="utf-8"))
    gw = int(range_map["grid"]["width"])
    gh = int(range_map["grid"]["height"])
    if scen.get("format") != "steel_wolverines_scenario" or int(scen.get("version", 0)) != 1:
        errors.append("range scenario: format/version must be steel_wolverines_scenario v1")
    bc = scen.get("battle_config") or {}
    expected_map = "user://mods/undertow_ru_firepower/maps/ru_firepower_range.json"
    if bc.get("map_file") != expected_map:
        errors.append(f"range scenario: map_file must be {expected_map!r}, got {bc.get('map_file')!r}")
    if bc.get("player_side") not in ("russia",) or bc.get("enemy_side") not in ("nato",):
        errors.append("range scenario: player_side must be russia and enemy_side nato")
    support = [str(s) for s in bc.get("artillery_support") or []]
    for sid in support:
        if sid not in BATTERY_IDS:
            errors.append(f"range scenario: artillery_support {sid!r} has no battery record")
    if not support:
        errors.append("range scenario: artillery_support is empty")

    def in_grid(hex_pair) -> bool:
        try:
            x, y = int(hex_pair[0]), int(hex_pair[1])
        except (TypeError, IndexError, ValueError):
            return False
        return 0 <= x < gw and 0 <= y < gh

    objectives = scen.get("objectives") or []
    if not objectives:
        errors.append("range scenario: no objectives — mission would fall back to random ones")
    for index, obj in enumerate(objectives):
        if not in_grid((obj or {}).get("hex")):
            errors.append(f"range scenario: objective {index + 1} is off the {gw}x{gh} map")

    placements = scen.get("placements") or []
    for index, pl in enumerate(placements):
        if not in_grid((pl or {}).get("hex")):
            errors.append(f"range scenario: placement {index + 1} is off the {gw}x{gh} map")
        if str((pl or {}).get("side")) not in ("player", "enemy"):
            errors.append(f"range scenario: placement {index + 1} has no valid side")

    # 己方武力必须和摆放对得上（strategy: 多摆的会被跳过，少摆的会空投）
    player_units = {("vehicle", str(t).upper()) for t in bc.get("platoon_tanks") or [] if str(t)}
    player_units |= {("infantry", str(s.get("passenger", "")).upper())
                     for s in bc.get("additional_slots") or [] if str(s.get("passenger", ""))}
    player_placed = {(str(p["unit"]["kind"]), str(p["unit"]["type"]).upper())
                     for p in placements if p.get("side") == "player"}
    for kind, type_id in sorted(player_units - player_placed):
        errors.append(f"range scenario: player force unit {type_id} ({kind}) has no placement")
    for kind, type_id in sorted(player_placed - player_units):
        errors.append(f"range scenario: player placement {type_id} ({kind}) is not in the force")

    enemy_roster = bc.get("enemy_force_roster") or []
    enemy_expected = {}
    for row in enemy_roster:
        kind = str(row.get("kind", "vehicle"))
        type_id = str(row.get("infantry_id") if kind == "infantry" else row.get("vehicle_id")).upper()
        enemy_expected[(kind, type_id)] = enemy_expected.get((kind, type_id), 0) + max(1, int(row.get("count", 1)))
    enemy_placed = {}
    for pl in placements:
        if pl.get("side") != "enemy":
            continue
        key = (str(pl["unit"]["kind"]), str(pl["unit"]["type"]).upper())
        enemy_placed[key] = enemy_placed.get(key, 0) + 1
    if enemy_placed != enemy_expected:
        errors.append(f"range scenario: enemy placements {enemy_placed} do not match roster {enemy_expected}")

# ---- 末端敏感弹药（SPBE-D）：只允许 ring 的 6 个有效键，步兵零伤 ----
ART = json.loads((MOD_DIR / "data" / "artillery.json").read_text(encoding="utf-8")) or {}
RING_KEYS_OK = {"vehicle_hit", "infantry_hit", "fragment_penetration",
                "vehicle_damage", "infantry_damage", "hit_location"}
RING_KEYS_DEAD = {"vehicle_penetration", "roof_hit", "suppression"}


def check_sensor_fuzed(rings, where):
    if len(rings) != 5:
        errors.append(f"{where}: expected 5 blast rings, got {len(rings)}")
    for i, r in enumerate(rings):
        dead = sorted(set(r) & RING_KEYS_DEAD)
        if dead:
            errors.append(f"{where} ring{i}: dead keys read by nothing: {dead}")
        unknown = sorted(set(r) - RING_KEYS_OK)
        if unknown:
            errors.append(f"{where} ring{i}: unknown ring keys: {unknown}")
        if str(r.get("hit_location", "")) != "hull_roof":
            errors.append(f"{where} ring{i}: hit_location must be hull_roof")
        if float(r.get("infantry_hit", 0.0)) != 0.0 or int(r.get("infantry_damage", 0)) != 0:
            errors.append(f"{where} ring{i}: sensor-fuzed EFP must not hurt infantry")
        if int(r.get("fragment_penetration", 0)) < 60:
            errors.append(f"{where} ring{i}: EFP penetration below 60 mm RHA-equivalent")


spbe = ART.get("rounds", {}).get("9M55K1_SPBE")
if not spbe:
    errors.append("artillery.json: missing sensor-fuzed round 9M55K1_SPBE")
else:
    if int(spbe.get("submunitions_per_shell", 0)) != 5:
        errors.append("9M55K1_SPBE: submunitions_per_shell must be 5")
    if int(spbe.get("submunition_spread_cep_m", 0)) <= 0:
        errors.append("9M55K1_SPBE: submunition_spread_cep_m required (cluster impacts need a footprint)")
    if int(spbe.get("suppression", 0)) != 0:
        errors.append("9M55K1_SPBE: suppression must be 0 (EFP has no blast wave)")
    # 引擎对子弹药弹种不读 guidance（只有 LASER / GPS 两处分流）；原版 SMART/BONUS 写 SENSOR_FUZED。
    # 复审拍板：与航空末敏弹 su35sm_rbk500_spbe 的 UNGUIDED 对齐，避免"死枚举"歧义。
    if str(spbe.get("guidance", "")) != "UNGUIDED":
        errors.append("9M55K1_SPBE: guidance must be UNGUIDED (air SPBE loadout uses UNGUIDED)")
    if int(spbe.get("blast_radius_hexes", 0)) != 4:
        errors.append("9M55K1_SPBE: blast_radius_hexes must be 4")
    check_sensor_fuzed(spbe.get("blast_rings") or [], "9M55K1_SPBE")
    if int((ART.get("batteries", {}).get("ru_tornado_s", {}).get("ammo", {}) or {}).get("9M55K1_SPBE", 0)) != 18:
        errors.append("ru_tornado_s: stock of 9M55K1_SPBE must be 18")

spbe_air = (air.get("loadouts") or {}).get("su35sm_rbk500_spbe")
if not spbe_air:
    errors.append("aircraft.json: missing loadout su35sm_rbk500_spbe")
else:
    if "su35sm_rbk500_spbe" not in ((air.get("aircraft") or {}).get("su35sm", {}).get("loadouts") or []):
        errors.append("su35sm.loadouts: su35sm_rbk500_spbe not offered")
    if int(spbe_air.get("per_aircraft", 0)) != 8:
        errors.append("su35sm_rbk500_spbe: per_aircraft must be 8 (A1)")
    if bool(spbe_air.get("guided", True)):
        errors.append("su35sm_rbk500_spbe: cluster bombs are unguided")
    check_sensor_fuzed(spbe_air.get("blast_rings") or [], "su35sm_rbk500_spbe")

# ---- spbe-air 引擎核查（I_spbe_engine.md）追加的硬约束 ----
if spbe:
    # 直击路径读 round 级 vehicle_penetration / vehicle_damage，缺省 35 会把 EFP 打成挠痒。
    if int(spbe.get("vehicle_penetration", 0)) < 70:
        errors.append("9M55K1_SPBE: round needs vehicle_penetration >= 70 for the direct-hit path")
    if int(spbe.get("vehicle_damage", 0)) < 50:
        errors.append("9M55K1_SPBE: round needs vehicle_damage >= 50 for the direct-hit path")
    if "blast_as" in spbe:
        errors.append("9M55K1_SPBE: blast_as is not read by any code path")
if spbe_air:
    for dead in ("blast_radius_hexes", "seeker"):
        if dead in spbe_air:
            errors.append(f"su35sm_rbk500_spbe: {dead} is not read for air loadouts")

# 航弹挂载必须自带 blast_rings：航空结算复用 _apply_damage_mission，ring 为空 = 零毁伤。
BOMB_TOKENS = ("OFAB", "FAB", "KAB", "RBK")
for lid, ldata in (air.get("loadouts") or {}).items():
    label = f"{lid} {ldata.get('name', '')} {ldata.get('weapon', '')}".upper()
    if any(tok in label for tok in BOMB_TOKENS) and not (ldata.get("blast_rings") or []):
        errors.append(f"loadout {lid}: bomb loadout without blast_rings would deal zero damage")
    if str(ldata.get("guidance", "")).upper() == "UNGUIDED" and not (ldata.get("blast_rings") or []):
        errors.append(f"loadout {lid}: unguided loadout without blast_rings would deal zero damage")

enc = json.loads((MOD_DIR / "data" / "encyclopedia.json").read_text(encoding="utf-8")) or {}
for uid in ("ru_tornado_s", "su35sm"):
    blurb = json.dumps(enc.get("entries", {}).get(uid, {}), ensure_ascii=False)
    if "SPBE" not in blurb:
        errors.append(f"encyclopedia {uid}: does not mention the SPBE-D munition")
for it in items:
    if it.get("unit_id") in ("ru_tornado_s", "su_35sm"):
        if "SPBE" not in json.dumps(it, ensure_ascii=False):
            errors.append(f"support_catalog {it['unit_id']}: munition note does not mention SPBE-D")

# ---- mod.json：每个登记模块的路径都要真存在 ----
mod_json = json.loads((MOD_DIR / "mod.json").read_text(encoding="utf-8")) or {}
for name, rel in (mod_json.get("modules") or {}).items():
    if not (MOD_DIR / str(rel)).exists():
        errors.append(f"mod.json module {name!r} points at a missing file: {rel}")

print(f"catalog items : {len(items)} (tiers={ {t: sum(1 for i in items if i['tier']==t) for t in ('low','mid','high')} })")
print(f"batteries     : {len(BATTERY_IDS)}  aircraft: {len(air['aircraft'])}  loadouts: {len(air['loadouts'])}")
print(f"portraits     : {len(present)} PNG / {len(man.get('items', {}))} manifest")
print(f"economy keys  : {len(econ.get('artillery_costs', {}))}")
for w in warnings:
    print("WARN:", w)
if errors:
    print("ERRORS:")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print("OK: firepower pack self-check passed")
