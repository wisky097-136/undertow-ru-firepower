#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第二轮末敏弹修正 -- 依据 spbe-air 引擎核查报告 (audit_vanilla_0862/I_spbe_engine.md)。

修正内容：
 1. round 9M55K1_SPBE 补 vehicle_penetration/vehicle_damage（否则直击走默认 35 穿深），删除无效键 blast_as。
 2. RBK-500 挂载：删掉无效的 blast_radius_hexes / seeker，guidance 改回枚举内 "UNGUIDED"，
    ring 按"一个 500 kg 布撒器覆盖大片面"重写，vehicle_penetration/damage 对齐 round 级。
 3. 补回三个无 ring 的航弹挂载（su35sm_ofab500 / su57_ofab500 / s70_kab500 / su35sm_kab500l）——
    航空结算走同一个 _apply_damage_mission，blast_rings 为空 = 零毁伤。
"""
import json
from pathlib import Path

PACK = Path(__file__).resolve().parents[1] / 'modpack' / 'undertow_ru_firepower'

def load(name):
    return json.loads((PACK / 'data' / name).read_text(encoding='utf-8'))

def save(name, obj):
    (PACK / 'data' / name).write_text(
        json.dumps(obj, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

def ring(vhit, frag, vdmg, ihit=0.0, idmg=0, roof=None, loc=None):
    r = {'vehicle_hit': vhit, 'fragment_penetration': frag, 'vehicle_damage': vdmg}
    if ihit or idmg:
        r['infantry_hit'] = ihit
        r['infantry_damage'] = idmg
    if roof is not None:
        r['roof_hit'] = roof
    if loc:
        r['hit_location'] = loc
    return r

def main():
    art = load('artillery.json')
    rnd = art['rounds']['9M55K1_SPBE']
    rnd.pop('blast_as', None)
    rnd['vehicle_penetration'] = 78
    rnd['vehicle_damage'] = 62
    save('artillery.json', art)

    air = load('aircraft.json')
    lo = air['loadouts']

    # --- RBK-500 SPBE-D：一个 500 kg 布撒器的面覆盖，不是单点 -------------------
    rbk = lo['su35sm_rbk500_spbe']
    for dead in ('blast_radius_hexes', 'seeker'):
        rbk.pop(dead, None)
    rbk['guidance'] = 'UNGUIDED'
    rbk['vehicle_penetration'] = 78
    rbk['vehicle_damage'] = 62
    rbk['suppression'] = 0
    rbk['per_aircraft'] = 4
    rbk['blast_rings'] = [
        ring(0.34, 88, 80, loc='hull_roof'),
        ring(0.20, 86, 76, loc='hull_roof'),
        ring(0.10, 80, 58, loc='hull_roof'),
        ring(0.04, 70, 38, loc='hull_roof'),
        ring(0.01, 62, 22, loc='hull_roof'),
    ]

    # --- 补回缺失的航弹 ring（原版 ofab250 / mk82 / gbu31 结构） -----------------
    he_frag = [ring(0.90, 45, 90, 1.0, 78, roof=0.03),
               ring(0.60, 15, 40, 0.85, 44),
               ring(0.30, 6, 20, 0.45, 16)]
    guided_frag = [ring(0.95, 70, 120, 1.0, 90, roof=0.03),
                   ring(0.70, 22, 55, 0.90, 55),
                   ring(0.40, 10, 25, 0.60, 25)]

    def set_rings(key, rings, vpen, vdmg, supp):
        d = lo[key]
        d['blast_rings'] = [dict(r) for r in rings]
        d['vehicle_penetration'] = vpen
        d['vehicle_damage'] = vdmg
        d['suppression'] = supp

    set_rings('su35sm_ofab500', he_frag, 120, 140, 55)
    set_rings('su57_ofab500', he_frag, 120, 140, 55)
    set_rings('s70_kab500', guided_frag, 170, 200, 60)
    set_rings('su35sm_kab500l', guided_frag, 170, 200, 60)
    lo['su35sm_ofab500']['guidance'] = 'UNGUIDED'

    save('aircraft.json', air)
    print('spbe fix2 applied:',
          'round pen', rnd['vehicle_penetration'], 'dmg', rnd['vehicle_damage'],
          '| rbk rings', len(rbk['blast_rings']),
          '| ringed bombs', sum(1 for k, v in lo.items() if v.get('blast_rings')))

if __name__ == '__main__':
    main()

