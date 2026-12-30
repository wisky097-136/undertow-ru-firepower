# 数据字段参考 —— Undertow: Russian Firepower

字段名与包内 JSON 完全一致（`modpack/undertow_ru_firepower/data/`），数值为 **2026-12-31** 读取的当前值。
标记：**必填** = 该集合所有记录都有；**常见** = 多数记录有；**可选** = 仅个别记录有；`—` = 本包未使用。

## 1. aircraft（`data/aircraft.json` → `aircraft`，6 条）

| 字段 | 类型 | 说明 |
|---|---|---|
| `name` / `name_zh` | string | 英文名 / 中文名（支援卡片、百科标题） |
| `short` | string | 短名（编组界面） |
| `type` | string | 固定 `"AIR"` |
| `cost` | int | PvP 采购价（LP），60–105 |
| `flight` | int | 每次出击的飞行架数（本包全 `2`） |
| `sorties` | int | 可用架次（本包全 `2`） |
| `turnaround_turns` | int | 再次出动冷却（回合） |
| `response_turns` | int | 呼叫后到场的回合数 |
| `airframe` | string | `"fixed_wing"` / `"jets"`（Su-35SM/Su-57/S-70/Su-34M）/ `"rotary"`（Mi-28NM/Ka-52M） |
| `station_turns` | int | 留空回合（可选） |
| `shift_hexes` | int | 目标点可偏移格数（可选） |
| `standoff_km` / `standoff_attack` | float / bool | 防区外发射距离（可选） |
| `signature` | object | `{radar, ir}`，雷达/红外特征倍率；Su-57 为 `{0.22, 0.85}`，其余 1.0 |
| `countermeasures` | object | `{radar, ir, laser_beam}`，干扰/诱饵系数（可选；Su-57 `{0.3, 0.35}`） |
| `first_look` | float | 先手/态势系数（Su-57 1.8、S-70 1.65） |
| `callsigns` / `callsigns_native` | list | 呼号（英/俄） |
| `sprite` | string | 单位精灵（Mi-28NM 借 `ah64e`） |
| `length_m` / `sight_km` / `sound` | number/string | 尺寸、目视距离、音效（可选） |
| `rotor` | object | 直升机旋翼参数 `{type, blades, hub_px, centre_px, radius_px, rps, chord_px, tail_px, tail_half_px}`（仅直升机） |
| `loadouts` | list | 引用 `loadouts` 的键，顺序即挂载页顺序 |
| `fcr` | object | `{name, range_km, vehicles_only, mast}`（可选） |
| `wreck` | object | 残骸表现（Mi-28NM 深拷贝 `ah64e.wreck`） |
| `description` / `description_zh` | string | 简介 |
| `support_faction` | string | 固定 `"russia"`；**该字段必须显式写**，空串=所有阵营可买，空 tag 的飞机不显示 |
| `c2_net` / `rwr` / `self_defence` | any | 可选，本包基本未用 |

当前 6 架（`cost`/`sorties`/`turnaround`/`response`/`signature.radar`/`first_look`）：Su-35SM 80/2/4/5/1.0/1.0；Su-57 105/2/4/5/0.22/1.8；S-70 90/2/3/3/0.26/1.65；Su-34M(UMPK) 60/2/4/5/1.0/0.9；Mi-28NM 60/2/2/2/0.9/1.0；Ka-52M 70/2/2/2/0.9/1.0。

## 2. loadouts（`aircraft` 同文件 → `loadouts`，17 套）

| 字段 | 类型 | 说明 |
|---|---|---|
| `role` | string | 用途（打击/反装甲/防空压制/制空…） |
| `name` / `description` / `description_zh` | string | 展示名与说明 |
| `weapon` / `weapon_native` | string | 主武器名（英/俄） |
| `per_aircraft` | int | 每架携带数量 |
| `guidance` | string | 制导方式（`MISSILE / GUN`、`LASER`、`GPS`…） |
| `seeker` | string | 导引头（`eo`、`radar`、`ir`…） |
| `guided` | bool | 是否制导 |
| `profile` | string | 攻击剖面（可选） |
| `eta_mod` | int | 到场时间修正 |
| `attack_radius_hexes` | int | 攻击半径（格） |
| `weapon_groups` | list | **必填**：每组武器一个对象（见下）；缺这键会导致该挂载 UI/伤害异常 |
| `vehicle_penetration` / `vehicle_damage` | int | 对车辆穿深/伤害（无 `weapon_groups` 时的回落值） |
| `suppression` | int | 压制值 |
| `caliber_mm` / `warhead_kg` / `cep_m` / `dust_turns` | number | 口径/战斗部/散布/扬尘（可选） |
| `release_km` / `arm_range_km` / `arm_lethality` / `arm_pk` / `a2a_pk` | number | 投放距离、反辐射距离、杀伤、命中率（可选） |
| `blast_rings` | list | 爆炸分环（可选） |

