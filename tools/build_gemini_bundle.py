#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把全量复审包重排成“少量大文件”的 Gemini 友好版（他的上传只带得动十来个附件）。

输入：out/full_review/（bundle_full_review.py 的产物）
输出：out/gemini_bundle/ 下 7 个 .md（每个文件内用分隔标题 + 带行号代码块），
      以及桌面 firepower_v0.2_gemini_review_<ts>.zip。

行号格式：`1234| 原始行`，方便 Gemini 直接引用“文件:行”。
"""
import json
import zipfile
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

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "out" / "full_review"
OUT = ROOT / "out" / "gemini_bundle"
TS = datetime.now().strftime("%Y%m%d_%H%M")
DOCS = ROOT / "docs"

DATA_A = ["aircraft.json", "artillery.json", "encyclopedia.json"]
DATA_B = ["support_catalog.json", "uavs.json", "infantry.json",
          "elite_infantry_attachments.json", "formations.json",
          "economy_override.json", "image_manifest.json"]
TOOLS_A = ["build_firepower_modpack.py", "p0_remap_templates.py", "build_p0_fixes.py",
           "apply_review_fixes.py", "apply_balance_v03.py", "apply_round4.py",
           "apply_round5.py", "apply_round6.py", "gen_encyclopedia.py", "rebuild_po.py"]
TOOLS_B = ["verify_firepower_pack.py", "verify_no_dev_leaks.py", "gen_docs.py",
           "build_demo_package.py", "bundle_incremental_review.py",
           "bundle_full_review.py", "bundle_code_review.py", "build_gemini_bundle.py",
           "repair_po.py", "apply_gemini_copy.py", "prepare_firepower_images.py",
           "build_showcase_range_map.py"]
DOC_FILES = ["REVIEW_PACK.md", "ACCEPTANCE.md", "DECISIONS.md", "COPY_MANIFEST.md",
             "ENCYCLOPEDIA_COPY_REQUEST.md", "PROGRESS_LEDGER.md", "BRIEFS.md",
             "REVIEW_ACCEPT_ROUND2.md"]

OUT.mkdir(parents=True, exist_ok=True)


def numbered(path: Path, lang: str = "") -> str:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception as exc:  # noqa
        return f"（读取失败：{exc}）"
    width = len(str(len(lines)))
    body = "\n".join(f"{i:>{width}}| {ln}" for i, ln in enumerate(lines, 1))
    return f"```{lang}\n{body}\n```"


def block(title: str, path: Path, lang: str = "") -> str:
    n = len(path.read_text(encoding="utf-8", errors="replace").splitlines()) if path.exists() else 0
    return (f"\n## FILE: {title}  ({n} 行)\n\n"
            f"{numbered(path, lang)}\n")


header = ("# {name}\n\n"
          "这是 `undertow_ru_firepower v0.2` 全量复审包的一部分，按文件顺序平铺；\n"
          "每个文件前有 `## FILE: 路径 (行数)`，代码块内每行行首是行号（`1234| ...`），\n"
          "引用时请写成 `路径:行号`。生成时间：{ts}，基线 Steel Wolverines 0.8.6.2。\n")

readme_extra = """
## 复审顺序（建议）

1. 本文件（范围、红线、未测项）；
2. `01_data_A`：aircraft / artillery / encyclopedia —— 数值与文案；
3. `02_data_B`：support_catalog / uavs / infantry / elite / formations / economy_override / image_manifest —— 目录与联动；
4. `03_tools_A`：所有“生成/修正”脚本 —— 检查生成物与脚本是否一致、幂等与边界；
5. `04_tools_B`：自检/文档/打包脚本 —— 检查断言是否真的覆盖了你关心的项；
6. `05_installer_and_docs`：安装器 + REVIEW_PACK/ACCEPTANCE/DECISIONS + zh_dlc.po —— 路径/回滚/PO 合并；
7. `06_vanilla_excerpts`：原版源码摘录（带 文件:起-止 行号）—— 我方的“依赖原版行为”断言逐条对原文。

## 机制红线（请专项盯）

- 纯数据、包内零脚本；不改原版 PCK；MERGED_COLLECTIONS 是“按键整条替换”，我方只加新键
  （唯一例外：`data/formations.json` 追加 2 个 DLC 编组包 id，已写进已知限制）；
- 不给 GPS 弹加移动目标追踪；不用 `SENSOR_FUZED` 死枚举；固定翼无人机必须 `airframe: "fixed_wing"`；
- 不碰 `smoke_blocks_laser_between`、不给无人机血条（`drone_count: 1`）；
- 注：`molniya_2` / `izdeliye_53` 是 **3 机分队**（`airframes: 3`），每次战斗只损失 1 架，不是单机 3 条命，`drone_count` 仍为 1。
- 不碰 Cpt-Ryo 的 `aps` 与原版 `hf_*` / `ursa_*` 键。

