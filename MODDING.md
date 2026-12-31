# MODDING —— 接入与复用指南

面向想照着写自己 mod、或想复用本包内容的其他模组作者。只写**我们实际验证过**的机制；引擎源码路径以反编译工程 `sw_work\russia_work\code\harness\gen_src\src\` 为准（不是游戏安装目录）。

## 1. mod 目录结构

```
mods\undertow_ru_firepower\
├── mod.json                 # 包元信息
├── data\                    # 10 个数据 JSON + 2 个非引擎文件（共 12 个文件里 11 个 JSON）
│   ├── aircraft.json        # aircraft / loadouts / area_air_defence
│   ├── artillery.json       # batteries / rounds
│   ├── uavs.json            # uavs
│   ├── infantry.json        # infantry（+ 原版同名字段的整条替换）
│   ├── encyclopedia.json    # entries
│   ├── formations.json      # packages
│   ├── support_catalog.json # 引擎不读，仅 PvP 本体的目录声明
│   ├── economy_override.json# 引擎不读，声明性经济表
│   ├── elite_infantry_attachments.json # 引擎不读
│   ├── generated_overlay.json          # 引擎不读
│   └── image_manifest.json             # 引擎不读（立绘来源清单）
├── maps\ru_firepower_range.json        # 靶场地图（想定里用 user:// 路径引用）
├── scenarios\firepower_test_range.scenario.json
├── assets\portraits\*.png              # 29 张 640×360 立绘
└── locale\zh.po                        # 安装器生成（129 条）
```

**关键约定**：引擎按**文件名**匹配白名单，不按 `mod.json` 里的模块声明。`data\infantry.json` 里放的是"infantry"这一顶层集合，文件名必须叫 `infantry.json`。

## 2. mod.json：引擎真正读什么

```json
{
  "id": "undertow_ru_firepower",
  "name": "Undertow: Russian Firepower",
  "version": "0.3.2",
  "enabled": true,
  "replaces_base": false,
  "description": "...", "description_zh": "...",
  "modules": [ {"id": "fixed_wing_family", "file": "data/aircraft.json"}, ... ]
}
```

- 引擎实际用到的是 `id`、`name`、`version`、`enabled`，以及包目录位置（`enabled_packs()`）。`enabled` 为 `false` 时整包跳过。
- `systems`（我们写成 `modules`）只在引擎里被读来**展示列表**，不参与数据加载；我们保留它是为了阅读清晰、以及给安装器/工具用。
- `replaces_base: false` 表示"叠加包"语义；本包不覆盖原版 PCK。

## 3. 数据文件合并规则（`data/mod_content.gd`）

- `MERGED_COLLECTIONS`（`mod_content.gd:10-22`）定义白名单：`vehicles.json{vehicles,ammunition,aps_systems,vehicle_kits}`、`infantry.json{infantry,small_arms,cuas_shotguns,team_kits}`、`ugvs.json{ugvs}`、`uavs.json{uavs}`、`artillery.json{batteries,rounds}`、`aircraft.json{aircraft,loadouts,area_air_defence}`、`factions.json{factions}`、`formations.json{packages}`、`encyclopedia.json{entries}`、`enemy_forces.json{templates}`、`infantry_legs.json{sprites}`（后三列是集合名；`{}` 内是顶层键，`map=True` 的按 id 建索引）。
- `read_data(path)`（`mod_content.gd:139-153`）：**只看文件名**是否在白名单里；在则遍历 `enabled_packs()`，对每个包调用 `read_pack_file(pack_id, 文件名)` 后 `merge_overlay` 叠加。
- `merge_overlay`（`mod_content.gd:184-221`）：
  - **map 集合**（带 id 的对象表）：`base[集合][id] = overlay 的整条记录`，**同 id 整条替换**，不会逐字段合并。
  - **list 集合**（`formations.packages` 这类数组）：按元素 `id` 查找，命中则替换整条，未命中则 **append**。
  - 每条进入的数据都会打上 `_mod_pack = <包 id>` 标记，便于运行时区分来源（引擎内部用）。
- 只读 `data\<文件名>`；`data\` 之外的文件（地图、想定、立绘、locale）由各自子系统按路径读取，见第 6 节。

## 4. 我们实际用到的顶层键与写法

| 文件 | 顶层键 | 我们的用法 |
|---|---|---|
| `aircraft.json` | `aircraft`(map) / `loadouts`(map) / `area_air_defence`(map) | 6 架飞机；17 套挂载；1 个 Pantsir-SM。挂载必须被某架 `aircraft[].loadouts` 列表引用才可见 |
| `artillery.json` | `batteries`(map) / `rounds`(map) | 10 个炮兵营 + 6 种弹药；营的 `ammo` 是 `弹药id:发数` 的 map，弹药 id 必须在 `rounds` 里 |
| `uavs.json` | `uavs`(map) | 9 型无人机；`sprite_path` 指向原版 `sprites/uav/...` 或 `sprites/lm/...` |
| `infantry.json` | `infantry`(map) + 可选 `small_arms` / `cuas_shotguns` / `team_kits` | 3 支精锐。前两支**复用原版 id** 做整条替换（`base_type` 继承原版队种），第三支是新增 |
| `encyclopedia.json` | `entries`(map) | 键 = 数据 id（`su57`、`ru_2s43_malva`、`RU_RECON_SQUAD`），29 条；原版运行时为"有数据的单位 + 有立绘的条目"自动成页 |
| `formations.json` | `packages`(list) | 2 个编组包；**注意会进入全阵营编组池**，AI 有低概率抽到 |
| `support_catalog.json` | `items`(list) 等 | 引擎**不读**；记录 26 项目录 / LP 价格 / 解锁节点，供 PvP 本体或后续版本消费 |
| `economy_override.json` | `artillery_costs/upkeep/min_phase` | 引擎**不读**；`merge_rule: "add-only"`，只补缺失键、绝不覆盖、卸载时按 `merge_log` 反向删 |

`mod.json` 里 `modules` 与上面文件的对应关系只是文档约定：`fixed_wing_family → data/aircraft.json`、`offmap_artillery_family → data/artillery.json`、`unmanned_family → data/uavs.json`、`ground_elite_infantry → data/elite_infantry_attachments.json`、`formations → data/formations.json`、`encyclopedia → data/encyclopedia.json`、`offmap_fire_support → data/support_catalog.json`、`pvp_economy → data/economy_override.json`。

## 5. 冲突面

- **同 id = 整条替换，不合并字段**。要改原版装备，就复制整条记录再改；只想加一个字段也要把整条写全。
- 会撞的东西：`aircraft.json`/`uavs.json`/`artillery.json`/`encyclopedia.json` 里与我们相同的 id（我们只用了 `RU_SNIPER_PAIR`、`RU_RECON_SQUAD` 这两个原版步兵 id，其余都是新 id）。
- 引用必须闭合：`aircraft[].loadouts[]` 的每个键都要在 `loadouts` 里；`batteries[].ammo` 的每个键都要在 `rounds` 里；`formations.packages[].platforms/composition` 里的 id 要真实存在。
- 多个 mod 同时改同一 id 时，加载顺序即覆盖顺序；本包不承诺与其他"改同 id"的包兼容。
- 立绘/词库不冲突：立绘按 `assets/portraits/<id>.png` 按包隔离；词库按包 `locale/` 目录隔离（见第 6 节）。

## 6. 立绘 / 百科 / 本地化怎么被原版读取

- **百科**：原版没有独立注册表，`ui/combat_guide_data.gd` 在运行时用"数据表 + 立绘 + `encyclopedia.json`"生成条目。`photo.file` 允许 `user://` 路径，所以我们直接写
  `user://mods/undertow_ru_firepower/assets/portraits/<id>.png`。给自己的 mod 用同样写法即可，**不需要改原版**。
