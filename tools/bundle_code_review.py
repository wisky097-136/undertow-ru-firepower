"""Bundle every shippable artefact into a Gemini-readable review pack.

Output (on Desktop):
  firepower_v0.2_code_review_<ts>\
    00_README.md            review brief + open questions
    01_pack_sources.md      data/maps/mod.json, line-numbered, SHA256 per file
    02_installer.md         Installer ps1 + cmd, line-numbered
    03_tools.md             validation scripts, line-numbered
    04_docs.md              ACCEPTANCE / REVIEW_PACK / DECISIONS / COPY_MANIFEST
    05_vanilla_mechanics.md engine anchors the data relies on (semantic summary)
    06_file_hashes.csv      every shipped file + sha256 + size
    raw/                    verbatim copy of what ships (json/ps1/cmd/md/png)
  firepower_v0.2_code_review_<ts>.zip
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sys
import time
import zipfile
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

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\firepower_v02_work")
PACK = ROOT / "modpack" / "undertow_ru_firepower"
INSTALLER = ROOT / "Installer"
TOOLS = ROOT / "tools"
DOCS = ROOT / "docs"
DESKTOP = _desktop()

TOOL_FILES = [
    "build_p0_fixes.py",
    "build_firepower_modpack.py",
    "p0_remap_templates.py",
    "verify_firepower_pack.py",
    "verify_no_dev_leaks.py",
]
DOC_FILES = ["ACCEPTANCE.md", "DECISIONS.md", "COPY_MANIFEST.md", "REVIEW_PACK.md"]
INSTALLER_PS1 = ["Install-FirepowerDLC.ps1", "Uninstall-FirepowerDLC.ps1"]
INSTALLER_CMD = ["install_firepower.cmd", "uninstall_firepower.cmd"]

README = """# 西线暗潮 · 俄军精确打击扩展 v0.2 — 独立代码审核包

你是独立审核者（Gemini）。此包是**交给玩家前**的完整代码/数据映像，用于在装机前发现问题。
玩家侧会拿到一个自包含 `WESTERN_UNDERTOW_FIREPOWER_v0.2.zip`（数据 mod + 安装器 + 汉化增量），
本包不含游戏本体、不含 `SteamWolverines.pck`、不含任何 `.gdc`。

## 一、这个包是什么
- 纯数据 mod（`mod.json` + `data/*.json` + `maps/*.json` + `assets/portraits/*.png`），**包内没有一个脚本**；
  不替换、不挂钩任何原版脚本。唯一"脚本"是安装器（PowerShell），只做文件搬运、备份、还原、PO 合并。
- 内容：10 个俄军营属炮兵营 + 6 架固定翼/旋翼机 + 9 型无人机 + 3 支可激光引导的精锐步兵 + 独立靶场。
- 原版数据基线：Steel Wolverines 0.8.6.2（安装态 `SteamWolverines.pck` = 844,024,332 B，SHA256 `672ca2477191c13e37c0635970d7a06c7f0cbe872b9009eb8ce35b0329b4a5da`）。

## 二、请你重点审这五件事
1. **数据 schema 是否真的会被引擎吃下**：原版 `ModContent` 会把 `data/*.json` 按集合合并，语义是"同 id 整条替换"。
   请对照 `05_vanilla_mechanics.md` 的锚点，判断我们的 `infantry.json` / `aircraft.json` / `uavs.json` 字段是否够、
   缺不缺引擎必读的键（尤其是我在 §"待你拍板的三个不确定点" 列出的）。
2. **目录与数据是否对得上**：`support_catalog.json` 26 项，每项都有显式 `data_id` 指向真实生效 JSON 里的记录；
   `tools/verify_firepower_pack.py` 会检查覆盖率、成本一致性、无人机隔离、步兵引导字段。
3. **AI 隔离是否真的成立**：三项隔离（`support_faction: ""`、无人机 `enemy_allocation` 全 0、campaign 数据零改动）——
   会不会有第三条 AI 路径（战役动态补给、敌方模板、遭遇战 AI）绕过它们。
4. **安装器安全性**：备份→安装→卸载是否可逆；Ryo 汉化 mod 共存时"增量 PO"会不会覆盖 Ryo 词条（哈希校验思路）；
   `campaign_save.json` 是否可能被误删；`SteamWolverines.pck` 是否被错误触碰。
5. **玩家可见性与文案**：26 项是否都能在 PvP 支援列表里出现（含成本/描述），中文文案是否准确、无"隐身"这类误导词。

