#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 godot.log 导出单局战报（v3，按 2026-12-31 拍板修正）。

相对 v2 的修正：
  * 空袭战果回溯绑定：`Su-35SM 打击：投射 N 件武器，摧毁 M 个目标`
    向前绑定紧邻的 M 条 `[GameManager] Enemy destroyed: X`；
  * 补抓直升机任务行（`攻击直升机：Mi-28NM Night Hunter…`、`Mi-28NM 攻击：1× 9M120 ATAKA；摧毁 N 个目标`）；
  * 补抓无人机损失（`MK310_30 击落 1 架无人机 — 仍有 1 架在飞`）；
  * 清洗非末敏/非航空弹药的破片值（`被 Krasnopol-M2 破片击中（8 mm）` 之类），
    单独统计为“其他破片”，不进入末敏/航空穿深直方图；
  * `[MISSION] - 目标X captured by NATO/OPFOR!` 标注：OPFOR=玩家方（俄军）、NATO=敌方，
    这是英文标语的阵营反转，战报里按“玩家夺得/敌方夺得”记录。

用法：
    python export_battle_log.py <godot.log> [--out DIR]
"""
from __future__ import annotations

import argparse
import csv
import re
from collections import Counter
from pathlib import Path

ZW = '\u200b'
NOISE = ('[UAV] animation', '[UAV] arrival', '[Heartbeat]', '[THERMAL]',
         'AP reset to', 'FINISHED', 'EVASION]', 'CompressedTexture2D',
         'RenderingServer', 'RIDs of type', 'finalize')

RU_UNITS = ('T-90M', 'T-80BVM', 'T-72B3', 'T-72B', 'BMP-3', 'BMP-2M', 'BTR-82A',
            '2K22M1 Tunguska-M1', 'T-15', 'Kurganets', 'BMD-4M', 'Sprut')
NATO_UNITS = ('Fennek', 'Vilkas', 'Dingo', 'M113', 'Leopard', 'JLTV', 'Unknown APC',
              'Borsuk', 'Puma', 'Bradley', 'U 5023', 'Abrams', 'K2', 'Twardy')
RU_SQUADS = ('VDV Squad', 'Vympel Sniper Pair', 'GRU Recon Squad', 'Mayak Command Group')
NATO_SQUADS = ('KASP Fire Team', 'LLF Sniper Team', 'LLF Javelin Team', 'LLF Mech. Squad', 'Squad', 'Fire Team')

VEH_DESTROYED = re.compile(r'^\[(?P<name>[^\]]+)\] DESTROYED!')
GM_DESTROYED = re.compile(r'\[GameManager\] Enemy destroyed: (?P<name>.+)$')
SQUAD_LOST = re.compile(r'(?P<name>[\w\.\- ]+?(?:Squad|Team|Pair|Group))\s*被消灭')
UAV_KILL = re.compile(r'摧毁 (?P<name>[\w\.\-\(\) ]+(?:UCAV|UAV|Drone))')
UAV_SHOT = re.compile(r'击落 (?P<n>\d+) 架无人机')
TURN_RE = re.compile(r'=== 回合 (\d+) - (俄联邦|北约|RUS FED|NATO) ===')
SUPPORT_ORDER = re.compile(r'(?:RUS FED )?(?:火力任务：|近距离空中支援：|制空：|SEAD：|攻击直升机：)')
SUPPORT = SUPPORT_ORDER  # 兼容旧引用
AIR_STRIKE = re.compile(r'(?P<ac>[A-Za-z0-9\-]+) 打击：投射 (?P<n>\d+) 件武器，摧毁 (?P<m>\d+) 个目标')
HELI_ATTACK = re.compile(r'(?P<ac>Mi-28NM|Ka-52M) 攻击：(?P<w>\d+)× (?P<weapon>[^；;]+)[；;]摧毁 (?P<m>\d+) 个目标')
OBJ_CAP = re.compile(r'\[MISSION\] - 目标(?P<obj>[\w\u4e00-\u9fa5]+) captured by (?P<who>NATO|OPFOR)!')
FRAG = re.compile(r'[（(]\s*(\d+(?:\.\d+)?)\s*mm\s*[）)]')


def side_of(name: str, kind: str) -> str:
    n = name
    if kind == 'vehicle':
        if any(k in n for k in RU_UNITS):
            return 'player'
        if any(k in n for k in NATO_UNITS):
            return 'enemy'
        return 'unknown'
    if kind == 'squad':
        if any(k in n for k in RU_SQUADS):
            return 'player'
        if any(k in n for k in NATO_SQUADS):
            return 'enemy'
        return 'unknown'
    if kind == 'uav':
        return 'player' if 'Orlan' in n or 'ISR Quadrotor' in n else 'enemy'
    return 'unknown'


def classify(lines: list[str], idx: int) -> str:
    """双向 bounded 归因：先看后 6 行（Godot 滞后打印），再看前 15 行。"""
    def probe(seq):
        for s in seq:
            if '9M55K1' in s:
                return '末敏弹 9M55K1'
            if 'RBK-500' in s or '炸弹破片' in s:
                return 'RBK-500 SPBE-D（未绑定任务）'
            if any(w in s for w in ('3BM60', '3UBR', 'RPG-', 'DM73', 'SPIKE', 'Mk258', 'M919')):
                return '直瞄火力'
        return ''

    nxt = [l.replace(ZW, '') for l in lines[idx + 1: idx + 7]]
    got = probe([l for l in nxt if 'DESTROYED' not in l and 'Enemy destroyed' not in l])
    if got:
        return got
    prv = [l.replace(ZW, '') for l in lines[max(0, idx - 15): idx][::-1]]
    got = probe([l for l in prv if 'DESTROYED' not in l and 'Enemy destroyed' not in l])
    return got or '其他/未归因'


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('log')
    ap.add_argument('--out', default='')
    args = ap.parse_args()

    log_path = Path(args.log)
    raw_lines = log_path.read_text(encoding='utf-8', errors='replace').splitlines()
    lines = [l.replace(ZW, '') for l in raw_lines]
    out = Path(args.out) if args.out else log_path.parent / 'battle_report'
    out.mkdir(parents=True, exist_ok=True)

    # `[GameManager] Enemy destroyed: X` 与 `[X] DESTROYED!` 是同一次击杀的两种打印，
    # 同名且行距 ≤12 视为重复；只保留 `[...] DESTROYED!` 那条，避免战果翻倍。
    gm_skip: set[int] = set()
    for i, s in enumerate(lines):
        mg = GM_DESTROYED.search(s.strip())
        if not mg:
            continue
        name = mg.group('name').strip()
        for j in range(max(0, i - 12), min(len(lines), i + 13)):
            md = VEH_DESTROYED.search(lines[j].strip())
            if md and md.group('name').strip() == name:
                gm_skip.add(i)
                break

    turn, side = 0, ''
    mission_name = ''
    events: list[dict] = []
    veh: list[dict] = []
    squads: list[dict] = []
    uavs: list[dict] = []
    supports: list[str] = []
    strikes: list[dict] = []        # 空中打击/直升机攻击任务摘要
    objectives: list[dict] = []     # [MISSION] 目标争夺
    spbe_hits: list[int] = []
    bomb_hits: list[int] = []
    other_frag: list[tuple[int, str]] = []

    for idx, text in enumerate(lines):
        s = text.strip()
        if not s:
            continue
        m = TURN_RE.search(s)
        if m:
            turn, side = int(m.group(1)), m.group(2).replace('RUS FED', '俄联邦').replace('NATO', '北约')
        if s.startswith('[Combat] === 任务：'):
            mission_name = s.split('任务：', 1)[1].strip(' =')
        if any(n in s for n in NOISE):
            continue

        mo = OBJ_CAP.search(s)
        if mo:
            # 原版 `mission_manager.gd:291-292`：player_faction_label="NATO"、enemy_faction_label="OPFOR"，
            # 而 `:1852` 直接打印内部阵营名 → 日志里 NATO=玩家（俄军）、OPFOR=敌方，属英文标语反转。
            who = 'player' if mo.group('who') == 'NATO' else 'enemy'
            objectives.append({'turn': turn, 'obj': mo.group('obj'), 'who': who, 'raw': s})
            events.append({'turn': turn, 'state': side, 'event': f'objective_{who}_captured', 'text': s})
            continue

        ms_strike = AIR_STRIKE.search(s)
        if ms_strike:
            strikes.append({'turn': turn, 'kind': 'air',
                            'ac': ms_strike.group('ac'),
                            'weapons': int(ms_strike.group('n')),
                            'kills': int(ms_strike.group('m')),
                            'idx': idx, 'text': s})
            events.append({'turn': turn, 'state': side, 'event': 'air_strike', 'text': s})
            continue

        mh = HELI_ATTACK.search(s)
        if mh:
            strikes.append({'turn': turn, 'kind': 'heli', 'ac': mh.group('ac'),
                            'weapons': int(mh.group('w')), 'weapon': mh.group('weapon').strip(),
                            'kills': int(mh.group('m')), 'idx': idx, 'text': s})
            events.append({'turn': turn, 'state': side, 'event': 'heli_attack', 'text': s})
            continue

        if SUPPORT_ORDER.search(s) and '选择' not in s and '取消' not in s and '敌方' not in s:
            supports.append(f'T{turn} {s}')

        pen = FRAG.search(s)
        if pen and '破片' in s:
            value = int(float(pen.group(1)))
            if '9M55K1' in s:
                spbe_hits.append(value)
            elif 'RBK-500' in s or '炸弹' in s:
                bomb_hits.append(value)
            else:
                other_frag.append((value, s))

        mv = VEH_DESTROYED.search(s)
        if not mv and idx not in gm_skip:
            mv = GM_DESTROYED.search(s)
        if mv:
            name = mv.group('name').strip()
            rec = {'turn': turn, 'side': side, 'unit': name, 'idx': idx,
                   'faction': side_of(name, 'vehicle'), 'how': classify(lines, idx)}
            veh.append(rec)
            events.append({'turn': turn, 'state': side,
                           'event': f"{rec['faction']}_vehicle_destroyed", 'text': s})
            continue
        msq = SQUAD_LOST.search(s)
        if msq:
            name = msq.group('name').strip()
            rec = {'turn': turn, 'side': side, 'unit': name,
                   'faction': side_of(name, 'squad'), 'how': classify(lines, idx)}
            squads.append(rec)
            events.append({'turn': turn, 'state': side, 'event': f"{rec['faction']}_squad_lost",
                           'text': s})
            continue
        mu = UAV_KILL.search(s)
        if mu:
            name = mu.group('name').strip()
            uavs.append({'turn': turn, 'unit': name, 'faction': 'player', 'cause': 'weapon'})
            events.append({'turn': turn, 'state': side, 'event': 'player_uav_lost', 'text': s})
            continue
        mu2 = UAV_SHOT.search(s)
        if mu2:
            n = int(mu2.group('n'))
            for _ in range(n):
                uavs.append({'turn': turn, 'unit': '(未标名)', 'faction': 'player', 'cause': 'shot_down'})
            events.append({'turn': turn, 'state': side, 'event': 'player_uav_shot_down', 'text': s})
            continue

        events.append({'turn': turn, 'state': side, 'event': 'combat', 'text': s})

    # --- 空袭/直升机战果回溯绑定：取紧邻在此之前、尚未被其它任务认领的 M 条敌方车辆 ---
    bindings: list[dict] = []
    for st in sorted(strikes, key=lambda x: x['idx']):
        need = st['kills']
        if need <= 0:
            bindings.append({'turn': st['turn'], 'ac': st['ac'], 'weapons': st['weapons'],
                             'kills': 0, 'bound': 0})
            continue
        label = ('RBK-500 SPBE-D（%s 打击）' % st['ac']) if st['kind'] == 'air' else \
                ('直升机 %s（%s）' % (st['ac'], st.get('weapon', '')))
        picked = []
        for rec in reversed(veh):
            if rec['idx'] >= st['idx']:
                continue
            if rec['faction'] != 'enemy':
                continue
            if rec.get('claimed'):
                continue
            if rec['how'] not in ('其他/未归因', 'RBK-500 SPBE-D（未绑定任务）'):
                continue
            picked.append(rec)
            if len(picked) >= need:
                break
        for rec in picked:
            rec['how'] = label
            rec['claimed'] = True
        bindings.append({'turn': st['turn'], 'ac': st['ac'], 'weapons': st['weapons'],
                         'kills': st['kills'], 'bound': len(picked)})

    # --- 具名破片行二次归因：`<单位> 被 9M55K1 / RBK-500 破片击中（NN mm）` 直接绑定同名击杀 ---
    # Godot 有时把“破片命中（NN mm）”打在 DESTROYED 之后 10-12 行，超出 classify 的 +6 窗口；
    # 破片行本身带单位名，按名字绑定比猜行距可靠。
    FRAG_NAMED = re.compile(r'(?P<unit>.+?) 被 (?P<round>9M55K1|RBK-500[^ ]*) 破片击中')
    for idx, text in enumerate(lines):
        fn = FRAG_NAMED.search(text.strip())
        if not fn:
            continue
        unit = fn.group('unit').strip(' []')
        label = '末敏弹 9M55K1' if fn.group('round').startswith('9M55K1') else 'RBK-500 SPBE-D（未绑定任务）'
        best = None
        best_d = 99
        for rec in veh:
            if rec['faction'] != 'enemy' or rec.get('claimed'):
                continue
            ru = rec['unit']
            if not (ru in unit or unit in ru or ru.split(' ')[0] == unit.split(' ')[0]):
                continue
            d = idx - rec['idx']
            if -2 <= d <= 25 and d < best_d:
                best, best_d = rec, d
        if best is not None:
            best['how'] = label
            best['claimed'] = True

    with (out / '02_events.csv').open('w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['turn', 'state', 'event', 'text'])
        w.writeheader()
        w.writerows(events)

    def group(recs, faction):
        return [r for r in recs if r['faction'] == faction]

    en_veh, pl_veh = group(veh, 'enemy'), group(veh, 'player')
    en_sq, pl_sq = group(squads, 'enemy'), group(squads, 'player')
    pl_obj = sum(1 for o in objectives if o['who'] == 'player')
    en_obj = sum(1 for o in objectives if o['who'] == 'enemy')

    md = [
        f'# 战报：{mission_name or log_path.name}',
        '',
        f'- 日志：`{log_path}`（{len(lines)} 行）',
        f'- 事件行：{len(events)}；最后回合：{turn}',
        f'- 敌方被毁：**{len(en_veh)} 台车辆 + {len(en_sq)} 个步兵单位**；'
        f'我方损失：**{len(pl_veh)} 台车辆 + {len(pl_sq)} 个步兵单位 + {len(uavs)} 架无人机**',
        '',
        '## 目标争夺（`[MISSION]` 英文标语阵营反转）',
        '',
        '> 原版把玩家方内部命名为 `NATO`、敌方为 `OPFOR`（`mission_manager.gd:291-292`），'
        '所以日志 `captured by NATO` = **玩家方（俄军）夺得**，`captured by OPFOR` = **敌方夺得**。',
        '',
        f'- 玩家夺得 **{pl_obj}** 次；敌方夺得 **{en_obj}** 次',
    ]
    md += [f"- T{o['turn']:>2} {o['obj']} → {'玩家' if o['who'] == 'player' else '敌方'}" for o in objectives]
    md += ['', '## 空中支援任务', '', '| 回合 | 机型 | 投射 | 摧毁 | 回溯绑定 |', '|---|---|---|---|---|']
    if strikes:
        md += [f"| T{s['turn']} | {s['ac']} | {s['weapons']} | {s['kills']} | {s['bound']} |" for s in bindings]
    else:
        md.append('| — | 无 | — | — | — |')
    md += ['', '## 敌方损失', '']
    md += [f"- T{r['turn']:>2} {r['unit']}（{r['how']}）" for r in en_veh]
    md += [f"- T{r['turn']:>2} {r['unit']}（步兵）" for r in en_sq]
    md += ['', '## 我方损失', '']
    md += [f"- T{r['turn']:>2} {r['unit']}（{r['how']}）" for r in pl_veh]
    md += [f"- T{r['turn']:>2} {r['unit']}（步兵）" for r in pl_sq]
    md += [f"- T{r['turn']:>2} {r['unit']}（无人机，{r['cause']}）" for r in uavs]
    md += ['', '## 敌方车辆归因', '', '| 归因 | 台数 |', '|---|---|']
    for how, n in Counter(r['how'] for r in en_veh).most_common():
        md.append(f'| {how} | {n} |')
    md += ['', '## 场外支援任务', '']
    md += [f'- {x}' for x in supports] or ['- 无']
    (out / '01_summary.md').write_text('\n'.join(md) + '\n', encoding='utf-8')

    hist = Counter(spbe_hits + bomb_hits)
    ana = [
        '# 支援武器表现分析',
        '',
        f'- 9M55K1 破片命中 **{len(spbe_hits)}** 次：{spbe_hits}',
        f'- 航空炸弹破片命中 **{len(bomb_hits)}** 次：{bomb_hits}',
        f'- 空袭/直升机任务 **{len(strikes)}** 次，宣称摧毁 **{sum(s["kills"] for s in strikes)}** 个目标'
        f'（已回溯绑定 **{sum(b["bound"] for b in bindings)}** 条）',
        f'- 其他弹药破片（非末敏/非航空，已从直方图剔除）**{len(other_frag)}** 次：'
        + (', '.join(f'{v} mm' for v, _ in other_frag) if other_frag else '无'),
        f'- 场外支援任务 **{len(supports)}** 次',
        '',
        '## 穿深直方图（末敏 + 航空炸弹）',
        '',
    ]
    ana += [f'- {p} mm × {hist[p]}' for p in sorted(hist, reverse=True)] or ['- 无']
    (out / '03_analysis.md').write_text('\n'.join(ana) + '\n', encoding='utf-8')

    print(f'out={out}')
    print(f'events={len(events)} enemy_veh={len(en_veh)} player_veh={len(pl_veh)} '
          f'enemy_sq={len(en_sq)} player_sq={len(pl_sq)} uav_lost={len(uavs)} '
          f'supports={len(supports)} spbe={len(spbe_hits)} bomb={len(bomb_hits)} '
          f'strikes={len(strikes)} bound={sum(b["bound"] for b in bindings)} other_frag={len(other_frag)}')
    print('enemy_how=', dict(Counter(r['how'] for r in en_veh)))
    print('objectives=', f'player={pl_obj} enemy={en_obj}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
