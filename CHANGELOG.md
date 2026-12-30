# 变更记录

版本号以 `modpack/undertow_ru_firepower/mod.json` 的 `version` 为准（当前 **0.2.4**）。
说明：`docs/` 里只有 **v0.2.0** 有完整时间线；0.2.1–0.2.4 之间没有逐版本留档，因此下面把"确定存在于当前 0.2.4 数据"的修复放在 0.2.4，并注明其版本归属**未验证**；凡未核实的都不写死。

## v0.2.4（当前）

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