## 三、怎么跑校验（不需要游戏）
```powershell
$py = "C:\\Users\\34007\\.dsh\\dsh-runtimes\\dsh-primary-runtime\\dependencies\\python\\python.exe"
& $py tools\\verify_firepower_pack.py      # 数据面：exit 0 才算过
& $py tools\\verify_no_dev_leaks.py        # 打包面：开发件/绝对路径泄漏检查
```

## 四、待你拍板的三个不确定点（我们查了源码但没在游戏里验证）
- **A. `infantry.json` 进 PvP 列表的最小字段集**：我们确认 `squad_type_for_data_id()` 会沿 `base_type` 向上找
  `SquadType`（`infantry_squad.gd:696`），构建器只要求记录带 `_mod_pack`（`battle_group_creator.gd:927`）。
  但 56 条原版记录里还有些字段（`unit_ids`、`squad`、`enemy_allocation`…）我们没逐条比对，是否可能因此被跳过？
- **B. 激光引导**：`artillery.json` 的 `laser_designation.designators` 兜底表**在合并白名单外**（改了无效），
  所以我们只在每支部队里写 `laser_designator: 120.0` + `designate_ap: 1`。是否还有别的路径（如 `M4A1`/`excluded_targets`）需要补齐？
- **C. `economy_override.json`**：我们不确定原版战役是否真的读 mod 里的经济表（`campaign_manager.gd:2487/2489/2498` 读的是战役 JSON 的 `economy`）。
  我们已把它作为"给 PvP/未来战役用"的声明保留；如果确实没用，请判为"冗余但无害"还是要删。

## 五、已知限制（我们主动披露，不隐瞒）
- `data/support_catalog.json` 是**文档/人工核对用**，引擎不读它 → 26 项的 tier/unlock_node/min_phase 在 PvP 里**不生效**；
  我们接受"PvP 全开放 + LP 价格/库存/冷却控节奏"，不为此另造脚本。
- 部分美术为占位（家具图库版），`image_manifest.json` 已标注 `placeholder: true`。
- 全量汉化模式（无 Ryo 时装完整 zh.po + 字体）未在干净环境实测。
- 第 4 个挂载位在第 3 个之后没有视觉表现（原版 `ShellBurst` 只有 3 种 look，纯数据做不出第 4 种）——已判定不改代码。

## 六、你拿到的文件
| 文件 | 内容 |
|---|---|
| `01_pack_sources.md` | 全部随包 JSON（含中文文案）逐行编号 + 每文件 SHA256 |
| `02_installer.md` | 安装器 4 个文件逐行编号 |
| `03_tools.md` | 校验脚本逐行编号 |
| `04_docs.md` | ACCEPTANCE / DECISIONS / COPY_MANIFEST / REVIEW_PACK |
| `05_vanilla_mechanics.md` | 数据依赖的原版机制锚点（行号 + 语义摘要，非逐字代码） |
| `06_file_hashes.csv` | 逐文件 SHA256/大小，便于你核对"给玩家的包"是否同一份 |
| `raw/` | 与玩家包逐字节相同的源文件（含 29 张立绘 PNG） |

请按"严重度"输出结论：`阻断(必须修) / 建议修 / 已知限制可接受`，并尽量给文件名+行号。
"""

VANILLA = """# 原版机制锚点（数据依赖面）

> 原版脚本是 `.gdc`，以下为**核查者阅读反编译产物后的语义摘要 + 行号**，不是逐字源码。
> 行号对应 0.8.6.2 反编译树 `gen_src/src/`。

## 1. mod 数据合并（mod_content.gd）
- `ModContent` 读取 `res://src/data/<name>.json`，按集合合并，**同 id 整条替换**（`merge_overlay`，`mod_content.gd:190-205`）。
- 每合并一条记录会打 `_mod_pack` 字段（`:197-200`）——这是"来自 mod"的唯一标记，`battle_group_creator` 靠它筛选。
- `MERGED_COLLECTIONS` 允许的集合 → 顶层键（我们只用其中 6 个）：
  `infantry.json → {infantry, small_arms, cuas_shotguns, team_kits}`；
  `uavs.json → {uavs}`；
  `artillery.json → {batteries, rounds}`；
  `aircraft.json → {aircraft, loadouts, area_air_defence}`；
  `maps/*.json` 不进合并，由任务系统按 `meta.node_id` 加载。