- **词库**：`core/po_catalogue.gd` 的 `files()` 依次扫描 `res://locale/`、安装目录 locale、`user://locale/`、**每个启用包的 `<包目录>/locale/`**，收集 `.po`；`load_language` 按来源顺序合并（后者覆盖前者）。所以我们把 129 条词条放进包内 `locale\zh.po` 就能被识别，且不和 `user://locale\zh.po` 打架。
- **字体**：同一个 catalogue 的 `font_files(code)` 会在 `res://`、安装目录、`user://locale/`、包 `locale/` 里找 `<code>.ttf|.otf` 和 `<code>-bold.ttf|.otf`。**后找到的覆盖先找到的**——这是"包内带字体"能覆盖原版字体的原因，也是与别人字体冲突时会互相覆盖的原因。
- **地图/想定**：想定 `battle_config.map_file` 直接写绝对 `user://` 路径即可（我们在 `scenarios/firepower_test_range.scenario.json` 里指向 `user://mods/undertow_ru_firepower/maps/ru_firepower_range.json`）。地图加载器支持 `user://` 绝对路径，所以无需注册地图。

## 7. 复用我们的内容

欢迎复用，但请遵守 [LICENSE-ASSETS.txt](LICENSE-ASSETS.txt)：

- **立绘**：`assets/portraits/*.png`（640×360 PNG）。复制到 `你的包/assets/portraits/` 并在自己 `encyclopedia.json` 的 `photo.file` 指向自己的包路径；请在 README 注明来源。
- **百科文案**：`data/encyclopedia.json` 的 `description` / `description_zh`；采用 MIT 条款（见 LICENSE-CODE），保留出处即可。
- **本地化**：直接抄 `locale/zh.po` 的 msgid/msgstr 模式；注意 PO 头里 `Plural-Forms` 与编码声明要保留，否则部分语言会报错。
- **数据**：MIT，随意改；但数值平衡问题请自己负责，不要声称与本项目数值一致。

## 8. 反例（这些写了也没用）

- 往包里放 `data\support_catalog.json` 期望影响 PvP 节奏：引擎不加载它。
- 往包里放 `data\economy_override.json` 期望改战役经济：引擎不加载它，战役只读 `campaign.json` 的 `economy`。
- 期望给空袭加第 4 种挂载位的独立视觉：原版 `_round_look()` 只认 `SMOKE/DPICM/HE` 三种，纯数据做不到。
- 期望靠 `signature` 让飞机"不被发现"：`signature` 只参与被命中率/先手，探测概率是全局常量。
- 期望把 mod 地图挂到主菜单"靶场/训练"按钮：那是硬编码教程场景，mod 图只能进"想定（SCENARIOS）"。
