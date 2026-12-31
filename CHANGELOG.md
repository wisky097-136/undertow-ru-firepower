# 变更记录

版本号以 `modpack/undertow_ru_firepower/mod.json` 的 `version` 为准（当前 **0.3.2**）。
说明：**v0.2.0** 与 **v0.3.x** 有据可查（0.3.x 依据 `docs/DECISIONS.md`、`docs/TO_GEMINI_v031_ruling.md`、`docs/analysis/`）；0.2.1–0.2.4 之间没有逐版本留档，因此下面把"确定存在于当前 0.2.4 数据"的修复放在 0.2.4，并注明其版本归属**未验证**；凡未核实的都不写死。

## v0.3.2（2026-12-31，当前）

- **RBK-500 SPBE-D 近环回调（D-008）**：`loadouts.su35sm_rbk500_spbe.blast_rings` 只动第 2、3 环命中率，`vehicle_hit` **0.30 → 0.24**、**0.18 → 0.14**；首环 **0.34** 与 0.04 / 0.01 保持不动，`per_aircraft 8`、`cep_m 60`、`vehicle_penetration 88`、`vehicle_damage 80` 全部不变。
- **两条杠杆分界**：v0.3.1 的 A1+A2+A4 管"密度与架次"，v0.3.2 只回调"环值"；两版都未动 `artillery.json`、`uavs.json`，也未写 `vehicles.json`（整包从不写该文件）。
- **战报导出器 v3.4**（工具侧，不进包体）：空袭与直升机战果改为认领式回溯绑定（同回合多次波次不重复认领同一批记录）、步兵白名单补 `LLF Javelin Team` 一类、`[MISSION]` 阵营归一化、8 mm 误解析行移出穿深直方图改记"其他破片"。
- Release 标题即「v0.3.2 — RBK-500 近环回调（0.24 / 0.14）」，资产 `WESTERN_UNDERTOW_FIREPOWER_v0.3.2_20261231_1021.zip`。

## v0.3.1（2026-12-31）

- **航空末敏弹 A1+A2+A4 落地并冻结（D-007）**：改动仅限 `data/aircraft.json` 的 `loadouts.su35sm_rbk500_spbe` 与 `aircraft.su35sm`；三项按决策编号 A1 / A2 / A4 记录，数值以磁盘已落地值为准（不按旧版 Option 1 回改，也不叠加首环 0.34 → 0.44）。
  - A1 密度：`per_aircraft` **4 → 8**（每架次 8 个落点）。
  - A2 覆盖：`cep_m` **25 → 60**。
  - A4 架次 / 响应 / 价格：`sorties` **2 → 3**、`response_turns` **5 → 3**、`cost` **60**（不降价；`support_catalog.json` 的 `cost_lp` 与 `economy_override.json` 同步为 60，防止 45 实验值残留）。
  - 环值（ring 0 / 1 / 2）**0.34 / 0.30 / 0.18**（第 2 环 0.20 → 0.30、第 3 环 0.10 → 0.18，首环按拍板保持 0.34）；`vehicle_penetration 88`、`vehicle_damage 80` 不动。
- **百科文案**：`su35sm` 英文改为 eight RBK-500 dispensers / one hundred and twenty sensor-fuzed submunitions。
- **否决与暂缓**：B1 / B2 / B3（含在 `vehicles.json` 里把 2A72 换 3UBR11）全部否决，包边界写死"禁止写入或覆盖 `vehicles.json`"（D-006）；v0.4 四杠杆（A / B / C / D）全部 STANDBY。

## v0.3.0（2026-12-31）

- **26 项支援全面调价**：`support_catalog.json` 总价 1,217 → **1,046 LP**，总维护 166 → **126 LP**；三支精锐回调为 18 / 22 / 25 LP（合计 65）。价格与 `economy_override.json` 锁步，安装器照常合并。
- **阶段解锁提前**：`molniya-2`、`supercam-s350`、`italmas-54`、`kub-2E`、`lancet-3M`、`orlan-30`、`2S42 Lotos`、`Forpost-RU`、`2S44 Giatsint-K` 提前到 P1；`2S35 Koalitsiya-SV`、`Tornado-S`、`S-70` 提前到 P2。
- **Bug 修复**：Su-35SM / S-70 英文简介与 `_note` 的「three sorties」改为实际 2 架次；RBK-500 顶层 `vehicle_penetration`/`vehicle_damage` 与首圈倒挂、冗余 `id`、缺 `weapon` 字段修正；29 条百科 `photo.title` 去掉 “— reference photograph”；`Tornado-S` 名称改为 “Tornado-S 300mm MLRS” 并补末敏弹描述；`elite_infantry_attachments` 侦察组描述与 `infantry.json`（six-man）对齐；安装器增量中文 PO 保留头部（Content-Type / Language）。
- **BUG-01 复核不改**：`SENSOR_FUZED` 是引擎原生枚举（`combat/laser_guidance.gd:4`），原版 `SMART`/`BONUS` 同用，末敏弹保持该值。
- **战报导出器 v2**：修阵营归因与 `DESTROYED!` 解析（同一局重算：敌方 16 车 + 2 步兵，我方 7 车 + 1 班 + 1 架无人机）。
- 包规模：43 文件 / 9,574,579 B（安装后 44 文件）。

## v0.2.4

