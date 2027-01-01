<!-- total-entry-nav:start -->

## 🚀 总入口 · 只看这一页

> **维护约定**：本区块是《俄军火力包》**唯一的链接入口**。公告、群消息、演示页、安装器完成页需要指路时，一律指回本页，不再各自维护版本号、资产名和下载直链。
> 发新版时**只改本区块的「当前版本」一行**（版本号 / 资产名 / 大小 / SHA256），其余链接全部自动跟随。

| 我想… | 去哪儿 |
|---|---|
| 🎯 **下载最新版（推荐）** | **[releases/latest](https://github.com/wisky097-136/undertow-ru-firepower/releases/latest)** |
| 📚 找旧版本 | [全部 Releases（v0.2.0 → v0.3.3 共 9 个）](https://github.com/wisky097-136/undertow-ru-firepower/releases) |
| 🔧 安装 / 卸载 / 回滚 | [INSTALL.md](https://github.com/wisky097-136/undertow-ru-firepower/blob/main/INSTALL.md) |
| 📝 看更新日志 | [CHANGELOG.md](https://github.com/wisky097-136/undertow-ru-firepower/blob/main/CHANGELOG.md) |
| 🐞 反馈问题 / 报 bug | [Issues](https://github.com/wisky097-136/undertow-ru-firepower/issues) |
| 🧩 自己接 mod / 查字段 | [MODDING.md](https://github.com/wisky097-136/undertow-ru-firepower/blob/main/MODDING.md) · [DATA_REFERENCE.md](https://github.com/wisky097-136/undertow-ru-firepower/blob/main/DATA_REFERENCE.md) |
| 🇨🇳 中文本地化 | [SteelWolverines-zh-CN](https://github.com/wisky097-136/SteelWolverines-zh-CN)（Cpt-Ryo 汉化的润色版；反馈仍请走上面主仓库 Issues） |
| 🙏 致谢 / 素材许可 | [CREDITS.md](https://github.com/wisky097-136/undertow-ru-firepower/blob/main/CREDITS.md) · [LICENSE-ASSETS.txt](https://github.com/wisky097-136/undertow-ru-firepower/blob/main/LICENSE-ASSETS.txt) · [LICENSE-CODE.txt](https://github.com/wisky097-136/undertow-ru-firepower/blob/main/LICENSE-CODE.txt) |

### 当前版本：**v0.3.3**

| 项目 | 内容 |
|---|---|
| 最新版下载 | <https://github.com/wisky097-136/undertow-ru-firepower/releases/latest> |
| 版本页 | <https://github.com/wisky097-136/undertow-ru-firepower/releases/tag/v0.3.3> |
| 资产文件 | `WESTERN_UNDERTOW_FIREPOWER_v0.3.3_20261231_1657.zip`（23,251,241 字节，约 22.2 MiB） |
| SHA256 | `627f9087f509758db04523a12c84b7ebe629f4de9f80b1e9b92a112f4f64eb92` |
| 直链（仅给脚本/镜像，**普通玩家别存**） | <https://github.com/wisky097-136/undertow-ru-firepower/releases/download/v0.3.3/WESTERN_UNDERTOW_FIREPOWER_v0.3.3_20261231_1657.zip> |

> 上面的直链带版本号，**发新版就失效**；请始终用 `releases/latest`，它会自动跳到最新一版。

### 安装三步（详见 [INSTALL.md](https://github.com/wisky097-136/undertow-ru-firepower/blob/main/INSTALL.md)）

1. 解压发布 zip 到**任意目录**（不要解压进游戏安装目录）。
2. 双击 **`安装火力包.cmd`**（等价：`install_firepower.cmd`）。
3. 进游戏 → 主菜单 → **想定（SCENARIOS）** → 「**火力支援测试靶场**」。

> 兼容 Steel Wolverines **0.8.6.2**；`replaces_base: false`，包内零脚本，卸载用 `uninstall_firepower.cmd`。

### 维护说明（给维护者，也是唯一的版本号出处）

1. **唯一入口 = 本页**：`https://github.com/wisky097-136/undertow-ru-firepower`。任何地方要写下载地址，就写 `releases/latest`，不写 `releases/tag/vX.Y.Z`、不写 `releases/download/...` 资产直链。
2. **发新版只改三处**：本区块「当前版本」表的版本号 / 资产名+大小 / SHA256；`CHANGELOG.md` 顶部新增一节；仓库 description 里的版本号。
3. **其余文档一律链本页**，不再各自复制版本号和附件大小——历史上 `demo-v0.1` 的说明在 7 个文件里写了 7 份，已经漂移成「Demo v0.2 / 5.1MB」，而实际是「Demo v0.3 / 17.8MB」。
4. ISSUES / 讨论：只用主仓库 Issues。本仓库无 wiki（`/wiki` 会跳回首页）、无 GitHub Pages、无 issue 模板，故本页不提供这些入口。

<!-- total-entry-nav:end -->

---

# Undertow: Russian Firepower ——《钢铁意志》俄军火力扩展包

一个给《Steel Wolverines - Modern Armored Combat》（玩家常称"钢铁意志"）用的**纯数据**俄军火力 mod：
26 个场外支援条目（炮兵营、固定翼、直升机、防空、无人机），加上 3 支带激光照射能力的精锐步兵、29 条中文百科、
29 张立绘、一张独立测试靶场，以及一个不碰原版 PCK 的独立安装器。

- mod id：`undertow_ru_firepower`
- 当前包版本：`0.3.3`（`modpack/undertow_ru_firepower/mod.json`）
- 目标游戏版本：Steel Wolverines **0.8.6.2**（原版 PCK 基线 SHA256 `672ca2477191c13e37c0635970d7a06c7f0cbe872b9009eb8ce35b0329b4a5da`）
- `replaces_base: false`，包内**零脚本**（没有任何 `.gd`/`.gdc`/`.pck` 替换或注入）
- 面向人群：想在 PvP / 遭遇战里用俄系火力打"图外支援 + 无人机照射 + 战机架次"的玩家；以及想照着接自己 mod 的模组作者

## 包含什么

| 内容 | 数量 | 说明 |
|---|---|---|
| 场外支援目录 | 26 项 | `data/support_catalog.json`：`tier` 低 5 / 中 11 / 高 10 |
| 炮兵连 | 10 个 | 82mm 自行迫击炮 → 152mm 自行火炮 → 220mm 温压 → 300mm 火箭炮/弹道导弹 |
| 制导弹药 | 6 种 | 含 `KRASNOPOL_M2`（激光制导）、`9M544`、`ISKANDER_M`、`TOS_THERMOBARIC` |
| 固定翼 / 直升机 | 6 架 | Su-35SM、Su-57、S-70"猎人"、Su-34M（UMPK）、Mi-28NM、Ka-52M |
| 挂载方案 | 17 套 | `data/aircraft.json` 的 `loadouts`；每架 2–5 套 |
| 场外防空 | 1 个 | Pantsir-SM（雷达 20 km、备弹 24 发） |
| 无人机 | 9 型 | 4 型固定翼侦察（Supercam S350 / Orlan-30 / Forpost-RU / Orion）+ 5 型巡飞弹 |
| 精锐步兵 | 3 支 | 狙击组、侦察组、"灯塔"指挥指示组；均带 `laser_designator` |
| 百科条目 | 29 条 | 26 项支援 + 3 支步兵，中英双语；原版会自动成页 |
| 立绘 | 29 张 | 640×360 PNG，`assets/portraits/` |
| 独立靶场 | 1 张 | 想定入口："火力支援测试靶场"（32×32 网格、纯沙盒无剧情） |

包本体：**43 个文件 / 9,546,577 字节（约 9.1 MiB）**；安装后 44 个文件（多一个生成的语言文件 `locale/zh.po`）。
数据文件都在 `data/` 下（11 个 JSON，共 169,711 字节），地图 `maps/ru_firepower_range.json`（95,203 字节），
想定 `scenarios/firepower_test_range.scenario.json`（7,141 字节）。

## 安装三步

1. 解压发布 zip 到任意目录（**不要**解压进游戏安装目录）。
2. 双击 **`安装火力包.cmd`**（等价：`install_firepower.cmd`；或 PowerShell 执行 `Installer\Install-FirepowerDLC.ps1`）。
3. 进游戏 → 主菜单 → **想定（SCENARIOS）** → "**火力支援测试靶场**"。

详细步骤、参数、卸载与回滚见 [INSTALL.md](INSTALL.md)。

## 和 Cpt-Ryo 的 PvP / 汉化包共存

本包**不改写** Cpt-Ryo 的创意工坊 mod，也不改写他放在 `user://locale/` 下的中文词库：

- 安装器会检测 `user://locale/zh.po` 或 `mods/*/mod.json` 里的 ryo 标识。
- **检测到 Ryo**：只把本 DLC 的 129 条词条写成 `<mods>/undertow_ru_firepower/locale/zh.po`（保留 PO 头，增量模式），
  完全不碰 Ryo 的 `zh.po`（实测安装后其大小与 mtime 不变）。
- **没检测到 Ryo**：走完整模式，把 `locale_base/zh_base.po` 与本 DLC 词条合并成一个词库，并复制 `zh.ttf` / `zh-bold.ttf`。
- 两种模式都只是"新增一个包的 locale 目录"，原版 `core/po_catalogue.gd` 会按包扫描 `.po` 和字体文件（源码核对，见 [MODDING.md](MODDING.md)）。

> 全量模式（无 Ryo 的干净环境）**未在本机实测**，见 [INSTALL.md](INSTALL.md) FAQ。

## 已知限制摘要

以下条目都能在 `docs/REVIEW_PACK.md`、`docs/ACCEPTANCE.md` 里找到原文，这里只做摘要：

1. `support_catalog.json` 的 `tier` / `unlock_node` / `min_phase` 在 PvP **不生效**（引擎不读该文件）；节奏靠 LP 价格、库存与冷却控制。
2. `economy_override.json` 原版战役**不读**（战役只读 `campaign.json` 的 `economy`），保留为声明性文件。
3. 第 4 种空袭挂载位没有独立视觉：原版 `_round_look()` 硬编码 `SMOKE/DPICM/HE` 三种，纯数据无法新增第四种表现。
4. "低可探测"只由 `signature` / `countermeasures` / `first_look` 承载，**降低的是被命中率与先手，不降低被发现概率**（探测是全局常量）。
5. `data/formations.json` 的 2 个 DLC 编组包进入**全阵营**编组池，AI 有低概率抽到（已评估接受，彻底隔离必须改脚本）。
6. mod 支援在编组界面固定显示 `Battery from a mod pack`（原版硬编码），真名以 `name` 为准。
7. 米-28NM 借用原版阿帕奇贴图与残骸（原版 PCK 无 Mi-28 单位精灵）。
8. 3 支精锐步兵不配专属 `team_kits`（v0.2 明确不做，沿用原版 kit 池）。
9. 靶场只能从**想定**进入，原版"靶场（训练）"按钮是写死的教程场景，mod 无法注册。
10. `data/image_manifest.json` 记录的立绘来源多为公开网络图片，逐张版权未核实，见 [LICENSE-ASSETS.txt](LICENSE-ASSETS.txt)。

## 截图占位

本目录暂未内置截图。若要补图，按下面命名放进 `docs/community/screenshots/`（README 里替换掉本段即可）：

| 文件名 | 内容 |
|---|---|
| `01-support-list.png` | PvP 编组界面的俄军支援列表（10 炮兵营 + 6 飞机 + Pantsir-SM） |
| `02-uav-list.png` | 9 型无人机列表（4 型固定翼无旋翼） |
| `03-encyclopedia-zh.png` | 中文百科页（29 条之一，带立绘） |
| `04-range.png` | "火力支援测试靶场"开局俯视图 |
| `05-installer.png` | 安装器控制台输出（中文日志） |

## 目录

| 文件 | 内容 |
|---|---|
| [INSTALL.md](INSTALL.md) | 前置条件、安装/卸载、参数、FAQ |
| [MODDING.md](MODDING.md) | 给模组作者：目录结构、合并规则、复用方式、冲突面 |
| [DATA_REFERENCE.md](DATA_REFERENCE.md) | 我们数据的字段表（aircraft / loadouts / artillery / uavs / infantry / encyclopedia / support_catalog / economy_override） |
| [CREDITS.md](CREDITS.md) | 致谢与免责声明 |
| [CHANGELOG.md](CHANGELOG.md) | v0.1 → v0.3.3 变更 |
| [LICENSE-CODE.txt](LICENSE-CODE.txt) | 代码/数据许可（MIT） |
| [LICENSE-ASSETS.txt](LICENSE-ASSETS.txt) | 美术与第三方素材说明 |

## 免责声明

本模组是非官方同人作品，**与 Steel Wolverines 的开发者、发行方无关**，也未获其背书。
使用前请备份存档；因使用本模组造成的存档、成就或联机问题，作者不承担责任。
