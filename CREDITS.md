# 致谢（CREDITS）

本模组是社区同人作品，**与 Steel Wolverines 的开发者、发行方无关**，也未获其授权或背书。
游戏与引擎的商标、版权归各自权利人所有。

## 特别感谢

### Cpt-Ryo

感谢 Cpt-Ryo 的 **PvP / 汉化 mod**：

- 本包的**增量汉化集成方式**（把词条作为独立包的 `locale/zh.po`、保留 PO 头、由引擎按包扫描合并）参考了 Cpt-Ryo 的中文包做法；
- 中文词库与字体资源的思路直接受益于他的 `zh.po`、`zh.ttf` / `zh-bold.ttf`（本机用户侧为 `zh.otf` / `zh-bold.otf`）方案；
- 我们在他的中文包**已安装时**走增量模式：只新增 `<mods>\undertow_ru_firepower\locale\zh.po`，**不改写、不复制、不删除**他的任何文件（实测安装后其文件大小与修改时间不变）；在无他的中文包时才走全量合并。

我们的合并/叠加包思路（多包按 id 叠加数据、百科与词库按包隔离）也受他的 mod 实践启发。

### Steel Wolverines 原开发者

感谢《Steel Wolverines - Modern Armored Combat》原开发团队（2026 版本线，游戏版本 0.8.6.2）。
本模组只读写 `user://` 下的数据，不使用、不修改、不重打包原版 `*.pck`。

### Godot 引擎

游戏基于 **Godot 4.5.1**（MIT 许可证）。本模组的数据格式与目录约定遵循 Godot 的 `user://` 资源路径规范。

### 数据与美术来源

- **立绘（29 张 640×360 PNG）**：来自公开网络图片（逐张来源与 URL 记录在 `data/image_manifest.json`，含 Wikimedia Commons 12 张、ZALA Aero 2 张，以及 Army Recognition、Janes、ROE.ru、United24、Frontliner、Britannica 等），由 `tools/prepare_firepower_images.py` 居中裁剪为 640×360；部分百科 `photo.credit` 记为 `UNDERTOW DEMO russia pack` / `source: reference screenshot`（参考游戏内/官方宣传截图）。**逐张版权与再分发许可未逐一核实**，详见 [LICENSE-ASSETS.txt](LICENSE-ASSETS.txt)。
- **百科文案**：中文词条部分由 AI 辅助起草、经人工校对（仓库 `docs/ENCYCLOPEDIA_COPY_REQUEST.md` 记录了定稿流程）。
- **数值设定**：参考原版同类单位（F-16、Pantsir、TOS 等）与公开资料，按"不强于原版同级单位"的红线自定。
- **字体**：全量模式下随包提供的 `zh.ttf` / `zh-bold.ttf` 版权属原字体作者（安装器文案称其为 Noto 字体；具体许可文本未随仓库附带，属未验证项）。
- **工具链**：Python + Pillow（立绘处理）、Python 标准库（打包/校验）、Windows PowerShell 5.1（安装器）。

## 制作

- 数据、安装器、构建与校验工具：本仓库维护者（`undertow_ru_firepower` 项目）。
- 如果你在本项目基础上改了自己的版本，欢迎在 README 里保留以上致谢。

## 第三方权利声明

若你是上述素材的权利人并认为本仓库的使用不妥，请在仓库提 issue 说明，我们会在核实后移除相关文件或补充署名/许可信息。