- **Su-57 挂载补齐 `weapon_groups`**：5 套挂载（R-77M、R-73、Kh-38、Kh-58UShK、OFAB-500）全部含 `weapon_groups`，修复"空 `weapon_groups`"导致的伤害/UI 异常。
- **Mi-28NM 反装甲挂载命名统一**：`8× 9M120 Ataka + 2A42 30 mm`（`weapon: "9M120 ATAKA"`），与 Ka-52M 的 `12× 9K121 Vikhr + 2A42 30 mm` 命名风格一致。
- **直升机架次 3 → 2**：Mi-28NM、Ka-52M 的 `sorties` 均为 `2`（更贴近原版同级空中单位，避免单架次无限刷）。
- **中文词条 129 条**：`locale/zh_dlc.po` 共 130 行 `msgid`（含 PO 头），即 129 条实际词条；安装器据此生成包内 `locale/zh.po`。
- 当前包规模：43 文件 / 9,546,577 B（安装后 44 文件 / 9,575,235 B，多出 `locale/zh.po`）。
- 内容：10 个炮兵营 + 6 种弹药 + 6 架飞机 + 17 套挂载 + 1 个场外防空 + 9 型无人机 + 3 支精锐步兵 + 29 条百科 + 29 张立绘 + 1 张独立靶场。

> 上述四项修复的**具体日期与所属版本边界**在 `docs/` 中没有记录（未验证）；这里是按当前数据状态核对的结果。

## v0.2.0（2026-12-30）

依据 `docs/PROGRESS_LEDGER.md`、`docs/REVIEW_PACK.md`、`docs/ACCEPTANCE.md`：

- **19:10** 首次完整装出：43 文件 / 9,546,577 B，与 payload 哈希一致。
- **19:12 / 19:24** 卸载与回滚验收 C1–C6 通过（删除包目录、还原想定、归档 `state.json`、残留检查）。
- **19:36（TC-11）** 补 `infantry.json`；`support_catalog` 26 项与数据 `data_id` 一一对应；Su-35SM 拉回与 F-16 同构（删除 `su35sm_r73`）；删除引擎不读的 `generated_overlay.json`、`showcase_range.json`；Gemini 起草的 70 条中文文案落地；生成人工审阅包。
- **21:21（TC-19）** Ka-52M / Mi-28NM 改为**纯产品-305 LMUR 挂载**（按 Cpt-Ryo 建议删除 `ka52m_vikhr_m`、`mi28nm_ataka`），挂载 16→14；修 3 个 bug：`support_faction` 空串导致全阵营可买、MLRS 类型无图标（改为 SPG）、呼号改为信号旗/格鲁乌/灯塔；PO 97 条。
- **21:27（TC-20）** 完整包 23,078,258 B；43 文件装出；incremental 语言模式；想定随包部署。
- **21:36（TC-21）** Orion 的 KAB-50 类型改正为 `guided_bomb`；UAV 每次打击消耗机体 → `drone_count: 2`；补回呼号；PO 96 条。
- **21:53（TC-22）** Ka-52M 改名 `Ka-52M Alligator (all-LMUR)` / `Ka-52M 短吻鳄（全 LMUR）` / `short: Ka-52M-305`，同步 aircraft / encyclopedia / support_catalog / `zh_dlc.po`；删除内部注解 `_note` / `_type_note`；PO 102 条 / 23,277 B；发布包 23,078,036 B（SHA `89EA6048…`）。
- **22:05（TC-23）** 安装器/卸载器全中文化（UTF-8 BOM，兼容 PowerShell 5.1），新增中文文件名入口 `安装火力包.cmd` / `卸载火力包.cmd`；校验脚本全绿；包 23,079,644 B / 56 文件。
- **22:09（TC-24）** 43 处玩家可见文案中文化、中文横幅、`mi_28nm.wreck` 深拷贝自 `ah64e.wreck`。
- **22:17（TC-26）** 明确 3 支精锐步兵不做专属 `team_kits`；米-28NM 继续借用阿帕奇贴图；`ACCEPTANCE` §G 补两条限制；最终包 23,079,868 B / 56 文件（SHA `D66B4DBC…`）。
- **22:27（TC-27）** 建立 GitHub 公开仓库 `https://github.com/wisky097-136/undertow-ru-firepower`，发布 Release **v0.2.0**，资产 `WESTERN_UNDERTOW_FIREPOWER_v0.2_20261230_2216.zip`（digest `d66b4dbc…9083fe`）。

## v0.1（无留档）

初始骨架：26 项目录、10 个炮兵营、6 架飞机、9 型无人机、3 支精锐步兵、29 条百科、安装器雏形。
更早（v0.1 之前）在 `russia_work` 里试做：3 个炮兵连共 4 种弹药，因"只有炮兵太单薄"转为 26 项目录方案。
该版本的日期、包体积与具体内容**无记录（未验证）**。

## 版本号备注

- 安装脚本参数 `-Version` 的默认值仍是 `0.2.0`，只用于写入 `state.json` 记录安装批次，不改变包内容；实际版本看 `mod.json`。
- 0.2.1–0.2.4 之间的具体改动、日期与发布资产**未留档**，后续会补。
## v0.3.3 安装器更新（2026-12-31）

- 安装完成后新增同作者作品推荐弹窗：600×800 海报 + GitHub 按钮；对方作品已安装时自动跳过；海报缺失时退回纯文字窗口；`-NoPromo` 可关闭。
- 数据层与 v0.3.3 首发逐字节一致（43 个文件），卸载脚本未改。
- 新增 `tools/post_update_smoke_check.py`：官方更新后的只读兼容性检查（白名单/ID/枚举/PO/数值）。
