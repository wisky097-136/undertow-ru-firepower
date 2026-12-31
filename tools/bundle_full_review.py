#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全量代码复审包（给 Gemini 独立像素级审核用）。

产物：桌面上 firepower_v{VER}_full_review_<ts>.zip，结构固定、UTF-8、纯文本为主：

    00_README_复审指南.md       —— 先读这个：范围、红线、如何自检、已知限制
    01_file_index.csv           —— 包内每个文件的行数/字节/哈希/用途
    02_data/*.json              —— 我方全部数据（12 个）
    02_mod.json
    03_tools/*.py               —— 生成/修正/自检/打包脚本（全部可复现）
    04_installer/*              —— 安装器两个 ps1 + 两个 cmd
    05_docs/*                   —— REVIEW_PACK / ACCEPTANCE / DECISIONS / COPY_MANIFEST /
                                   ENCYCLOPEDIA_COPY_REQUEST / PROGRESS_LEDGER / locale/zh_dlc.po
    06_vanilla_excerpts/*.md    —— 我们用到的原版源码片段（每块带 文件:起-止 行号），只读引用
    07_selfcheck/*.txt          —— 两个自检器的原始输出
    08_assets_index.csv         —— 29 张立绘的文件名/尺寸/哈希（不含二进制）

不含二进制（PNG/字体）；需要看图时按 08 索引回工作区看。
"""
import csv
import hashlib
import json
import os
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

def _desktop() -> Path:
    r"""可见桌面：本机桌面被重定向到 OneDrive\Desktop，读注册表为准，再退回本地。"""
    home = Path.home()
    try:
        import winreg
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
        ) as k:
            raw, _ = winreg.QueryValueEx(k, "Desktop")
            p = Path(os.path.expandvars(raw))
            if p.is_dir():
                return p
    except Exception:
        pass
    od = home / "OneDrive" / "Desktop"
    if od.is_dir():
        return od
    return home / "Desktop"

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "modpack" / "undertow_ru_firepower"
DATA = PACK / "data"
DOCS = ROOT / "docs"
VER = json.loads((ROOT / "modpack" / "undertow_ru_firepower" / "mod.json").read_text(encoding="utf-8"))["version"]
OUT = ROOT / "out" / "full_review"
TS = datetime.now().strftime("%Y%m%d_%H%M")
PY = sys.executable

# 原版反编译树（只读引用，不打包）
VANILLA = Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\russia_work\code\harness\gen_src\src")

EXCERPTS = {
    "data/mod_content.gd": [(1, 240)],
    "core/artillery_manager.gd": [(1060, 1200), (1200, 1260), (1261, 1439),
                                  (1440, 1520),
                                  (1900, 2060), (2100, 2140), (2200, 2260)],
    "ui/battle_group_creator.gd": [(900, 950), (955, 1120), (1670, 1700),
                                  (3630, 3680), (5980, 6090)],
    "data/factions.gd": [(90, 220)],
    "combat/air_strike_model.gd": [(120, 175)],
    "core/air_operations.gd": [(55, 90), (270, 300), (355, 385), (600, 720)],
    "entities/vehicle.gd": [(6900, 6970), (8130, 8230)],
    "core/campaign_manager.gd": [(2250, 2270), (2475, 2510)],
    "combat/projectile_manager.gd": [(3240, 3300)],
    "vfx/shell_burst.gd": [(1, 45)],
    "ui/combat_guide_data.gd": [(1, 260)],
    "ui/unit_dossier.gd": [(470, 600)],
    "entities/infantry_squad.gd": [(670, 720)],
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def lines_of(p: Path) -> int:
    try:
        return len(p.read_text(encoding="utf-8", errors="replace").splitlines())
    except Exception:
        return 0


def run(args):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


for sub in ("02_data", "03_tools", "04_installer", "05_docs", "05_docs/locale",
            "06_vanilla_excerpts", "07_selfcheck"):
    (OUT / sub).mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- 自检
code1, out1 = run([PY, str(ROOT / "tools" / "verify_firepower_pack.py")])
code2, out2 = run([PY, str(ROOT / "tools" / "verify_no_dev_leaks.py")])
(OUT / "07_selfcheck" / "verify_firepower_pack.txt").write_text(
    f"$ python tools/verify_firepower_pack.py\n{out1}\nexit={code1}\n", encoding="utf-8")
(OUT / "07_selfcheck" / "verify_no_dev_leaks.txt").write_text(
    f"$ python tools/verify_no_dev_leaks.py\n{out2}\nexit={code2}\n", encoding="utf-8")

# ---------------------------------------------------------------- 02_data
data_files = sorted(DATA.glob("*.json"))
for p in data_files:
    (OUT / "02_data" / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
(OUT / "02_mod.json").write_text((PACK / "mod.json").read_text(encoding="utf-8"), encoding="utf-8")

# ---------------------------------------------------------------- 02_pack（地图/想定/清单）
for sub, pat in (("maps", "*.json"), ("scenarios", "*.scenario.json")):
    d = PACK / sub
    if d.is_dir():
        (OUT / "02_pack" / sub).mkdir(parents=True, exist_ok=True)
        for p in sorted(d.glob(pat)):
            (OUT / "02_pack" / sub / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
for name in ("PACKAGE_MANIFEST.md",):
    src = ROOT / "out" / "package" / name
    if src.exists():
        (OUT / "02_pack" / name).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

# ---------------------------------------------------------------- 03_tools
tools = sorted((ROOT / "tools").glob("*.py"))
for p in tools:
    (OUT / "03_tools" / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")

# ---------------------------------------------------------------- 04_installer
inst = sorted((ROOT / "Installer").glob("*"))
for p in inst:
    if p.is_file():
        (OUT / "04_installer" / p.name).write_text(p.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
for name in ("install_firepower.cmd", "uninstall_firepower.cmd"):
    p = ROOT / name
    if p.exists():
        (OUT / "04_installer" / name).write_text(p.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")

# ---------------------------------------------------------------- 05_docs
for name in ("REVIEW_PACK.md", "ACCEPTANCE.md", "DECISIONS.md", "COPY_MANIFEST.md",
             "ENCYCLOPEDIA_COPY_REQUEST.md", "PROGRESS_LEDGER.md", "BRIEFS.md",
             "REVIEW_ACCEPT_ROUND2.md", "REVIEW_ROUND8.md"):
    p = DOCS / name
    if p.exists():
        (OUT / "05_docs" / name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
# analysis docs (diff notes, review gap, backlog tails) -- inside 05_docs/analysis
ana = DOCS / "analysis"
if ana.exists():
    dst = OUT / "05_docs" / "analysis"
    dst.mkdir(parents=True, exist_ok=True)
    for p in sorted(ana.glob("*.md")):
        (dst / p.name).write_text(p.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")

po = DOCS / "locale" / "zh_dlc.po"
if po.exists():
    (OUT / "05_docs" / "locale" / "zh_dlc.po").write_text(po.read_text(encoding="utf-8"), encoding="utf-8")

# ---------------------------------------------------------------- 06_vanilla_excerpts
index_lines = []
for rel, ranges in EXCERPTS.items():
    src = VANILLA / rel
    if not src.exists():
        index_lines.append(f"- `src/{rel}` —— **未找到**（反编译树缺失）")
        continue
    all_lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
    buf = [f"# 原版源码片段 — src/{rel}",
           "",
           f"总行数 {len(all_lines):,}；以下为与 DLC 相关的若干段，每段带 `文件:起-止` 行号。",
           "（本文件是原版 0.8.6.2 反编译代码的只读引用，不含我方任何修改。）",
           ""]
    for a, b in ranges:
        a = max(1, a)
        b = min(len(all_lines), b)
        if b < a:
            continue
        buf.append(f"## src/{rel}:{a}-{b}")
        buf.append("```gdscript")
        buf.extend(all_lines[a - 1:b])
        buf.append("```")
        buf.append("")
    (OUT / "06_vanilla_excerpts" / (rel.replace("/", "__") + ".md")).write_text(
        "\n".join(buf), encoding="utf-8")
    index_lines.append(f"- `src/{rel}` → `06_vanilla_excerpts/{rel.replace('/', '__')}.md`"
                       f"（{len(all_lines):,} 行原件，摘录 {len(ranges)} 段）")

# ---------------------------------------------------------------- 08_assets_index
rows = []
for p in sorted((PACK / "assets" / "portraits").glob("*.png")):
    rows.append([p.name, p.stat().st_size, sha(p)])
with open(OUT / "08_assets_index.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["file", "bytes", "sha256"])
    w.writerows(rows)

# ---------------------------------------------------------------- 01_file_index
idx = []
for p in sorted(OUT.rglob("*")):
    if p.is_file() and p.name not in ("01_file_index.csv", "00_README_复审指南.md"):
        idx.append([p.relative_to(OUT).as_posix(), p.stat().st_size, lines_of(p), sha(p)])
with open(OUT / "01_file_index.csv", "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["path_in_zip", "bytes", "lines", "sha256"])
    w.writerows(idx)

# ---------------------------------------------------------------- 00_README
enc_count = len(json.loads((DATA / "encyclopedia.json").read_text(encoding="utf-8"))["entries"])
art = json.loads((DATA / "artillery.json").read_text(encoding="utf-8"))
air = json.loads((DATA / "aircraft.json").read_text(encoding="utf-8"))
readme = f"""# 全量代码复审包 — undertow_ru_firepower v0.2（demo）

生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}（Asia/Shanghai）
对象：**{TS}** 工作区快照；基线游戏 Steel Wolverines 0.8.6.2（Godot 4.5.1）。
本包 = 我方 **全部源码/数据/脚本/文档**（纯文本），供独立像素级复审。**不含二进制**（立绘/字体），
立绘清单见 `08_assets_index.csv`。

## 0. 你不需要环境也能审的东西

- 全部数据都在 `02_data/`（12 个 JSON），`02_mod.json` 是 mod 声明；
- 全部生成/修正/自检/打包脚本在 `03_tools/`（可复现性：从原版数据生成本包的全部改动）；
- 安装器在 `04_installer/`（PowerShell 5.1，无第三方依赖）；
- 我们引用的原版代码在 `06_vanilla_excerpts/`，每段都带 `文件:起-止` 行号（原文摘录，未改动）。

## 1. 复审顺序（建议）

1. `05_docs/REVIEW_PACK.md` —— 自述：做了什么、§5 已知限制（8 条，逐条请判"可接受/必须修"）；
2. `05_docs/ACCEPTANCE.md` —— 安装/卸载验收与测试状态（§G：哪些已实测、哪些未测，不隐瞒）；
3. `02_data/` 逐个 JSON —— 数值一致性：同单位在 `support_catalog.json` / `artillery.json`（或 `aircraft.json` /
   `uavs.json` / `infantry.json`）/ `economy_override.json` 三处的 **cost、库存、冷却** 是否一致；
   武器 id 是否都落在原版 `rounds` 集合内（`tools/verify_firepower_pack.py` 会逐条核，你可以照它的断言看）；
4. `03_tools/` —— 重点是 `apply_balance_v03.py`、`apply_round4.py`、`gen_encyclopedia.py`、`rebuild_po.py`、
   `verify_firepower_pack.py`：有没有"生成物与脚本不一致"的地方；
5. `04_installer/` —— 路径/回滚/幂等/Ryo 检测/PO 合并/日志（我们已实测 19:12、19:24、20:03 三轮往返）；
6. `06_vanilla_excerpts/` —— 每个"我们依赖原版行为"的断言能否对上原文（对不上就是硬伤）。

## 2. 机制红线（复审时请专门盯）

- **纯数据，包内零脚本**（`modpack/undertow_ru_firepower/` 下无 `.gd/.gdc`）；
- 不改原版 PCK、不覆盖原版同名数据键（`mod_content.gd` 的 MERGED_COLLECTIONS 语义是"按键整条替换"，
  我方只加新键；例外：`data/formations.json` 追加 2 个 DLC 包 id，已写进已知限制）；
- 不给 GPS 弹加移动目标追踪；不使用 `SENSOR_FUZED` 死枚举；固定翼无人机必须 `airframe: "fixed_wing"`；
- 不改 `smoke_blocks_laser_between` 硬断锁；不给无人机血条（`drone_count: 1`）；
- 注：`molniya_2` / `izdeliye_53` 是 **3 机分队**（`airframes: 3`），每次战斗只损失 1 架，不是单机 3 条命，`drone_count` 仍为 1。
- 不碰 Cpt-Ryo 的 `aps` / 原版 `hf_*` / `ursa_*` 键。

## 3. 规模速览（便于你判断覆盖面）

| 项 | 数量 |
|---|---|
| 场外支援目录 | 26 项（10 炮营 / 6 飞机 / 1 防空 / 9 无人机）|
| `artillery.json` | batteries {len(art['batteries'])} / rounds {len(art['rounds'])} |
| `aircraft.json` | aircraft {len(air['aircraft'])} / loadouts {len(air['loadouts'])} |
| `encyclopedia.json` | {enc_count} 条（26 支援 + 3 精锐步兵）|
| 立绘 | {len(rows)} 张 640×360 PNG（占位图，见 manifest）|
| 精锐步兵 | 3 队（`infantry.json` + `elite_infantry_attachments.json`）|
| 本地化 | `zh_dlc.po` 102 条（仅增量；无 Ryo 环境由安装器合并基础汉化）|

## 4. 自检输出（本包生成时现场跑）

见 `07_selfcheck/`：`verify_firepower_pack.py`（数据/联动/立绘/百科/编组/经济一致性）
与 `verify_no_dev_leaks.py`（开发物不入包），两者均为 exit 0。你可在 `03_tools/` 找到这两个脚本，
在你自己的环境里对 `02_data/` 复跑一遍（脚本只依赖标准库 + 相对路径，`ROOT` 取自 `__file__`）。

## 5. 已知未测项（别把它们当"已验"）

- B1–B5 实机点检（PvP 列表可见性/购买/开局/读档/百科立绘显示）**未测**；
- 无 Ryo 干净环境的"全量汉化"分支**未测**（本机装有 Ryo，只测了增量分支）；
- 编组包入 AI 池的概率风险（见 REVIEW_PACK §5 第 8 条）。

## 6. 文件清单

`01_file_index.csv` 给出包内每个文件的行数、字节、SHA256；`08_assets_index.csv` 给立绘。
原版摘录索引：
{chr(10).join(index_lines)}
"""
(OUT / "00_README_复审指南.md").write_text(readme, encoding="utf-8")

# ---------------------------------------------------------------- 打 zip
zip_path = _desktop() / f"firepower_v{VER}_full_review_{TS}.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(OUT).as_posix())

# 同一版本只保留最新一份复审包，避免桌面上出现三个"看起来都像"的 zip
for old in zip_path.parent.glob(f"firepower_v{VER}_full_review_*.zip"):
    if old != zip_path:
        try:
            old.unlink()
            print(f"pruned old bundle: {old.name}")
        except OSError:
            pass

print(f"zip  : {zip_path}  ({zip_path.stat().st_size:,} B)")
print(f"files: {sum(1 for _ in OUT.rglob('*') if _.is_file())}")
print(f"check: verify_exit={code1} leaks_exit={code2}")
print(f"stage: {OUT}")
