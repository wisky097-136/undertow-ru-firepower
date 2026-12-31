#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v0.3.0：按 Gemini 交接规格书执行 Bug 修复 + 全包调价（幂等）。

用法：
    python apply_v03.py [--check]

--check 只校验不落盘。改动覆盖：
  BUG-01/02/03/04/05/06/07 + POL-01（数据/文案），以及 26 项支援 + 3 支精锐步兵调价。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'modpack' / 'undertow_ru_firepower'
DATA = PACK / 'data'
TOOLS = ROOT / 'tools'
DOCS = ROOT / 'docs'

# unit_id -> (data_id, cost_lp, upkeep_lp, min_phase)
PRICES = {
    'molniya_2': ('molniya_2', 10, 1, 1),
    'supercam_s350': ('supercam_s350', 10, 1, 1),
    '2s41_drok': ('ru_2s41_drok', 15, 2, 1),
    'italmas_54': ('italmas_54', 18, 2, 1),
    'kub_2e': ('kub_2e', 20, 2, 1),
    'orlan_30_dlc': ('orlan_30_dlc', 20, 3, 1),
    '2s40_floks': ('ru_2s40_floks', 25, 3, 1),
    'lancet_3m': ('lancet_3m', 28, 3, 1),
    '2s42_lotos': ('ru_2s42_lotos', 32, 4, 1),
    'forpost_ru': ('forpost_ru', 35, 4, 1),
    '2s43_malva': ('ru_2s43_malva', 38, 4, 1),
    'tos_2_tosochka': ('ru_tos_2', 40, 5, 1),
    'izdeliye_53': ('izdeliye_53', 40, 4, 2),
    '2s44_giatsint_k': ('ru_2s44_giatsint_k', 45, 5, 1),
    'tos_3_drakon': ('ru_tos_3', 45, 5, 2),
    'orion_ucav': ('orion_ucav', 45, 5, 2),
    'su_34m_umpk': ('su_34m_umpk', 45, 6, 1),
    'mi_28nm': ('mi_28nm', 45, 7, 2),
    'pantsir_sm': ('pantsir_sm', 48, 7, 1),
    'ka_52m_305': ('ka_52m_305', 52, 8, 1),
    '2s35_koalitsiya': ('ru_2s35_koalitsiya', 55, 6, 2),
    'tornado_s': ('ru_tornado_s', 55, 7, 2),
    'su_35sm': ('su35sm', 60, 6, 1),
    's70_okhotnik': ('s70_okhotnik', 65, 6, 2),
    'iskander_m': ('ru_iskander_m', 75, 10, 3),
    'su_57': ('su57', 80, 10, 3),
}
ELITE = {'ru_sniper_pair': ('RU_SNIPER_PAIR', 18),
         'ru_recon_squad': ('RU_RECON_SQUAD', 22),
         'ru_command_squad': ('RU_COMMAND_SQUAD', 25)}

RBK_DESC = ('Four RBK-500 dispensers, each releasing fifteen SPBE-D sensor-fuzed submunitions over '
            'the target area: the submunitions hunt for vehicle roofs on their own and punch an EFP into '
            'the top armour. No direct damage or suppression against infantry; pair with HE or '
            'thermobaric fires. Footprint lands where released.')
RBK_DESC_ZH = ('4 具 RBK-500 集束弹箱，每具抛撒 15 枚 SPBE-D 末端敏感子弹，子弹自行搜索车顶并向下打出'
               '成型装药弹丸。对步兵无直接杀伤与压制，需配合 HE 或温压弹；落区固定、不追踪移动单位。')
TORNADO_SHORT = ('300mm guided MLRS battery with 9M544 HE and 9M55K1 SPBE-D anti-armour submunitions; '
                 'no direct infantry damage on SPBE-D, pair with HE or thermobaric.')
TORNADO_SHORT_ZH = ('300毫米制导火箭炮营，可配 9M544 高爆与 9M55K1 末敏反装甲弹；末敏弹对步兵无直接'
                    '杀伤与压制，需配合 HE 或温压弹。')


def load(p: Path) -> dict:
    return json.loads(p.read_text(encoding='utf-8'))


def dump(p: Path, obj: dict) -> None:
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def _replace_in(obj, old: str, new: str) -> bool:
    hit = False
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, str) and old in v:
                obj[k] = v.replace(old, new)
                hit = True
            elif isinstance(v, (dict, list)):
                hit = _replace_in(v, old, new) or hit
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            if isinstance(v, str) and old in v:
                obj[i] = v.replace(old, new)
                hit = True
            elif isinstance(v, (dict, list)):
                hit = _replace_in(v, old, new) or hit
    return hit

