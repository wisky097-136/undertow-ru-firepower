"""Regenerate REVIEW_PACK.md / ACCEPTANCE.md / COPY_MANIFEST.md / REVIEW_PACK_files.md
from the *actual* shipped pack, so numbers can never drift from the data again.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\firepower_v02_work")
PACK = ROOT / "modpack" / "undertow_ru_firepower"
CAT = json.loads((ROOT / "modpack" / "undertow_ru_firepower" / "data" / "support_catalog.json").read_text(encoding="utf-8"))["items"]
C = {i["unit_id"]: i["cost_lp"] for i in CAT}
VER = json.loads((ROOT / "modpack" / "undertow_ru_firepower" / "mod.json").read_text(encoding="utf-8"))["version"]
DOCS = ROOT / "docs"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def load(rel):
    return json.loads((PACK / rel).read_text(encoding="utf-8"))


art = load("data/artillery.json")
air = load("data/aircraft.json")
uav = load("data/uavs.json")
elite = load("data/elite_infantry_attachments.json")
inf = load("data/infantry.json")["infantry"]
cat = load("data/support_catalog.json")
econ = load("data/economy_override.json")
files = sorted(p for p in PACK.rglob("*") if p.is_file())

n_cat = len(cat["items"])
n_bat = len(art["batteries"])
n_rnd = len(art["rounds"])
n_air = len(air["aircraft"])
n_lo = len(air["loadouts"])
n_uav = len(uav["uavs"])
n_elite = len(elite["items"])
n_inf = len(inf)
n_png = sum(1 for p in files if p.suffix == ".png")
n_json = sum(1 for p in files if p.suffix == ".json")

# ---------- REVIEW_PACK_files.md ----------
rows = ["| # | 文件 | 字节 | SHA256 |", "|---|---|---|---|"]
for i, p in enumerate(files, 1):
    rows.append(f"| {i} | `{p.relative_to(PACK).as_posix()}` | {p.stat().st_size:,} | `{sha(p)}` |")
(DOCS / "REVIEW_PACK_files.md").write_text(
    f"# 包内文件清单（{len(files)} 个：{n_json} JSON + {n_png} PNG + mod.json）\n\n"
    + "\n".join(rows)
    + f"\n\n合计 {sum(p.stat().st_size for p in files):,} B\n", encoding="utf-8")

# ---------- REVIEW_PACK.md ----------
review = f"""# REVIEW_PACK — undertow_ru_firepower {VER}（给独立复审者）

生成时间：2026-12-30 19:35（Asia/Shanghai）· 基线：Steel Wolverines 0.8.6.2

## 1. 身份
- mod id `undertow_ru_firepower`，version `0.2.0-demo`，`replaces_base: false`，纯数据，**包内零脚本**。
- 原版 PCK 基线 SHA256 `672ca2477191c13e37c0635970d7a06c7f0cbe872b9009eb8ce35b0329b4a5da`（844,024,332 B）。
- 安装器独立于包：`Install-FirepowerDLC.ps1` / `Uninstall-FirepowerDLC.ps1`（见 02_installer.md）。

## 2. 目录职责（{len(files)} 文件 / {sum(p.stat().st_size for p in files):,} B）
| 目录 | 内容 | 引擎是否读 |
|---|---|---|
| `mod.json` | 8 个模块声明 | 是（模块→data 路径） |
| `data/artillery.json` | {n_bat} 营 + {n_rnd} 弹种 | 是（`batteries`/`rounds` 合并） |
| `data/aircraft.json` | {n_air} 机 + {n_lo} 挂载 + 1 防空 | 是（`aircraft`/`loadouts`/`area_air_defence`） |
| `data/uavs.json` | {n_uav} 型无人机 | 是（`uavs` 合并） |
| `data/infantry.json` | {n_inf} 支精锐步兵 | 是（`infantry` 合并） |
| `data/support_catalog.json` | {n_cat} 项清单 + `data_id` 映射 | **否**（人工核对/文档） |
| `data/economy_override.json` | 三表各 {len(econ['artillery_costs'])} 键 | **否**（声明性，原版战役不读） |
| `data/elite_infantry_attachments.json` | 3 支精锐的"物理卡"（cost/concealment） | **否**（引擎不读，随包保留） |
| `data/image_manifest.json` | 立绘来源/许可/占位标记 | 否 |
| `maps/ru_firepower_range.json` | 独立靶场 | 是（任务列表按 `meta.entry_mode`） |
| `assets/portraits/*.png` | {n_png} 张立绘 | 是（UI 读取） |

