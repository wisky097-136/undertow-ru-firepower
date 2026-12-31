#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 9 轮复审包：直升机可用性/反装甲挂载、Su-57 内置弹仓铁炸弹、红土地库存、中文词条 + 本局战斗数据。"""
import csv, hashlib, json, sys
from datetime import datetime
from pathlib import Path

﻿def _desktop() -> Path:
    r"""可见桌面：读注册表 User Shell Folders；本机桌面重定向到 OneDrive\Desktop。"""
    home = Path.home()
    try:
        import winreg
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
        ) as k:
            raw, _ = winreg.QueryValueEx(k, "Desktop")
            p = Path(str(raw).replace("%USERPROFILE%", str(home)))
            if p.is_dir():
                return p
    except Exception:
        pass
    od = home / "OneDrive" / "Desktop"
    if od.is_dir():
        return od
    return home / "Desktop"

import zipfile

ROOT = Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\firepower_v02_work")
PACK = ROOT / "modpack" / "undertow_ru_firepower"
DATA = PACK / "data"
DOCS = ROOT / "docs"
TS = datetime.now().strftime("%Y%m%d_%H%M")
OUT = ROOT / "out" / f"round9_review_{TS}"
BATTLE = DOCS / "battle_reports" / "20261230_2330"

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()

def numbered(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    return "\n".join(f"{i:5d}| {ln}" for i, ln in enumerate(lines, 1))

(OUT / "01_data").mkdir(parents=True, exist_ok=True)
(OUT / "02_tools").mkdir(parents=True, exist_ok=True)
(OUT / "03_battle").mkdir(parents=True, exist_ok=True)
(OUT / "04_docs").mkdir(parents=True, exist_ok=True)

for name in ("aircraft.json", "economy_override.json", "support_catalog.json", "artillery.json", "uavs.json", "encyclopedia.json"):
    src = DATA / name
    if src.exists():
        (OUT / "01_data" / f"{name}.numbered.txt").write_text(numbered(src), encoding="utf-8")
        (OUT / "01_data" / name).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

po = DOCS / "locale" / "zh_dlc.po"
if po.exists():
    (OUT / "01_data" / "zh_dlc.po").write_text(po.read_text(encoding="utf-8"), encoding="utf-8")

for name in ("verify_firepower_pack.py", "rebuild_po.py"):
    src = ROOT / "tools" / name
    if src.exists():
        raw = src.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
        (OUT / "02_tools" / name).write_bytes(raw)

for name in ("01_battle_ME_20261230_2330.md", "02_events.csv", "03_analysis.md"):
    src = BATTLE / name
    if src.exists():
        (OUT / "03_battle" / name).write_text(src.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")

for name in ("DECISIONS.md",):
    src = DOCS / name
    if src.exists():
        (OUT / "04_docs" / name).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

ac = json.loads((DATA / "aircraft.json").read_text(encoding="utf-8"))
heli = {k: {f: ac["aircraft"][k].get(f) for f in ("cost", "sorties", "turnaround_turns", "response_turns", "flight", "loadouts")} for k in ("mi_28nm", "ka_52m_305")}
su57 = {f: ac["aircraft"]["su57"].get(f) for f in ("cost", "sorties", "response_turns", "flight", "loadouts")}

rows = []
for p in sorted((OUT).rglob("*")):
    if p.is_file() and p.name != "05_file_hashes.csv":
        rows.append((p.relative_to(OUT).as_posix(), p.stat().st_size, sha(p)))
with (OUT / "05_file_hashes.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["path", "bytes", "sha256"]); w.writerows(rows)

readme = f"""# 火力包 v0.2 第 9 轮复审包（{TS}）

## 一、本轮改了什么（全部是数据，无脚本/代码改动）
1. 直升机可用性：`mi_28nm`、`ka_52m_305` 各 `sorties 2→3`、`turnaround 4→2`、`response 5→2`；费用 65→60 / 80→70。
   机队规模仍是 `flight 2`（一对），未改。
2. 新增纯反装甲挂载：`mi28nm_ataka16`（16× 9M120 Ataka，每架 8）、`ka52m_vikhr12`（12× 9K121 Vikhr，每架 12）；
   LMUR 维持每架 8 发（这是群友要的手感，已知超出现实挂载，标注在 description）。
3. Su-57：新增 `su57_ofab500`（8× OFAB-500，内置弹仓、无航炮）；并清空了苏-57 全部挂载里的 `gun` 组，隐身机不再有机炮。
4. 红土地/制导弹库存上调：Giatsint-K、Malva 各 16 发，Koalitsiya 12 发，KITOLOV 10 发，Tornado-S 9M544 8 发。
5. 中文词条 105 条（`zh_dlc.po`，含新挂载名/说明）。
6. `economy_override.json` 与 `support_catalog.json` 的 cost 已同步为 60 / 70。

## 二、请你重点做"像素级"筛查
- 载弹/弹药：`weapon_groups` 里 `ammo` 是否都存在于原版 `vehicles.json.ammunition`；`per_aircraft` 与 `count` 是否一致；`top_attack`/`seeker` 是否和弹种对得上。
- 直升机：`flight 2` + `sorties 3` + `turnaround 2` + `response 2` 在 `air_strike_model.gd` / `air_operations.gd` 里的实际行为（架次怎么扣、周转怎么算、响应回合怎么叠加 `response_time.unobserved/trained_observer`）。
- Su-57：无 `weapon_groups` 的固定翼挂载是否会走默认路径；`su57_ofab500` 的 `guided:false` + `cep_m:20` 是否被正确当成非制导。
- 中文：`description_zh` 与 `zh_dlc.po` 是否冲突/重复；`msgctxt` 是否被 `Localization` 正确匹配。
- 数值：8× LMUR 每架、16× Ataka 每架是否会把北约坦克打到"无法反制"（尤其 PT-91 的 VIRSS 烟雾只能挡激光，不挡 Ataka 的无线电指令）。

## 三、数据
- `01_data/*.numbered.txt`：带行号全文（`1234| 内容`）。
- `01_data/*.json` + `zh_dlc.po`：原始文件。
- `02_tools/verify_firepower_pack.py`：我方的机械自检（已通过）。
- `03_battle/`：一局真实战斗（ME 遭遇战，30 回合，VICTORY 38/10，红土地只命中 2 发——波兰 VIRSS 自动烟 10 次导致光斑丢失）的完整记录与 CSV。
- `05_file_hashes.csv`：逐文件 SHA256。

## 四、当前机器上的状态（供核对）
- `d2`：直升机 = {json.dumps(heli, ensure_ascii=False)}
- `su57`：{json.dumps(su57, ensure_ascii=False)}
- 自检：`tools/verify_firepower_pack.py` exit 0（26 目录 / 10 电池 / 6 飞机 / 17 挂载 / 29 立绘 / 105 词条）。
"""
(OUT / "00_READ_ME.md").write_text(readme, encoding="utf-8")

zip_path = _desktop() / f"火力包v0.2_第9轮复审包_{TS}.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(OUT).as_posix())
print("zip:", zip_path, zip_path.stat().st_size, "B")
print("sha256:", sha(zip_path))