## 已确认的“非问题”（本轮已核，勿再报）

- `formations.json` 的 `platforms` 用大写数据 id：引擎走 `unit_dossier.gd:117-125`
  `unit_id.to_upper()` 兜底，但本版已显式写成 `RU_COMMAND_SQUAD` / `RU_RECON_SQUAD`，与数据 id 完全一致；
- `ka52m_vikhr_m` 的 `guidance` 字符串 `MISSILE / ROCKET / GUN` 是原版 `ka52_vikhr` 的原文写法（列表现也一致）；
- `mi_28nm.sight = "goes451"`：该字段是引擎枚举（`unit_editor_schema.gd:307` 只允许 `''/tads/goes451`），
  只决定观瞄外观，不代表机载型号；实机型号已写进 `_sensor_note`；
- `ru_iskander_m.caliber_mm = 300`、`pantsir_sm.range_km = 20`：均为**有意的引擎缩放/平衡妥协**，
  理由写在 `_caliber_note` / `_note` 里（正文已解释 920 mm 与 30–40 km 的真实值）。

## 未测项（别当已验）

- B1–B5 实机点检（PvP 列表可见性/购买/开局/读档/百科立绘显示）；
- 无 Ryo 干净环境的“全量汉化”分支（本机装有 Ryo，只测了增量分支）；
- 编组包进入 AI 池的概率风险（REVIEW_PACK §5 第 8 条）。
"""

packs = []

# 00
p = OUT / "00_READ_ME_FIRST.md"
p.write_text(header.format(name="00 — READ ME FIRST（范围/顺序/红线/非问题/未测项）", ts=TS)
             + readme_extra, encoding="utf-8")
packs.append(p)

# 01 data A
buf = [header.format(name="01 — 数据 A：aircraft / artillery / encyclopedia", ts=TS)]
for n in DATA_A:
    buf.append(block(f"data/{n}", SRC / "02_data" / n, "json"))
buf.append(block("mod.json", SRC / "02_mod.json", "json"))
p = OUT / "01_data_A_aircraft_artillery_encyclopedia.md"
p.write_text("".join(buf), encoding="utf-8")
packs.append(p)

# 02 data B
buf = [header.format(name="02 — 数据 B：目录/无人机/步兵/编组/经济/立绘清单", ts=TS)]
for n in DATA_B:
    buf.append(block(f"data/{n}", SRC / "02_data" / n, "json"))
p = OUT / "02_data_B_catalog_uavs_infantry_other.md"
p.write_text("".join(buf), encoding="utf-8")
packs.append(p)

# 03 tools A
buf = [header.format(name="03 — 脚本 A：生成/修正（apply_*/gen_*/build_*）", ts=TS)]
for n in TOOLS_A:
    buf.append(block(f"tools/{n}", SRC / "03_tools" / n, "python"))
p = OUT / "03_tools_A_generate_patch.md"
p.write_text("".join(buf), encoding="utf-8")
packs.append(p)

# 04 tools B
buf = [header.format(name="04 — 脚本 B：自检/文档/打包", ts=TS)]
for n in TOOLS_B:
    buf.append(block(f"tools/{n}", SRC / "03_tools" / n, "python"))
p = OUT / "04_tools_B_verify_bundle.md"
p.write_text("".join(buf), encoding="utf-8")
packs.append(p)

# 05 installer + docs
buf = [header.format(name="05 — 安装器与文档（含 zh_dlc.po）", ts=TS)]
for n in sorted((SRC / "04_installer").glob("*")):
    buf.append(block(f"installer/{n.name}", n, "powershell" if n.suffix == ".ps1" else ""))
for n in DOC_FILES:
    pth = SRC / "05_docs" / n
    if pth.exists():
        buf.append(block(f"docs/{n}", pth, "markdown"))
buf.append(block("docs/locale/zh_dlc.po", SRC / "05_docs" / "locale" / "zh_dlc.po", ""))
p = OUT / "05_installer_and_docs.md"
p.write_text("".join(buf), encoding="utf-8")
packs.append(p)

# 06 vanilla excerpts
buf = [header.format(name="06 — 原版源码摘录（只读引用，带 文件:起-止 行号）", ts=TS)]
for n in sorted((SRC / "06_vanilla_excerpts").glob("*.md")):
    buf.append(block(f"vanilla/{n.name}", n, "markdown"))
p = OUT / "06_vanilla_excerpts.md"
p.write_text("".join(buf), encoding="utf-8")
packs.append(p)

zip_path = _desktop() / f"firepower_v0.2_gemini_review_{TS}.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for pth in packs:
        z.write(pth, pth.name)

print("packs:")
for pth in packs:
    print(f"  {pth.name:<46} {pth.stat().st_size:>9,} B")
print(f"zip  : {zip_path}  ({zip_path.stat().st_size:,} B)")