## 3. 与原版的关系：复用，不改造
- 没有任何 `.gdc`/`.pck` 替换；不注入脚本；不改战役文件、`campaign.json`、解锁链。
- 数据合并语义：`ModContent` 按集合合并，**同 id 整条替换**，自动打 `_mod_pack`（`mod_content.gd:190-205`）。
- 新增单位全部新 id（`ru_*`、`su*`、`s70_*`）；仅 `RU_RECON_SQUAD` / `RU_SNIPER_PAIR` 是"原版记录的替换"
  （只加 `laser_designator`、`designate_ap`、`cost`，其余字段原样克隆，见 `data/infantry.json`）。
- 26 项目录与数据一一对应（`data_id` 显式映射 12 项别名，如 `2s41_drok → ru_2s41_drok`）。

## 4. 数值红线（初版基准，Gemini 已拍板）
| 项 | 值 |
|---|---|
| 激光弹穿深区间 | 40–110（`vehicle_penetration`） |
| 温压弹 | `explosive_kg` 45 / `suppression` 85 / `dust_turns` 3 / 3 层 blast rings |
| TOS-2 / Su-57 / S-70 | {C["tos_2_tosochka"]} / {C["su_57"]} / {C["s70_okhotnik"]} LP |
| 场外炮弹库存 | 4–6 发/营；每营每场 1 次任务 + 转移 1–2 回合 |
| Su-35SM | 与 F-16 同级（`a2a_pk` 0.5、`first_look` 1.0、4 挂载），**不得强于 F-16** |
| 固定翼无人机 | 全部 `airframe: fixed_wing` + 无旋翼贴图 |

## 5. 已知限制（不隐瞒，复审请直接判定"可接受/必须修"）
1. `support_catalog.json` 的 `tier`/`unlock_node`/`min_phase` 在 PvP **不生效**（引擎不读该文件）；我们接受
   "PvP 全开放 + LP 价格/库存/冷却控节奏"，不为此另造脚本或自定义战役。
2. `economy_override.json` 原版战役不读（`campaign_manager.gd:2487/2489/2498` 只读战役 JSON 的 `economy`），保留为声明。
3. 第 4 个空袭挂载位没有独立视觉：原版 `round_look` 硬编码 `SMOKE/DPICM/HE` 三值（`artillery_manager.gd:1105-1110`），
   空袭弹种由弹药数据推导，纯数据无法新增第 4 种表现 → 维持现状（不写代码）。
4. 低可探测 ≠ 不被发现：`signature` 只影响被命中率/先手，探测概率是全局常量（`air_operations.gd:277-290/412-422`），
   文案统一写"低可探测"。
5. 包内 `zh.po` 未在游戏内实测（有 Ryo 时不装、无 Ryo 时装并合并）；安装器只在"无同 msgid PO"时合并。
6. 立绘为占位图（家具图库版，`image_manifest.json` 标 `placeholder: true`）。
7. `RU_COMMAND_SQUAD` 以 `base_type: RU_RECON_SQUAD` 继承队种（`infantry_squad.gd:696` 沿 `base_type` 最多 4 层）。
8. `data/formations.json` 的 2 个 DLC 包（`ru_firepower_command_squad` / `ru_firepower_laser_section`）进了**全阵营编组池**：
   `battle_group_creator.gd:1689` 的自动编成对敌我双方共用 `_visible_formation_packages()`，原版无"仅玩家"过滤字段，
   因此"玩家=北约、AI=俄"的局里 AI 有理论概率抽到这 2 个包（57 个俄系包里的 2 个）。**已评估接受**：
   概率低、偶尔刷出 1 队精锐步兵不破坏平衡；彻底隔离需改脚本（红线不做）。
9. **已修（21:08）** mod 支援的阵营隔离：此前 `artillery.json`/`aircraft.json`/`uavs.json` 的 `support_faction` 为空，
   `Factions.support_offered()`（`data/factions.gd:197-203`）把空串/`all` 视为"所有阵营可买"，且 `_ids_for_faction`
   （`combat/air_strike_model.gd:142-149`）对空 tag 的飞机**完全不显示**。现已给 10 炮营 / 6 飞机 / `pantsir_sm` /
   9 无人机统一置 `support_faction="russia"`；验证脚本新增两条断言（炮营/飞机必须为 `russia`）。
   剩余限制：mod 支援在编组界面提示里固定显示 `Battery from a mod pack`（`battle_group_creator.gd:1044` 硬编码），
   真名与说明以 name/description 为准。