`weapon_groups[]` 每个元素：

| 字段 | 说明 |
|---|---|
| `kind` | `missile` / `bomb` / `gun` / `rocket` |
| `name` / `ammo` | 武器名 / 弹药标识 |
| `count` / `per_engage` | 总携带 / 每次交战发射 |
| `seeker` / `guided` / `loal` | 导引头 / 是否制导 / 发射后锁定 |
| `range_km` | `[min, max]` |
| `top_attack` | 攻顶 |
| `caliber_mm` / `building_damage` / `vehicle_penetration` / `vehicle_damage` / `suppression` / `cep_m` | 弹道效果 |
| `blast_rings[]` | `{vehicle_hit, fragment_penetration, vehicle_damage, infantry_hit, infantry_damage, roof_hit}` |

例（`mi28nm_ataka16`）：`name: "8× 9M120 Ataka + 2A42 30 mm"`、`weapon: "9M120 ATAKA"`、`per_aircraft: 8`；
`mi28nm_lmur`：`"8× LMUR (izd. 305) + 2A42 30 mm"`，`guidance: "MISSILE / GUN"`、`seeker: "eo"`、`eta_mod: 0`、`attack_radius_hexes: 2`；
`ka52m_vikhr12`：`"12× 9K121 Vikhr + 2A42 30 mm"`。

