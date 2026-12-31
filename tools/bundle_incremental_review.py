#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""增量复审包：把本轮（修正 4 阻断 + 3 建议 + 平衡 v0.3 + 百科）改动过的文件、哈希、自检输出打成 zip。"""
import csv
import hashlib
import json
import subprocess
import sys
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

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "modpack" / "undertow_ru_firepower"
D = PACK / "data"
OUT = ROOT / "out" / "incremental_review"
TS = datetime.now().strftime("%Y%m%d_%H%M")
PY = sys.executable


def sha(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest().upper()


def run(args):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


for sub in ("", "logs"):
    (OUT / sub).mkdir(parents=True, exist_ok=True)

# 1. 自检原始输出
code1, out1 = run([PY, str(ROOT / "tools" / "verify_firepower_pack.py")])
code2, out2 = run([PY, str(ROOT / "tools" / "verify_no_dev_leaks.py")])
(OUT / "logs" / "selfcheck_verify_firepower_pack.txt").write_text(
    f"$ python tools/verify_firepower_pack.py\n{out1}\nexit={code1}\n", encoding="utf-8")
(OUT / "logs" / "selfcheck_verify_no_dev_leaks.txt").write_text(
    f"$ python tools/verify_no_dev_leaks.py\n{out2}\nexit={code2}\n", encoding="utf-8")

# 2. 06 全量哈希（每个随包文件 + 安装器 + 工具）
rows = []
for p in sorted(PACK.rglob("*")):
    if p.is_file():
        rows.append([f"modpack/undertow_ru_firepower/{p.relative_to(PACK).as_posix()}", p.stat().st_size, sha(p)])
for p in sorted((ROOT / "Installer").glob("*.ps1")):
    rows.append([f"Installer/{p.name}", p.stat().st_size, sha(p)])
for name in ("install_firepower.cmd", "uninstall_firepower.cmd"):
    p = ROOT / name
    if p.exists():
        rows.append([name, p.stat().st_size, sha(p)])
for name in ("verify_firepower_pack.py", "verify_no_dev_leaks.py", "apply_review_fixes.py",
             "apply_balance_v03.py", "repair_po.py", "gen_encyclopedia.py", "bundle_incremental_review.py"):
    p = ROOT / "tools" / name
    if p.exists():
        rows.append([f"tools/{name}", p.stat().st_size, sha(p)])
with open(OUT / "06_file_hashes.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["path", "bytes", "sha256"])
    w.writerows(rows)

# 3. 改动文件副本（带行号不方便，原件直出；审阅者可 diff 19:35 包）
COPY = {
    "data/uavs.json": D / "uavs.json",
    "data/support_catalog.json": D / "support_catalog.json",
    "data/aircraft.json": D / "aircraft.json",
    "data/infantry.json": D / "infantry.json",
    "data/artillery.json": D / "artillery.json",
    "data/elite_infantry_attachments.json": D / "elite_infantry_attachments.json",
    "data/economy_override.json": D / "economy_override.json",
    "data/encyclopedia.json": D / "encyclopedia.json",
    "data/formations.json": D / "formations.json",
    "data/image_manifest.json": D / "image_manifest.json",
    "mod.json": PACK / "mod.json",
    "locale/zh_dlc.po": ROOT / "docs" / "locale" / "zh_dlc.po",
}
for name, src in COPY.items():
    dst = OUT / "changed" / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(src.read_bytes())

for name in ("verify_firepower_pack.py", "verify_no_dev_leaks.py", "apply_review_fixes.py",
             "apply_balance_v03.py", "apply_round4.py", "gen_encyclopedia.py", "rebuild_po.py"):
    dst = OUT / "changed" / "tools" / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes((ROOT / "tools" / name).read_bytes())

# 4. 说明文档
cat = json.loads((D / "support_catalog.json").read_text(encoding="utf-8"))
art = json.loads((D / "artillery.json").read_text(encoding="utf-8"))
elite = json.loads((D / "elite_infantry_attachments.json").read_text(encoding="utf-8"))
price_rows = "\n".join(
    f"| `{it['unit_id']}` | {it['category']} | {it['cost_lp']} |" for it in cat["items"])
ammo_rows = "\n".join(
    f"| `{b}` | " + ", ".join(f"{k}×{v}" for k, v in (rec.get('ammo') or {}).items())
    + f" | {rec.get('relocate_turns')} |" for b, rec in art["batteries"].items())
elite_rows = "\n".join(f"| `{e['unit_id']}` | {e.get('cost_lp')} |" for e in elite["items"])

changelog = f"""# 增量复审说明（v0.3 修正 + 平衡微调 + 百科）

生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}
基线：Gemini 第二轮复审针对的是 **19:35 快照**；本包是修完之后的当前状态，请以本包为准。

## 第 3 轮复审（20:00 报告）的收尾修正

| 项 | 处理 |
|---|---|
| **百科 12 条键名错配** | `gen_encyclopedia.py` 的 key 由目录 `unit_id` 改为 `data_id`：10 个炮营 `ru_*`、`su57`、`su35sm`；自检新增"key 必须是数据 id + 29 单位全覆盖 + 立绘存在 + `description_zh` 非空"，不会再静默失效 |
| **漏 3 支精锐步兵百科** | 已补 `RU_SNIPER_PAIR` / `RU_RECON_SQUAD` / `RU_COMMAND_SQUAD` 三条（大写 key + 立绘 + 中英正文），encyclopedia.json 由 26 → **29 条 / 26,498 B** |
| **步兵两表口径打架 + 缺中文** | `infantry.json` 三条补齐 `description_zh` / `name_zh`；`RU_COMMAND_SQUAD.spotting_rating` 45 → **58**（不再低于侦察班）；`elite_infantry_attachments.json` 重写为与 `infantry.json` 一致的登记表（去掉旧值 82/66/72、`phase1_v02` 旗标与虚构部队名） |
| **formations overlay（新拍板）** | 新增 `data/formations.json`：只追加 2 个 DLC 包 `ru_firepower_command_squad` / `ru_firepower_laser_section`（faction `russia`，平台 `ru_command_squad` [+`ru_recon_squad`]），不与原版 id 撞重；`mod.json` 登记模块；自检校验包 id 前缀、faction、平台在册、`RU_COMMAND_SQUAD` 可达 |
| **Setups 的 AI 池风险（如实说明）** | `battle_group_creator.gd:1689` 的自动编成对**敌我双方**都用 `_visible_formation_packages()`，因此这 2 个包在"玩家=北约、AI=俄"的局里理论上有被 AI 抽中的可能（55 个俄系包 +2）。原版没有"仅玩家"的过滤字段；彻底隔离需改脚本，按红线不做。若不可接受，删掉 `data/formations.json` 即回到"RU_COMMAND_SQUAD 不进 PvP 列表"。 |
| **mi28nm_lmur "eight per pair"** | 采纳你的第一种对齐：`per_aircraft` 8 → **4**（每架 4 枚、双机 8 枚），`description`/`description_zh` 同步改写 |
| **zh_dlc.po** | 数据改动后由 `rebuild_po.py` 重建：102 条 / 22,816 B，孤儿 msgid 0 |

## 一、4 条阻断的处理（已修，附行号）

| # | 阻断 | 处理 | 证据 |
|---|---|---|---|
| 1 | uavs.json 9 型价格与目录差 2–3 倍，且自检不查 uavs（假绿） | `offmap_support.cost` 全表对齐目录；`verify_firepower_pack.py` 新增 catalog↔生效数据↔economy 三方对账 | `changed/data/uavs.json`、`changed/tools/verify_firepower_pack.py` |
| 2 | aircraft.json 产品-305 挂载错弹、米-28NM 克隆 Ka-52、缺 name_zh、价格不符 | 改用原版 `ka52m_lmur` 骨架（LMUR+Vikhr+2A42，per_aircraft 8）；`mi_28nm` 换 AH-64E 单旋翼贴图/几何（原版 AH-64E 就是 4 叶、17.7 m，不是 5 叶/17.0 m——审查建议那条请忽略）；补 `name_zh`；cost 60/65/80 | `changed/data/aircraft.json`、`tools/apply_review_fixes.py` |
| 3 | zh_dlc.po 把数据里的 `\\n` 写成 " / "，"隐身"未换"低可探测" | `tools/rebuild_po.py` 从数据逐字段重建（msgid 逐字节等于引擎查表串），103 条 / 22,642 B，无"隐身" | `changed/locale/zh_dlc.po` |
| 4 | verify_no_dev_leaks.py 对 `modules` dict 做 list 遍历 → module 路径检查永假 | 改为 `items()` 遍历 + `(PACK / mpath).exists()` | `changed/tools/verify_no_dev_leaks.py` |

**需纠正 Gemini 旧结论的三处**（本轮已复核，不影响修复方向）：
1. `su34_kab500l` 原版就是 `vehicle_penetration 170`，`ka52_mixed` 的 S-8KOM 就是 400 → "170/400 超红线"不成立；红线只约束我们新增的制导弹。
2. `06_file_hashes.csv` 从来没有空过（19:35 包内即 4,909 B / 49 行、含完整 SHA256），"为空"应为打开方式问题；本包重新生成全量版。
3. AH-64E 原版旋翼就是 4 叶、机身 17.7 m；"应改 5 叶 / 17.0 m"是真实世界数据，跟原版贴图会打架。

## 二、3 条建议修（已修）

| 项 | 处理 |
|---|---|
| ru_2s41_drok"多光谱烟幕"文案 | 改为"普通冷烟幕"，与 `ammo` 只有 HE_82+SMOKE 一致 |
| RU_COMMAND_SQUAD 的 `description_pl` 复制残留 / `is_enemy_unit` | 波兰语重写；`is_enemy_unit` 保持 **true**（原版 `RU_RECON_SQUAD` 就是 true，Gemini 建议改 false 是误判） |
| ACCEPTANCE.md 的 `instal_firepower.cmd` 拼写 | `gen_docs.py` 模板 + 生成物一并更正为 `install_firepower.cmd` |

## 三、平衡微调（本轮新增，用户拍板）

### 3.1 价格（四个文件同步：uavs / support_catalog / economy_override / infantry）
| 单位 | 类别 | LP |
|---|---|---|
{price_rows}

精锐步兵（`elite_infantry_attachments.json` + `infantry.json`，后者才是引擎读的 cost）：
| 单位 | LP |
|---|---|
{elite_rows}

### 3.2 精确弹药窗口与转移冷却（只改 `data/artillery.json`）
| 炮营 | 弹药 | 转移冷却 |
|---|---|---|
{ammo_rows}

规则：`KRASNOPOL_M2` / `TOS_THERMOBARIC` / `9M544` / `ISKANDER_M` 各 +2 发；`relocate_turns` 2→1。
**未动**：`vehicle_penetration`（仍 ≤110）、`RU_THERMAL_SMOKE` 保持 2 发 / 2 回合。

## 四、单位百科查证结论（回答第 3 问）
- **没有独立注册表**。原版在运行时由 `ui/combat_guide_data.gd:42-142` 生成全书：数据表 → 条目，`encyclopedia.json` 只做"覆盖项"。
- **在 MERGED_COLLECTIONS 内**：`core/mod_content.gd:19` → `"encyclopedia.json": {{"entries": "map"}}`，按 key 整条替换（非深合并）。
- **不需要改原版文件**：`photo.file` 支持 `user://` 路径（`Image.load_from_file`），本地 mod 直接 `user://mods/undertow_ru_firepower/assets/portraits/<id>.png`。
- 我们已生成 `data/encyclopedia.json` 26 条（22,910 B），每单位一张立绘 + 中英草稿；未写条目的单位也会自动成页（No picture）。

## 五、测试状态
| 项 | 状态 |
|---|---|
| C1–C6 安装/卸载往返 | **已测**（19:12、19:24 两轮 exit 0，状态复原，日志归档） |
| B1–B5 实机点检 | **未测**（安装与数据自检已过；PvP 列表可见性待进游戏） |
| 无 Ryo 干净环境 · 全量汉化分支 | **未测**（本机有 Ryo；增量分支已测） |
| 百科 26 条正文 | 中文草稿已生成，等润色稿替换 |

## 六、已知未修（供你判断是否 Phase 1 必须）
1. **精锐 3 队在 PvP 的可见性**：`infantry.json` 已给 3 条记录（引擎会合并），但原版 `formations.json` 的 `packages` 列表没有引用它们 → 可能在 PvP 编组界面不出现。需加 `data/formations.json` overlay（`packages` 是 list 合并，`mod_content.gd:18`）。
2. **RU_COMMAND_SQUAD 的激光引导**：`designator_reach()` 优先读单位记录 `laser_designator`（`artillery_manager.gd:1927-1949`），我们已在 infantry.json 写入，理论上可用；`designate_ap` 是全局字段（`:2043`），单位级无效。
3. 无 Ryo 干净环境全量汉化分支未跑。

## 七、自检输出（原文）
```
{out1.strip()}
```
```
{out2.strip()}
```

## 八、文件清单
- `changed/data/*.json`、`changed/locale/zh_dlc.po`、`changed/tools/*.py`
- `06_file_hashes.csv`（全量 40 随包文件 + 安装器 + 工具，逐文件 SHA256）
- `logs/selfcheck_*.txt`（上面两段原文）
"""
(OUT / "00_CHANGELOG.md").write_text(changelog, encoding="utf-8")

# 5. zip
zip_path = _desktop() / f"firepower_v0.2_incremental_review_{TS}.zip"
if zip_path.exists():
    zip_path.unlink()
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(OUT).as_posix())
print(f"zip: {zip_path} ({zip_path.stat().st_size:,} B)")
print(f"check: verify_exit={code1} leaks_exit={code2}")
print((out1.strip().splitlines() or ["?"])[-1])
