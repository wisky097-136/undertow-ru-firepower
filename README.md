# 西线暗潮 · 俄军场外支援扩展 v0.2（demo）

《西线暗潮 / Steel Wolverines: Modern Armored Combat》0.8.6.2 的俄军场外支援扩展包。
纯数据 mod：不改动游戏本体 PCK，不需要脚本注入，安装/卸载可一键回滚。

## 内容

- **10 个俄军炮兵营**：2S19、2S19M2、2S7M、BM-27、TOS-2 等，含原版没有的温压弹与制导弹药
- **6 架固定翼/旋翼机**：Su-57、Su-35SM、Su-34M（UMPK）、Mi-28NM、Ka-52M（全 LMUR）、Pantsir-SM
- **9 种无人机**：Orlan-30、Supercam S350、Forpost、Orion、Molniya-2、Italmas、KUB-2E、Lancet-3M、S-70 猎人
- **3 支精锐步兵**：「信号旗」狙击双人组、「格鲁乌」侦察班、「灯塔」旅指挥指示组
- **29 条百科全书词条**（中文正文 + 立绘）、**想定条目「火力测试靶场」**
- 中文界面词条（检测到 Cpt-Ryo 中文包时自动走增量模式，不覆盖其词条）

## 安装

1. 下载 Release 里的 `WESTERN_UNDERTOW_FIREPOWER_v0.2_*.zip`
2. 解压到任意目录
3. 双击 **安装火力包.cmd**（或 `install_firepower.cmd`）
4. 启动游戏 → 战斗编组 / 遭遇战 → 俄军支援列表

卸载：双击 **卸载火力包.cmd**。安装器会自动快照并归档日志到 `user://UndertowFirepowerBackup/`、`user://UndertowFirepowerLogs/`。

## 已知限制

- 支援栏不按阵营过滤：任何一方都能在采购栏看到这些装备（原版 `battle_group_creator.gd` 无过滤）
- 2 个 DLC 编组会进入全阵营 AI 编组池，低概率刷出
- Mi-28NM 单位精灵借用原版 Apache 贴图（原版 PCK 无 Mi-28 单位精灵），百科立绘为实拍照
- 三支精锐不做专属 team_kits（沿用原版 8 个 kit 池）
- 解锁门控在 PvP 不生效（`ignore_campaign_unlocks`）

## 兼容性

- 游戏版本 0.8.6.2（Steam App ID 5112150）
- 与 Cpt-Ryo 中文包（Steam 创意工坊）共存：检测到即走增量本地化
- 与「西线暗潮 demo」战役包互不干扰，可同时安装

## 免责

非官方粉丝内容，需拥有正版游戏本体。部分美术资源（立绘、字体）来源为游戏官方 demo 包与 Noto 字体，版权归原作者所有；如权利人要求，将立即移除。