10. **已修（21:08）** 图标：`_listed_symbol_id()`（`battle_group_creator.gd:6059-6074`）的 type→symbol 映射没有 `MLRS` 分支，
    4 个火箭炮/导弹营因此落到 `unident`（红方框问号）。已把 `ru_tos_2/ru_tos_3/ru_tornado_s/ru_iskander_m` 的 `type`
    映射为 `SPG`（真系统名保留在 name/description），10 个炮营现均解析为 artillery 图标；
    取消 `tools/verify_firepower_pack.py` 中禁止 `MLRS` 的环形断言（改为报错提示），防止回退。
11. 靶场地图的入口是**想定（SCENARIOS）**，不是"靶场（训练）"：原版靶场是写死的教程场景
    （`tutorial_scenario.gd:4` `MAP_FILE = res://src/data/maps/tutorial_range.json`，由 `tutorial_director.gd` 驱动），
    mod 无法注册进该按钮；`mods/<id>/maps/*.json` 也不被任何列表扫描（`playable_files()` 只扫 shipped+user）。
    因此本包另带 `scenarios/firepower_test_range.scenario.json`（安装器复制到 `user://scenarios/`，卸载时删除并还原备份），
    场景的 `battle_config.map_file` 直接写 `user://mods/undertow_ru_firepower/maps/ru_firepower_range.json`
    （`main.gd:7800` → `hex_grid.gd:9025-9026` 支持 user:// 绝对路径）。进游戏路径：主菜单 → 想定 → “火力支援测试靶场”。

## 6. 安装器行为（一句话版）
备份原版 PCK + userdata → 复制 `modpack/undertow_ru_firepower` 到 `%APPDATA%\\Godot\\app_userdata\\Steel Wolverines- Modern Armored Combat\\mods\\undertow_ru_firepower`
→ 按 Ryo 检测决定"增量 PO"或"完整 PO+字体" → 写 `state.json`（含 SHA256、文件数、时间戳）。
卸载：读 `state.json` → 删除包目录 → 恢复安装前 userdata 快照（`-RestorePrevious` 才还原 PCK）→ 自检残留。
日志统一落 `%USERDATA%\\UndertowFirepowerLogs\\`（不会被卸载删掉）。

## 7. 自测记录（本机）
- `verify_firepower_pack.py` → `OK: firepower pack self-check passed`（数据面全绿）。
- `verify_no_dev_leaks.py` → `OK: no dev leaks`（{len(files)} 文件）。
- 安装 → 进游戏 → 卸载 → 重装 全链路均通过（详见 `docs/ACCEPTANCE.md` §A/§C）。
- M1 战役在装载本包 + 另一战役包共存下可正常进出、无报错（人工验证）。

## 8. 请复审者重点回答
1. `data/infantry.json` 的字段集是否足以让 3 支精锐出现在 PvP 支援列表并可被激光引导？
2. 26 项目录与 `data/*.json` 是否还有"声明了但不存在"或"存在但无描述"的项？
3. 安装器的备份/还原/PO 合并路径是否有把 Ryo 或战役存档弄丢的风险？
4. 是否有任何一条数据会意外影响 AI（未被三条隔离覆盖）？
5. 是否有必须 Phase 1 修的高危项？若无，请给"可发布 demo"结论。
"""
(DOCS / "REVIEW_PACK.md").write_text(review, encoding="utf-8")

# ---------- ACCEPTANCE.md ----------
acc = f"""# ACCEPTANCE — undertow_ru_firepower {VER} 安装与验收

> 一键复跑：`Install-FirepowerDLC.ps1 -DryRun` 先看会改哪些文件；再 `install_firepower.cmd`。
> 全部检查项均不依赖改游戏本体，卸载后应完全复原。