## 2. 精锐步兵怎么进 PvP 支援列表
- `ui/battle_group_creator.gd:924` 读 `infantry.json` 的 `infantry` 表；
- `:927` `if not record.has("_mod_pack"): continue`（原版 56 队不进这个列表，mod 记录才进）；
- `:929-935` 用 `UnitIds.infantry_builder_id(raw_id)`；跳过条件：`id in BASE_PASSENGER_UNITS and not replacing`
  或 `InfantrySquadScript.squad_type_for_data_id(raw_id) < 0`；
- `infantry_squad.gd:696` `squad_type_for_data_id()` 沿 `base_type` 最多 4 层向上找已知 `SquadType`：
  → **新单位只要 `base_type` 指向原版已知队种即可被识别**（我们的 `RU_COMMAND_SQUAD` 指向 `RU_RECON_SQUAD`）；
- PO 本地化按 msgid `UNIT_<ID>_NAME` / `_DESC` 取值（`ui/po_catalogue.gd:12-20` 的扫描顺序）。

## 3. 激光引导（炮击）
- `core/artillery_manager.gd:1070`：`var impacts = _laser_impacts(...) if LaserGuidance.is_laser(round_data) else _generate_impacts(...)`；
- 引导手资格：`_designator_ready_reason()`（`:1927-1949`）**先读单位自身的 `laser_designator` 字段**
  （`unit.get("laser_designator")`，步兵/载具/无人机都走这里），读不到才回落到 `artillery.json` 的
  `laser_designation.designators` 表；该表在 `artillery.json` 里，但 `artillery.json` 只合并 `batteries`/`rounds`
  → **写 `designators` 表无效，必须写进单位记录**（我们做的就是这个）；
- 拒绝原因：无引导手 / 超射程 / 丢视线 / 烟障 / 干扰（`:1951-1971`）；
- 引导手当回合移动过 → 拒绝（`_designator_ready_reason`）；`designate_ap` 不足 → 拒绝；
- 落地时按 `target.hex_position` 取**当下坐标**（`:2212-2252`），所以激光弹打移动目标有效，GPS 无效；
- 命中率纯乘法链：base × 天气 × moving_target × obscured × EW（`combat/laser_guidance.gd:26-45`）。

## 4. 空射制导
- `core/air_operations.gd:63` `flight` 决定该机一次出动几架（每架独立掷骰）；
- `:476-482` 空战/拦截：每架每轮最多 `intercept_shots_per_jet`（原版 1）次 A2A 射击；
- `:363-373` `guided_hit_details()` 只有天气修正；`seeker` 只有 laser/eo 吃天气；
- 隐身语义：`signature{radar,ir}` 影响 `shot_pk`/`a2a_pk_from`（`:277-290`），但**不影响空袭是否被探测**（探测是全局常量）
  → 所以文案写"低可探测"，不写"隐身"。

## 5. 经济/价格（PvP 支援列表）
- `ui/battle_group_creator.gd:1031` `_read_mod_battery_entries()`：从 `artillery.json` 读营，`cost` 默认 50，
  描述固定 `"Battery from a mod pack"`（除非战役数据覆盖）；
- `:998` `_air_support_entries()`：从 `aircraft.json` 读机，要求 `cost`/`desc`/`flight`；
- `:918` 无人机列表：从 `uavs.json` 读 `offmap_support`（`cost` + `enemy_allocation`）；
- 战役内经济：`campaign_manager.gd:2487/2489/2498` 读**战役 JSON 的 `economy`**（`artillery_costs/artillery_upkeep/artillery_min_phase`），
  默认 999/0/99 → mod 的 `economy_override.json` 目前**不被原版战役读取**（我们标注为声明性文件）。