## 3. artillery batteries（`data/artillery.json` → `batteries`，10 条）

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` / `name` / `name_zh` | string | 唯一 id / 英 / 中名 |
| `type` | string | `"SP MORTAR"` 或 `"SPG"`（**不要写 `"MLRS"`**：原版编组界面无 MLRS 分支，会显示未识别图标） |
| `side` | string | `"OPFOR"` |
| `support_faction` | string | `"russia"` |
| `guns` / `quick_guns` | int | 全量射数 / 快速反应射数 |
| `base_response_turns` | int | 基础响应回合（2–5） |
| `ammo` | object | `{弹药id: 携带发数}`，键必须在 `rounds` 里 |
| `cost` | int | LP 价格（20–100） |
| `caliber_mm` | int | 口径（82/120/152/220/300），同时影响弹着视觉缩放 |
| `dispersion_cep_m` / `signature` / `shoot_and_scoot` / `cb_fix_bonus` / `relocate_turns` / `digital_fire_control` | any | 精度、特征、打了就跑、反炮兵修正、转移回合、数字化火控（可选） |
| `description` / `description_zh` | string | 简介 |

当前 10 营：`ru_2s41_drok` 2S41（4 炮/2 回合/20 LP/82mm）、`ru_2s40_floks` 2S40（4/2/35/120）、`ru_2s42_lotos` 2S42（4/2/45/120）、`ru_2s43_malva` 2S43（6/2/50/152）、`ru_2s44_giatsint_k` 2S44（6/3/60/152）、`ru_2s35_koalitsiya` 2S35（6/2/75/152）、`ru_tos_2` TOS-2（3/3/55/220）、`ru_tos_3` TOS-3（3/3/60/220）、`ru_tornado_s` 旋风-S（3/3/75/300）、`ru_iskander_m` 伊斯坎德尔-M（1/5/100/300）。

## 4. rounds（同文件 → `rounds`，6 条）

| 字段 | 说明 |
|---|---|
| `id` / `code` / `name` / `name_zh` / `short` | 标识与展示名 |
| `shells_per_gun` | 每炮每次发射数（温压为 2） |
| `vehicle_penetration` / `vehicle_damage` | 穿深/伤害 |
| `suppression` / `dust_turns` | 压制 / 扬尘持续回合 |
| `guidance` / `guided_hit_chance` | 制导方式（`LASER`/`GPS`）/ 命中率 |
| `blast_rings` / `blast_as` / `ring_overrides` | 爆炸分环与覆盖 |
| `smoke_radius_hexes` / `smoke_turns` / `smoke_type` | 烟幕参数（仅供烟幕弹） |
| `explosive_kg` / `fill` / `cep_m` | 装药量 / 装填 / 散布 |

当前 6 种（穿深/伤害/命中率/压制/扬尘）：`HE_82` 82mm HE（18/30/—/26/2）、`KRASNOPOL_M2` 红土地-M2（105/85/0.82/30/—，激光制导）、`RU_THERMAL_SMOKE` 多光谱烟幕、`TOS_THERMOBARIC` 温压火箭弹（30/24/—/85/3，`shells_per_gun: 2`）、`9M544` 制导火箭弹（110/95/—/40/—，GPS）、`ISKANDER_M` 9M723 弹道导弹（110/120/—/55/—，GPS）。

## 5. area_air_defence（同文件，1 条）

`pantsir_sm`：`cost 65`、`guidance "radar"`、`emitter true`、`range_km 20.0`、`ceiling_km 12.0`、`pk 0.5`、`jet_pk_scale 0.35`、`helo_pk_scale 0.8`、`shots 3`、`missiles 24`、`lethality 0.7`、`reaction_s 4`、`salvo_s 2`、`missile_speed_ms 1000`、`arm_defence 0.25`、`standoff_km [9.0, -3.5]`。

## 6. uavs（`data/uavs.json` → `uavs`，9 条）

| 字段 | 说明 |
|---|---|
| `id` / `name` / `class` | `RECON` / `MALE_UCAV` / `LOITERING_MUNITION` |
| `airframe` / `propulsion` | 固定翼侦察全 `fixed_wing`；巡飞弹该字段为空 |
| `sprite_path` / `sprite_scale` | 原版精灵（`sprites/uav/orlan_10.png`、`sprites/lm/lancet.png`、`lm/switchblade_600.png`） |
| `drone_count` | 一次出击机体数 |
| `movement_range` | 航程（格） |
| `detection_rating` / `spotting_rating` / `identification_rating` | 探测/发现/识别 |
| `target_size_modifier` | 目标尺寸修正（负数=更难打） |
| `laser_designator` | 激光照射能力/时长（侦察型 100–110；Forpost/Orion 为空） |
| `offmap_support` | `{airframes, response_turns, cost, enemy_allocation{low,medium,high}}` |
| `has_thermal_sight` / `weapons` / `control_link` / `wind_sensitivity` / `altitude` / `min_altitude` / `animation_speed` / `sight_range` / `max_action_points` | 其余可选字段 |

当前 9 型（`drone_count`/`response_turns`/`detection`/`tsm`）：`supercam_s350` 1/1/0.36/-8（15 LP）、`orlan_30_dlc` 1/2/0.5/-6（30）、`forpost_ru` 1/2/0.5/-10（50）、`orion_ucav` 2/2/0.46/-10（60）、`molniya_2` 3/2/0.38/-12（15）、`kub_2e` 1/2/0.38/-12（28）、`lancet_3m` 1/2/0.38/-12（40）、`italmas_54` 1/2/0.38/-12（25）、`izdeliye_53` 3/2/0.38/-12（55）。`loiter_turns` 在全部记录中为空（未使用）。

## 7. infantry（`data/infantry.json` → `infantry`，3 条）

- `RU_SNIPER_PAIR`（Vympel Sniper Pair）与 `RU_RECON_SQUAD`（GRU Recon Squad）：**复用原版 id 整条替换**，只增加 `laser_designator`、`designate_ap`、`cost`。
- `RU_COMMAND_SQUAD`（Mayak Command Group）：新增记录，`base_type: "RU_RECON_SQUAD"`、`laser_designator: 120.0`、`designate_ap: 1`、`cost: 35`、`base_concealment: 65`、`sight_range: 34`、`kits: ["isr_drone"]`。
- 通用字段：`id/name/name_zh/faction/country/role/quality/max_soldiers/soldiers[]/soldier_positions[]/weapons{}/kits[]/sight_range/spotting_rating/identification_rating/target_size_modifier/base_concealment/cluster_radius/movement_range/max_action_points/has_thermal_sight/description/description_zh`。
- 激光接口复用原版 `designators.infantry`；不配专属 `team_kits`（v0.2 明确不做）。

## 8. encyclopedia.entries（`data/encyclopedia.json` → `entries`，29 条）

| 字段 | 说明 |
|---|---|
| 键 | = 数据 id（`su57`、`ru_2s43_malva`、`RU_RECON_SQUAD`）；键与数据 id 一致才会自动成页 |
| `page` | 分页/分组（本包为空串） |
| `photo` | `{file, caption, caption_zh, caption_pl, credit, license, source, title}`；`file` 用 `user://mods/undertow_ru_firepower/assets/portraits/<id>.png` |
| `description` / `description_zh` | 英文 / 中文词条正文 |