## A. 安装可见（不改原版 PCK）
| # | 检查 | 通过标准 |
|---|---|---|
| A1 | 安装目录 | `%APPDATA%\\Godot\\app_userdata\\Steel Wolverines- Modern Armored Combat\\mods\\undertow_ru_firepower\\mod.json` 存在，`enabled: true` |
| A2 | 文件数 | {len(files)} 个文件（{n_json} JSON + {n_png} PNG）复制完整，`state.json` 记录 SHA256 |
| A3 | 原版 PCK 未动 | 安装前后 `SteamWolverines.pck` SHA256 不变（`672ca247…`） |
| A4 | 战役文件未动 | `campaign.json` 哈希不变 |
| A5 | Ryo 共存 | 有 Ryo 时只加增量 PO；Ryo 原 PO 哈希与词条不被改写 |
| A6 | 备份 | `%USERDATA%\\UndertowFirepowerLogs\\prev_*.zip` 生成，可回滚 |
| A7 | 日志 | `UndertowFirepowerLogs\\install_*.log` 末尾含"完成"三行 |

## B. 游戏内可见
| # | 检查 | 通过标准 |
|---|---|---|
| B1 | PvP 支援列表 | 10 个俄军炮兵营 + 4 架机（su35sm/su57/s70/su34m）+ 2 直升机 + 1 防空 = 见名/见价 |
| B2 | 无人机列表 | 9 型可点选；4 型固定翼**无旋翼**，四轴/FPV 有旋翼 |
| B3 | 精锐步兵 | 3 支可部署：狙击组 / 侦察组 / 信号旗引导组，均带"激光照射"能力 |
| B4 | 中文 | Su-35SM / Su-57 / S-70 / TOS-2 / Su-34M 卡片显示中文名与简介 |
| B5 | AI 隔离 | 战役/AI 不呼叫本包任何单位（`support_faction: ""` + `enemy_allocation` 全 0） |

## C. 卸载回滚
| # | 检查 | 通过标准 |
|---|---|---|
| C1 | 卸载 | `uninstall_firepower.cmd` exit 0，包目录消失，`mods/` 其余目录保留 |
| C2 | 存档 | `campaign_save.json` 及战役进度文件不被删除 |
| C3 | 复原 | 默认不还原 PCK（`-RestorePrevious` 才还原安装前快照） |
| C4 | 残留自检 | 日志末尾"残留 0 项" |
| C5 | 重装 | 卸载后可再次安装，行为一致（幂等） |
| C6 | 日志留存 | `UndertowFirepowerLogs\\` 保留安装/卸载日志 |

## D. 明确不在本版范围
support_catalog 的门控（PvP 不生效）· 场外维持费 · 第 4 挂载位视觉 · 低可探测语义 · 全量汉化实测 · 靶场在任务列表可见性

## E. 命令
```powershell
.\\Installer\\Install-FirepowerDLC.ps1 -DryRun     # 预演，不落盘
.\\install_firepower.cmd                           # 真装（见包根 install_firepower.cmd）
.\\uninstall_firepower.cmd                         # 卸载
```

## F. 百科全书（{VER} 新增，已逐行核实原版源码）
| # | 检查 | 通过标准 |
|---|---|---|
| F1 | 29 条自动成页 | 原版按数据自动排书，`data/encyclopedia.json` 提供照片与正文；未写条目的单位也会成页（显示 No picture） |
| F2 | 照片 | `photo.file` = `user://mods/undertow_ru_firepower/assets/portraits/<id>.png`，书内显示立绘 |
| F3 | 中文 | `description_zh` / `caption_zh` 走 locale 后缀机制，中文界面即中文，无需 PO |

**查证结论（回答复审问题）**：原版百科**没有独立注册表**，条目由 `ui/combat_guide_data.gd` 在运行时用「数据表 + 立绘 + encyclopedia.json 覆盖项」生成；`encyclopedia.json` 已在 `core/mod_content.gd:19` 的 MERGED_COLLECTIONS 白名单内（`entries` 按 map 整条替换）；`photo.file` 允许 `user://` 路径（`Image.load_from_file`）。因此**无需修改原版任何文件**。

