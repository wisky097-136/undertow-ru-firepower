# 安装与卸载 —— Undertow: Russian Firepower

> 包版本 `0.3.2`（`modpack/undertow_ru_firepower/mod.json`）。本模组是纯数据包，不改原版 PCK、不替换任何脚本。

## 1. 前置条件

| 项目 | 要求 | 说明 |
|---|---|---|
| 系统 | Windows 10 / 11 | 安装器是 `.cmd` + Windows PowerShell 脚本 |
| PowerShell | Windows PowerShell **5.1** | 脚本文件带 UTF-8 BOM，专为 5.1 写的；PowerShell 7（`pwsh`）**未验证** |
| 游戏 | Steel Wolverines - Modern Armored Combat **0.8.6.2** | 包针对该版本的 PCK 基线开发（PCK SHA256 `672ca2477191c13e37c0635970d7a06c7f0cbe872b9009eb8ce35b0329b4a5da`）；其他版本未验证 |
| 引擎 | Godot **4.5.1** | 游戏自带运行时，**玩家不需要安装 Godot**；这里只说明数据格式对应的引擎版本 |
| 权限 | 普通用户即可 | 只写 `%APPDATA%\Godot\app_userdata\...`，不需要管理员 |
| 磁盘 | 约 20 MiB 余量 | 包约 9.1 MiB，另需旧版快照（`prev_<时间戳>`）与日志空间 |
| 其他依赖 | 无 | 不需要 Python、不需要解包或改动 `*.pck` |

## 2. 安装步骤

1. 把发布 zip **解压到任意目录**（例如 `D:\mods\ru_firepower\`）。请先真正解压，不要在压缩包预览窗口里直接双击脚本。
2. 双击 **`安装火力包.cmd`**（或等价的 `install_firepower.cmd`）。
   它的内容是：
   ```
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Installer\Install-FirepowerDLC.ps1"
   ```
3. 也可以手动在 PowerShell 里执行（建议先加 `-DryRun` 空跑一遍）：

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\Installer\Install-FirepowerDLC.ps1 -DryRun
   powershell -NoProfile -ExecutionPolicy Bypass -File .\Installer\Install-FirepowerDLC.ps1
   ```
4. 进游戏 → 主菜单 → **想定（SCENARIOS）** → 选择 "**火力支援测试靶场**"。

安装器参数（`Install-FirepowerDLC.ps1`）：

| 参数 | 默认 | 作用 |
|---|---|---|
| `-UserDataDir` | 自动探测 | 手动指定 userdata 目录（多个候选时用 `campaign_save.json` 判定） |
| `-Version` | `0.2.0` | 只写进 `state.json` 供版本记录用，**不改变包内容** |
| `-Force` | 关 | 目录已存在时强制覆盖安装 |
| `-DryRun` | 关 | 只计算并打印计划，不写任何文件 |
| `-NoLocale` | 关 | 跳过语言文件步骤（只想用原版英文时） |
| `-Quiet` | 关 | 少打印 |

安装器实际做了什么（按脚本顺序）：

1. 定位 `%APPDATA%\Godot\app_userdata\Steel Wolverines- Modern Armored Combat`（或 `Steel Wolverines`），并用 `campaign_save.json` 校验。
2. 检测是否存在 Cpt-Ryo 中文包（见第 5 节），决定语言文件的 **incremental / full** 模式并打印。
3. 把现有 `mods\undertow_ru_firepower` 和想定快照到 `UndertowFirepowerBackup\prev_<时间戳>\`。
4. 用 `robocopy /E` 把 `modpack\undertow_ru_firepower\` 复制成 `mods\undertow_ru_firepower\`。
5. 按模式写 `mods\undertow_ru_firepower\locale\zh.po`（UTF-8 无 BOM，保留 PO 头）。
6. 复制 `scenarios\firepower_test_range.scenario.json` 到 `user://scenarios\`（先备份旧文件为 `*.bak`）。
7. 写 `UndertowFirepowerBackup\state.json`：版本、时间、语言模式、`previous` 快照名、**全量文件 SHA256**。
8. 写日志 `UndertowFirepowerLogs\install_<时间戳>.log`（中文，末尾有"完成"三行）。

## 3. 装到哪里

以 `%APPDATA%\Godot\app_userdata\Steel Wolverines- Modern Armored Combat\` 为根（下文简写为 `user://`）：

| 路径 | 内容 | 本机实测大小 |
|---|---|---|
| `user://mods\undertow_ru_firepower\` | 包本体（44 个文件） | 9,575,235 B |
| `user://mods\undertow_ru_firepower\locale\zh.po` | 本 DLC 的中文词条（129 条，仅 incremental/full 模式生成） | 约 3.2 KiB 级（PO 文本） |
| `user://scenarios\firepower_test_range.scenario.json` | 想定入口 | 7,141 B |
| `user://UndertowFirepowerBackup\state.json` | 安装记录 + 文件哈希 | — |
| `user://UndertowFirepowerBackup\prev_<时间戳>\` | 安装前的旧版快照（有旧版时） | 约 9.1 MiB |
| `user://UndertowFirepowerLogs\install_<时间戳>.log` | 安装日志 | — |