def main() -> int:
    check = '--check' in sys.argv
    changes: list[str] = []

    art = load(DATA / 'artillery.json')
    air = load(DATA / 'aircraft.json')
    uavs = load(DATA / 'uavs.json')
    cat = load(DATA / 'support_catalog.json')
    econ = load(DATA / 'economy_override.json')
    einf = load(DATA / 'elite_infantry_attachments.json')
    inf = load(DATA / 'infantry.json')
    enc = load(DATA / 'encyclopedia.json')
    mod = load(PACK / 'mod.json')

    # ---- BUG-01: 9M55K1_SPBE guidance ----
    spbe = art['rounds']['9M55K1_SPBE']
    # BUG-01 复议：SENSOR_FUZED 是引擎原生枚举（gen_src/src/combat/laser_guidance.gd:4），
    # 原版 SMART/BONUS 同样使用它，故保持 SENSOR_FUZED 不改。
    if spbe.get('guidance') != 'SENSOR_FUZED':
        spbe['guidance'] = 'SENSOR_FUZED'
        changes.append('BUG-01 9M55K1_SPBE guidance -> SENSOR_FUZED (vanilla enum)')
    note = ('SPBE-D 反装甲子弹药：对步兵无直接杀伤与压制，需配合 HE 或温压弹；'
            '母弹无制导，落区固定、不追踪移动单位。')
    if spbe.get('_note') != note:
        spbe['_note'] = note
        changes.append('POL-01 9M55K1_SPBE note')

    # ---- BUG-02: RBK loadout ----
    rbk = air['loadouts']['su35sm_rbk500_spbe']
    rbk.pop('id', None)
    rbk['weapon'] = 'RBK-500 SPBE-D'
    rbk['weapon_native'] = 'РБК-500 СПБЭ-Д'
    rbk['profile'] = 'low'
    rbk['vehicle_penetration'] = 88
    rbk['vehicle_damage'] = 80
    for ring in rbk['blast_rings']:
        ring.setdefault('infantry_hit', 0.0)
        ring.setdefault('infantry_damage', 0)
        ring['infantry_hit'] = 0.0
        ring['infantry_damage'] = 0
    rbk['description'] = RBK_DESC
    rbk['description_zh'] = RBK_DESC_ZH
    changes.append('BUG-02 su35sm_rbk500_spbe normalized')

    # ---- BUG-04: sorties wording ----
    for mid in ('mi_28nm', 'ka_52m_305'):
        a = air['aircraft'][mid]
        if 'three sorties' in a.get('description', ''):
            a['description'] = a['description'].replace('three sorties', 'two sorties')
            changes.append(f'BUG-04 {mid} description sorties')
        if a.get('_note', '').startswith('DLC: 3 sorties'):
            a['_note'] = a['_note'].replace('DLC: 3 sorties', 'DLC: 2 sorties', 1)
            changes.append(f'BUG-04 {mid} _note sorties')

    # ---- BUG-06: catalog tornado_s ----
    for item in cat['items']:
        if item.get('unit_id') == 'tornado_s':
            item['desc_short'] = TORNADO_SHORT
            item['desc_short_zh'] = TORNADO_SHORT_ZH
            changes.append('BUG-06 support_catalog tornado_s desc')

    # ---- BUG-03: elite recon wording (infantry.json 为六人组) ----
    for item in einf['items']:
        if item.get('unit_id') == 'ru_recon_squad':
            item['desc_short'] = ('Six-man recon team with a laser designator for Krasnopol and Kitolov; '
                                  'finds the target and keeps the spot while the battery answers.')
            item['desc_short_zh'] = ('六人侦察组，配激光指示器，为红土地/基托洛夫等激光制导弹提供照射；'
                                     '发现目标并保持光斑到火炮落地。')
            changes.append('BUG-03 elite recon wording')

    # ---- BUG-05 / BUG-06: encyclopedia ----
    for key, entry in enc['entries'].items():
        photo = entry.get('photo') or {}
        title = photo.get('title')
        if isinstance(title, str):
            new = re.sub(r'\s*[—–-]\s*reference photograph$', '', title)
            if new != title:
                photo['title'] = new
        if _replace_in(entry, '旋风-S', '龙卷风-S'):
            changes.append(f'BUG-06 encyclopedia {key}')
    enc_text = json.dumps(enc, ensure_ascii=False)
    if 'reference photograph' in enc_text:
        raise SystemExit('BUG-05 仍有 reference photograph')
    if '旋风-S' in enc_text:
        raise SystemExit('BUG-06 仍有 旋风-S')

    # ---- 调价：catalog / economy / data 记录锁步 ----
    by_uid = {x['unit_id']: x for x in cat['items']}
    total_cost = total_up = 0
    for uid, (did, cost, up, phase) in PRICES.items():
        item = by_uid[uid]
        item['cost_lp'], item['upkeep_lp'], item['min_phase'] = cost, up, phase
        total_cost += cost
        total_up += up
        econ['artillery_costs'][did] = cost
        econ['artillery_upkeep'][did] = up
        econ['artillery_min_phase'][did] = phase
        if did in art['batteries']:
            art['batteries'][did]['cost'] = cost
        elif did in air['aircraft']:
            air['aircraft'][did]['cost'] = cost
        elif did in air.get('area_air_defence', {}):
            air['area_air_defence'][did]['cost'] = cost
        elif did in uavs['uavs']:
            sup = uavs['uavs'][did].setdefault('offmap_support', {})
            sup['cost'] = cost
            sup['upkeep'] = up
        else:
            raise SystemExit(f'调价：数据文件里找不到 {did}')

    elite_total = 0
    for uid, (iid, cost) in ELITE.items():
        hit = [x for x in einf['items'] if x.get('unit_id') == uid][0]
        hit['cost_lp'] = cost
        inf['infantry'][iid]['cost'] = cost
        elite_total += cost

    mod['version'] = '0.3.0'

    print(f'catalog 26 项总价={total_cost} LP 总维护={total_up} LP；3 支精锐={elite_total} LP')
    if total_cost != 1046 or total_up != 126 or elite_total != 65:
        raise SystemExit('调价总额不符合规格书（应为 1046/126/65）')

    # ---- 断言（规格书 2.4 / 3.6）----
    assert spbe['guidance'] == 'SENSOR_FUZED'
    assert 'id' not in rbk and rbk['vehicle_penetration'] == 88
    assert rbk['vehicle_penetration'] == rbk['blast_rings'][0]['fragment_penetration'] == 88
    assert rbk['vehicle_damage'] == rbk['blast_rings'][0]['vehicle_damage'] == 80
    for ring in rbk['blast_rings']:
        assert ring['infantry_hit'] == 0.0 and ring['infantry_damage'] == 0
    for mid in ('mi_28nm', 'ka_52m_305'):
        assert 'three sorties' not in air['aircraft'][mid]['description'].lower()
    for key, r in art['rounds'].items():
        if isinstance(r, dict) and 'vehicle_penetration' in r:
            assert r['vehicle_penetration'] <= 110, key
    for uid, (did, cost, up, phase) in PRICES.items():
        assert by_uid[uid]['cost_lp'] == cost
        assert econ['artillery_costs'][did] == cost
        assert econ['artillery_upkeep'][did] == up
        assert econ['artillery_min_phase'][did] == phase

    if check:
        print('--check 通过，未写盘')
        return 0

    dump(DATA / 'artillery.json', art)
    dump(DATA / 'aircraft.json', air)
    dump(DATA / 'uavs.json', uavs)
    dump(DATA / 'support_catalog.json', cat)
    dump(DATA / 'economy_override.json', econ)
    dump(DATA / 'elite_infantry_attachments.json', einf)
    dump(DATA / 'infantry.json', inf)
    dump(DATA / 'encyclopedia.json', enc)
    dump(PACK / 'mod.json', mod)

    # ---- BUG-07: 去 BOM ----
    for name in ('apply_spbe_fix2.py', 'build_range_scenario.py'):
        p = TOOLS / name
        raw = p.read_bytes()
        if raw.startswith(b'\xef\xbb\xbf'):
            p.write_bytes(raw[3:])
            changes.append(f'BUG-07 BOM removed {name}')

    # ---- BUG-05 生成器模板 ----
    genp = TOOLS / 'gen_encyclopedia.py'
    gt = genp.read_text(encoding='utf-8')
    if 'reference photograph' in gt:
        genp.write_text(gt.replace(' — reference photograph', ''), encoding='utf-8')
        changes.append('BUG-05 gen_encyclopedia template')

    # ---- BUG-06 apply_spbe_patch.py 术语 ----
    ap = TOOLS / 'apply_spbe_patch.py'
    at = ap.read_text(encoding='utf-8')
    if '旋风-S' in at:
        ap.write_text(at.replace('旋风-S', '龙卷风-S'), encoding='utf-8')
        changes.append('BUG-06 apply_spbe_patch 术语')

    print('\n'.join(changes))
    print(f'OK: v0.3.0 数据补丁完成，共 {len(changes)} 处改动')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