原版没有独立百科注册表：`ui/combat_guide_data.gd` 运行时用"单位数据 + 立绘 + `encyclopedia.json`"生成页面，因此纯数据即可新增 29 页。

## 9. support_catalog（`data/support_catalog.json`，引擎不读）

| 字段 | 说明 |
|---|---|
| `unit_id` | 目录键（部分与数据 id 不同，见别名表） |
| `name_zh` / `desc_short` / `desc_short_zh` | 中文名与短描述 |
| `tier` / `category` | `low/mid/high`；`mortar/sph_152/mlrs/fixed_wing/attack_heli/sam_offmap/isr_uav/loitering_fpv` |
| `cost_lp` / `upkeep_lp` / `vs_nato_cost_pct` | 价格与维持（LP 与数据 `cost` 同值） |
| `call_delay_delta` / `cooldown_delta` / `power_bonus_pct` / `ammo_bonus_pct` | 相对原版同类单位的调整 |
| `min_phase` / `unlock_node` / `vanilla_template_ref` | 解锁条件（**PvP 中不生效**） |
| `munition_guidance_type` / `laser_guided_eligible` / `precision_guided` | 弹药属性 |
| `data_id` / `implemented_as` / `data_layer` | 数据层映射（`implemented_as`：battery 10 / aircraft 6 / uav 5 / area_air_defence 1 / **空 4**） |
| `designator_field` / `laser_designation` / `recon_vision_delta_hex` / `recon_vision_tier` | 照射与侦察加成 |
| `role_archetype` / `blast_radius_delta_hex` / `blast_damage_mult` / thermobaric 相关 | 原型与弹道修正 |

统计：26 项，tier 低 5 / 中 11 / 高 10；`implemented_as` 为空的 4 项是 `molniya_2`、`italmas_54`、`lancet_3m`、`izdeliye_53`（数据不一致，未验证是否有意）。

别名（`unit_id` ≠ `data_id`）：`2s41_drok→ru_2s41_drok`、`2s40_floks→ru_2s40_floks`、`2s42_lotos→ru_2s42_lotos`、`2s43_malva→ru_2s43_malva`、`2s44_giatsint_k→ru_2s44_giatsint_k`、`2s35_koalitsiya→ru_2s35_koalitsiya`、`tos_2_tosochka→ru_tos_2`、`tos_3_drakon→ru_tos_3`、`tornado_s→ru_tornado_s`、`iskander_m→ru_iskander_m`、`su_57→su57`、`su_35sm→su35sm`。

内含 `doctrine_rules`（5 条）：对北约同类更便宜（-20%～-30% LP）、更快（呼叫/冷却 -1）、更强（+15%～+35% 威力/压制、+15%～+30% 弹药）、零新机制、UAV 分级侦察与激光。

## 10. economy_override（`data/economy_override.json`，引擎不读）

`schema_version: 1`、`mod_id`、`applies_to: "campaign.json -> economy（仅战役路径）"`、
`merge_rule: "add-only：只补齐缺失键，绝不覆盖目标文件已有键；卸载时按 merge_log 反向删除"`，
以及 `artillery_costs` / `artillery_upkeep` / `artillery_min_phase` 三张表，各 26 键（`cost 15–105`、`upkeep 2–13`、`min_phase 1–3`）。
原版战役只读 `campaign.json` 的 `economy`，所以它在当前版本是**声明性**文件。

## 11. 其他文件

- `formations.json` → `packages`（list，2 条）：`ru_firepower_command_squad`、`ru_firepower_laser_section`，`echelon: "SECTION"`、`faction: "russia"`、`platforms: ["RU_COMMAND_SQUAD"]`。
- `maps/ru_firepower_range.json`：`node_id: ru_firepower_range`、`size_km 3.2`、`meters_per_hex 100`、`entry_mode: "scenario"`。
- `scenarios/firepower_test_range.scenario.json`：`battle_config.map_file = "user://mods/undertow_ru_firepower/maps/ru_firepower_range.json"`。
- `image_manifest.json`：`{target_size: [640,360], count: 29, items: {id: url}}`，无 `placeholder` 字段（旧文档里"占位图"的说法已过期）。

## 12. 校验

- `tools/verify_firepower_pack.py`：mod.json、数据完整性、交叉引用（挂载/弹药/编组）、立绘尺寸全绿。
- `tools/verify_no_dev_leaks.py`：确认包内无开发残留。
- 本文件的数值均为脚本读取结果；除上面标注"未使用/未验证"处，未做主观推断。