## 6. AI 隔离三条
- `support_faction: ""`：AI 支援池只取非空 faction 标签；
- `enemy_allocation` 全 0：`main.gd:5242` 生成敌军时按该权重分配，0 = 永不出现；
- 战役数据零改动：AI 的敌人编制来自 `campaign.json` 的 `enemy_roster`/`reinforcements`，我们没碰。
"""


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def numbered(text: str) -> str:
    width = len(str(text.count("\n") + 1))
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        out.append(f"{i:>{width}}| {line}")
    return "\n".join(out)


def block(rel: str, path: Path) -> str:
    raw = path.read_text(encoding="utf-8")
    size = path.stat().st_size
    return (
        f"\n## `{rel}`  ({size:,} B, SHA256 {sha256(path)})\n\n"
        f"```{'json' if rel.endswith('.json') else 'powershell' if rel.endswith('.ps1') else 'text' if rel.endswith('.cmd') else 'python' if rel.endswith('.py') else 'markdown'}\n"
        f"{numbered(raw)}\n```\n"
    )


def main() -> None:
    ts = time.strftime("%Y%m%d_%H%M")
    out = DESKTOP / f"firepower_v0.2_code_review_{ts}"
    if out.exists():
        shutil.rmtree(out)
    (out / "raw").mkdir(parents=True)
    (out / "raw" / "portraits").mkdir()

    shipped = sorted(p for p in PACK.rglob("*") if p.is_file())
    installer = [INSTALLER / n for n in INSTALLER_PS1 if (INSTALLER / n).exists()]
    installer += [ROOT / n for n in INSTALLER_CMD if (ROOT / n).exists()]

    # ---- 01 pack sources ----
    parts = ["# 随包数据源码（逐行编号）\n\n> 行号即玩家包内文件行号；JSON 为 tab 缩进原文。\n"]
    for p in shipped:
        if p.suffix == ".json":
            parts.append(block(str(p.relative_to(PACK)).replace("\\", "/"), p))
    (out / "01_pack_sources.md").write_text("".join(parts), encoding="utf-8")

    # ---- 02 installer ----
    parts = ["# 安装器源码（逐行编号）\n\n> 只做搬运/备份/还原/PO 合并；不改游戏 PCK，不碰 Ryo 文件（只读校验哈希）。\n"]
    for p in installer:
        parts.append(block(p.name, p))
    (out / "02_installer.md").write_text("".join(parts), encoding="utf-8")

    # ---- 03 tools ----
    parts = ["# 校验脚本（逐行编号）\n"]
    for name in TOOL_FILES:
        p = TOOLS / name
        if p.exists():
            parts.append(block("tools/" + name, p))
    (out / "03_tools.md").write_text("".join(parts), encoding="utf-8")

    # ---- 04 docs ----
    parts = ["# 工程文档\n"]
    for name in DOC_FILES:
        p = DOCS / name
        if p.exists():
            parts.append(block("docs/" + name, p))
    (out / "04_docs.md").write_text("".join(parts), encoding="utf-8")

    # ---- 05 vanilla ----
    (out / "05_vanilla_mechanics.md").write_text(VANILLA, encoding="utf-8")

    # ---- 05b locale ----
    po = DOCS / "locale" / "zh_dlc.po"
    if po.exists():
        (out / "05b_locale_zh_dlc.md").write_text(
            "# 汉化增量（仅本包新增词条，msgid → msgstr）\n\n"
            f"`docs/locale/zh_dlc.po`（{po.stat().st_size:,} B，SHA256 {sha256(po)}）。"
            "安装器在检测到 Ryo 汉化时只合并这些条目，不覆盖 Ryo 同 msgid 词条。\n\n"
            f"```\n{numbered(po.read_text(encoding='utf-8'))}\n```\n",
            encoding="utf-8",
        )

    # ---- 06 hashes ----
    with open(out / "06_file_hashes.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["path", "bytes", "sha256"])
        for p in shipped:
            w.writerow([str(p.relative_to(PACK)).replace("\\", "/"), p.stat().st_size, sha256(p)])
        for p in installer:
            w.writerow([p.name, p.stat().st_size, sha256(p)])
        for name in TOOL_FILES:
            p = TOOLS / name
            if p.exists():
                w.writerow(["tools/" + name, p.stat().st_size, sha256(p)])

    # ---- raw copy ----
    for p in shipped:
        rel = p.relative_to(PACK)
        dst = out / "raw" / ("portraits/" + p.name if p.suffix == ".png" else rel)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)
    for p in installer:
        shutil.copy2(p, out / "raw" / p.name)
    (out / "raw" / "modpack").mkdir(exist_ok=True)
    for name in ("install_firepower.cmd", "uninstall_firepower.cmd"):
        p = ROOT / name
        if p.exists():
            print(f"  wrapper: {name}")

    (out / "00_README.md").write_text(README, encoding="utf-8")

    # ---- zip ----
    zpath = DESKTOP / f"firepower_v0.2_code_review_{ts}.zip"
    if zpath.exists():
        zpath.unlink()
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(out.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(out.parent))
    print(f"dir : {out}")
    print(f"zip : {zpath}  ({zpath.stat().st_size:,} B)")
    for p in sorted(out.glob("*.md")):
        print(f"  {p.name}: {p.stat().st_size:,} B")
    print(f"  raw/: {len(shipped)} shipped + {len(installer)} installer files")


if __name__ == "__main__":
    main()
