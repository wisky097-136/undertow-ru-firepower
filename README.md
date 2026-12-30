# Undertow: Russian Firepower（西线暗潮 · 俄军场外火力扩展）

《Steel Wolverines》的独立俄军火力 DLC 模组：26 件 2020–2026 现代俄军装备、独立一键安装器、完整中文本地化，**不改动原版 PCK 与战役文件**。

- 发布页 / 下载：[Releases](https://github.com/wisky097-136/undertow-ru-firepower/releases)
- 适用版本：Steel Wolverines 0.8.6.2（Godot 4.5.1）

## 包含内容

| 类别 | 数量 | 例子 |
|---|---|---|
| 场外炮兵连（support_catalog） | 10 | 2S43 Malva、2S44 Giatsint-K、2S35 Koalitsiya、TOS-2 Tosochka、Tornado-S |
| 固定翼 / 直升机 | 6 架 | Su-57、Su-35SM、S-70 Okhotnik、Su-34M（UMPK）、Mi-28NM、Ka-52M |
| 挂载方案 | 17 | 8× LMUR、16× Ataka、12× Vikhr、Kh-38/Kh-31/Kh-58、OFAB-500 等 |
| 无人机 | 9 | Orlan-30、Supercam S350、Forpost、Orion、Lancet-3M、Molniya-2、Italmas-54 等 |
| 防空 | 1 | Pantsir-SM |
| 精英步兵 | 3 队 | 「信号旗」狙击双人组、「格鲁乌」侦察班、「灯塔」旅指挥指示组 |
| 百科全书条目 | 29 | 全部带数据 + 照片位 + 中文正文 |

## 安装

1. 下载最新 Release 里的 `WESTERN_UNDERTOW_FIREPOWER_v0.2_*.zip` 并解压；
2. 双击 `安装火力包.cmd`（等价于 PowerShell 执行 `Installer\Install-FirepowerDLC.ps1`）；
3. 启动游戏 →【战斗编组】或遭遇战界面，俄军支援列表即可看到新增装备。

卸载：双击 `卸载火力包.cmd`，会把 `mods\undertow_ru_firepower` 与安装的靶场场景清理干净并恢复快照。

安装位置：`%APPDATA%\Godot\app_userdata\Steel Wolverines- Modern Armored Combat\mods\undertow_ru_firepower`

## 与汉化 / PvP 包共存

检测到 Cpt-Ryo 的 `locale\zh.po`（user-locale）时，安装器只写入本 DLC 增量词条，不覆盖其同 msgid 翻译；没有 Ryo 时安装完整 `zh.po` + 字体。
与 Cpt-Ryo 的 PvP 包可同级共存：两边都是独立 mod 目录，互不覆盖。

## 已知限制

- 激光制导炮弹（红土地-M2 等）会被单格烟雾硬性切断照射（原版机制，保留不改）；
- 无人机可能被轻武器击落（原版 AI 行为，数据上已下调被发现概率）；
- 我们新增的炮兵连/飞机在战役中的分阶段解锁尚未接入原版任务门控（纯 LP 定价门槛）；
- 立绘为游戏内截图，非官方模型渲染。

## 许可证

- 代码（Python/PowerShell）MIT：见 `LICENSE-CODE.txt`
- 数据与立绘：见 `LICENSE-ASSETS.txt`；游戏本体与素材版权归 Steel Wolverines 原开发方所有。

## 致谢

- **Cpt-Ryo**：PvP/汉化 mod 与中文字体资源，本 DLC 的增量汉化与其合并包兼容；
- Steel Wolverines 开发团队与 Godot 引擎；
- 本模组为社区作品，与原开发方无关。