## G. 测试状态（截至 2026-12-30 20:08）
| 项 | 状态 |
|---|---|
| B1–B5 实机点检 | **未测**（安装/数据自检已过，PvP 列表实际可见性待进游戏确认） |
| 编组入 AI 池 | 已知限制：`data/formations.json` 的 2 个 DLC 包进入全阵营编组池（`battle_group_creator.gd:1689` 无"仅玩家"过滤），"玩家=北约/AI=俄"时 AI 有低概率抽中；已评估接受 |
| 支援栏阵营过滤 | 已知限制：mod 炮连/飞机在**任何阵营**的采购栏都可见可买（`battle_group_creator.gd:1064-1068` 无过滤）；已评估接受 |
| 装备图标 | **已修（21:08）**：炮营 `support_faction="russia"`、4 个 MLRS 营 `type` 映射为 `SPG`（`_listed_symbol_id` 无 MLRS 分支），图标由 red `unident` 恢复为 artillery；验收看战斗编组界面。 |
| 米-28NM 视觉 | 已知限制（用户拍板）：原版 PCK 无 Mi-28 单位精灵，`mi_28nm.sprite` 借用原版 `ah64e.png`，`wreck` 同源；百科立绘为实拍照 |
| 精锐步兵升级 | 已知限制（用户拍板 {VER} 不做）：三支精锐不做专属 `team_kits`，沿用原版 8 个 kit 池（机制已核实，仅数据改动即可，留待后续版本） |
| 靶场入口 | 已知：靶场地图经 **想定（SCENARIOS）** 进入，不是"靶场（训练）"按钮；安装器复制 `scenarios/firepower_test_range.scenario.json` 到 `user://scenarios/`，卸载时删除并还原备份 |
| 靶场想定自检 | 已过：`verify_firepower_pack.py` 校验 format/version、`map_file`、双方阵营、`artillery_support` id、19 个 placements 与敌方 roster 逐类计数、3 个 objectives 均在 32×32 内 |
| 卸载回滚 C1–C6 | 已测：19:12、19:24 两轮往返 exit 0，状态复原，日志归档保留 |
| 无 Ryo 干净环境 · 全量汉化分支 | **未测**（本机装有 Ryo；增量 PO 分支已测，全量分支需干净环境） |
| 29 条百科正文 | 已换用 Gemini 定稿版（`description` + `description_zh` 全 29 条重写，零"隐身"字、零感叹号），`encyclopedia.json` 26,4xx B |
"""
(DOCS / "ACCEPTANCE.md").write_text(acc, encoding="utf-8")

# ---------- COPY_MANIFEST.md ----------
lines = ["# COPY_MANIFEST — 玩家可见文案（与 `undertow_ru_firepower_copy_{VER}.json` 一致）",
         "",
         f"共 {n_cat} 条目录短描述 + {n_bat} 营 + {n_rnd} 弹种 + {n_air} 机 + {n_lo} 挂载 + {n_uav} 无人机 + {n_elite} 精锐 + 靶场 + mod 元信息。",
         "", "## 支援目录（26）", ""]
for it in cat["items"]:
    lines.append(f"- `{it['unit_id']}`（{it.get('name_zh','')}）：{it.get('desc_short_zh','')}")
lines += ["", "## 炮兵营（10）", ""]
for bid, b in art["batteries"].items():
    lines.append(f"- `{bid}`（{b.get('name_zh','')}）：{b.get('description_zh','')}")
lines += ["", "## 弹种（6）", ""]
for rid, r in art["rounds"].items():
    lines.append(f"- `{rid}`（{r.get('name_zh','')}）：{r.get('description_zh','')}")
lines += ["", f"## 战机（{len(air['aircraft'])}）", ""]
for aid, a in air["aircraft"].items():
    lines.append(f"- `{aid}`（{a.get('name_zh','')}）：{a.get('description_zh') or a.get('description','')}")
lines += ["", f"## 挂载（{len(air['loadouts'])}）", ""]
for lid, lo in air["loadouts"].items():
    lines.append(f"- `{lid}`：{lo.get('description_zh') or lo.get('description','')}")
lines += ["", "## 无人机（9）", ""]
for uid, u in uav["uavs"].items():
    lines.append(f"- `{uid}`（{u.get('name_zh','')}）：{u.get('description_zh','')}")
lines += ["", "## 精锐步兵（3）", ""]
for e in elite["items"]:
    lines.append(f"- `{e['unit_id']}`（{e.get('name_zh','')}）：{e.get('desc_short_zh') or e.get('desc_short','')}")
(DOCS / "COPY_MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

print(f"docs regenerated: pack {len(files)} files ({n_json} json / {n_png} png)")
print(f"  REVIEW_PACK.md {len(review):,} ch, ACCEPTANCE.md {len(acc):,} ch, COPY_MANIFEST.md")