包本体文件构成：43 个（`data\` 11 个 JSON + `assets\portraits\` 29 张 PNG + `maps\` + `scenarios\` + `mod.json`）；安装后多一个 `locale\zh.po` 才是 44。

## 4. 卸载与回滚

双击 **`卸载火力包.cmd`**（或执行 `Installer\Uninstall-FirepowerDLC.ps1`）。脚本会：

1. 读 `state.json`，逐文件比对 SHA256，先报告"哪些文件被改过"。
2. 删除 `user://mods\undertow_ru_firepower\`。
3. 从 `user://scenarios\` 删除想定条目，并用 `scenario_prev_<时间戳>` 备份还原原文件。
4. 把 `state.json` 归档为 `UndertowFirepowerLogs\state_<时间戳>.json`，清理 `UndertowFirepowerBackup\`。
5. **只有加 `-RestorePrevious`** 才把 `prev_<时间戳>\` 还原成旧版包目录；否则直接删干净。
6. 检查 `mods\*firepower*` 残留，写 `uninstall_<时间戳>.log`（日志目录不删）。

手动回滚：`UndertowFirepowerBackup\prev_<时间戳>\` 里就是上一版包目录，直接拷回 `user://mods\` 即可。

安全边界：卸载器只动上面这些路径。**不会**碰原版 `*.pck`、`campaign.json`、`campaign_save.json`，也不动其他 mod（尤其是 Cpt-Ryo 的 `user://locale\zh.po`——实测大小与修改时间不变）。

## 5. 已装 Cpt-Ryo 汉化 / PvP 包时的增量行为

检测规则（`Get-RyoState`）：存在 `user://locale\zh.po`，或 `mods\*\mod.json` 里 `id` / `name` / `pack_id` 出现 `ryo`（不区分大小写）。

| 模式 | 触发条件 | 语言文件处理 |
|---|---|---|
| **incremental**（增量，实测路径） | 检测到 Ryo，或没有 `locale_base\zh_base.po` | 只把本 DLC 的 129 条词条写进 `mods\undertow_ru_firepower\locale\zh.po`，**保留 PO 头**（Content-Type / Language: zh / Plural-Forms 等），不改 Ryo 的任何文件 |
| **full**（全量） | 未检测到 Ryo 且存在 `locale_base\zh_base.po` | 先把 `zh_base.po` 与本 DLC 词条合并成同一个词库，再复制 `locale_base\zh.ttf → mods\...\locale\zh.ttf`、`zh-bold.ttf → zh-bold.ttf` |
| **跳过** | 加了 `-NoLocale` | 不生成任何语言文件 |

引擎侧依据：`core/po_catalogue.gd` 会扫描每个启用包的 `<包目录>/locale/`，加载其中的 `.po`，并用同样的目录解析 `<code>.ttf|.otf` 字体。所以增量模式只是"多一个词库来源"，与原版/他人汉化包天然共存。

> **注意**：本机只实测了 incremental 路径；**full（干净环境）分支未实测**。若你没有任何中文包，安装器会回退到 incremental 并在日志里给出警告。

## 6. 常见问题

**Q：PowerShell 报"禁止运行脚本" / 执行策略错误。**
用 `安装火力包.cmd`（内部已带 `-ExecutionPolicy Bypass`）；或在 PowerShell 里显式：
`powershell -NoProfile -ExecutionPolicy Bypass -File .\Installer\Install-FirepowerDLC.ps1`。
不要用普通 PowerShell 窗口直接 `.\Install-FirepowerDLC.ps1`。

**Q：路径带空格或中文。**
`.cmd` 用 `%~dp0` 自动加引号，通常没事；手动执行时给脚本路径加引号。目录层级不要过深。

**Q：游戏里没出现新条目。**
按顺序排查：① `mods\undertow_ru_firepower\mod.json` 的 `enabled` 是否为 `true`；② 包目录是否完整（`data\` 11 个 JSON、`assets\portraits\` 29 张 PNG）；③ 想定只能在主菜单 **SCENARIOS** 里看到，原版"靶场/训练"按钮是硬编码教程，不会列出 mod 地图；④ 支援列表按 LP 价格排序，10 个炮兵营 + 6 架飞机 + Pantsir-SM 都在"支援"页；⑤ 改动后重启游戏（百科与词库是启动时构建的）；⑥ 查 `UndertowFirepowerLogs\install_<时间戳>.log` 末尾三行是否"完成"。

**Q：界面还是英文。**
增量模式下本包只提供自己的 129 条词条，其余文本仍由原版/Ryo 词库提供；确认游戏语言选的是"中文"，且包目录下确实生成了 `locale\zh.po`。

**Q：日志在哪？**
`%APPDATA%\Godot\app_userdata\Steel Wolverines- Modern Armored Combat\UndertowFirepowerLogs\`，文件名 `install_<时间戳>.log` / `uninstall_<时间戳>.log`。

**Q：卸载后还有残留？**
正常路径会被删除；若你手动拷过文件，检查 `mods\` 下 `*firepower*` 目录、`scenarios\firepower_test_range.scenario.json*`（含 `.bak`）。日志目录是故意保留的。

**Q：能和创意工坊里的 PvP / 汉化包一起用吗？**
可以，只要彼此的 `mod id` 不同（本包是 `undertow_ru_firepower`）。语言文件走增量合并，原版会按包扫描。

**Q：`state.json` 里写的版本是 0.2.0，但界面说 0.3.2？**
`-Version` 参数只用于记录安装批次，默认值仍是 `0.2.0`；实际包版本看 `mod.json` 的 `version`（当前 `0.3.2`）。这不影响功能。
## 安装完成页的同作者推荐

安装成功后会弹出一张《西线暗潮》海报与 GitHub 按钮，这是同作者作品的推荐，不写入游戏文件。点「暂不查看」或右上角关闭即可；已安装《西线暗潮》时安装器会自动跳过。需要完全静默安装时加 `-NoPromo`。
