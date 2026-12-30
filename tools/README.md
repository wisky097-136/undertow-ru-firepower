# tools/ 目录说明

这里放的是**开发与发布用的脚本**，普通玩家不需要，也不用运行。按用途分三类。

## 一、构建与校验（发布流程必需，建议保留）

| 脚本 | 作用 |
|---|---|
| `build_firepower_modpack.py` | 由数据源生成 `modpack/undertow_ru_firepower/`（含 `generated_overlay.json`） |
| `build_demo_package.py` | 打成玩家用的安装包 zip（`WESTERN_UNDERTOW_FIREPOWER_v0.2_*.zip`） |
| `verify_firepower_pack.py` | 自检：26 项目录 / 10 炮兵连 / 6 机 / 17 挂载 / 29 立绘 / 26 经济键 / 百科键 / 编组 / mod.json modules |
| `verify_no_dev_leaks.py` | 发版前检查，确保 `dev_tools/` 之类不被打进 modpack |
| `rebuild_po.py` | 重建 `zh_dlc.po`（数据英文文案 → 中文词条，含武器/载弹名映射） |
| `gen_encyclopedia.py` | 生成 `encyclopedia.json` 条目骨架 |
| `prepare_firepower_images.py` | 立绘裁剪/缩放进 `assets/portraits/` |
| `build_range_scenario.py` / `build_showcase_range_map.py` | 生成支援测试靶场地图与 `firepower_test_range.scenario.json` |
| `gen_docs.py` | 重新生成 REVIEW_PACK / ACCEPTANCE / COPY_MANIFEST 等内部文档 |

## 二、复审过程用的一次性补丁（历史留档，社区可忽略）

每轮外部复审（Gemini）给出一批"改这几处"的意见后，我们用一个脚本集中改数据并带断言，避免手改漏项。这些脚本**只对当时的数据快照有效**，不要在新版本上重复执行。

`apply_round4.py`、`apply_round5.py`、`apply_round6.py`、`apply_round7.py`、`apply_review_fixes.py`、`apply_balance_v03.py`、`apply_gemini_copy.py`、`patch_round7.py`、`patch_dronecount_note.py`、`repair_po.py`、`p0_remap_templates.py`、`build_p0_fixes.py`、`build_round7_delta.py`

## 三、给复审方的打包器（内部流程，社区可忽略）

把源码/数据/原版摘录打包成带行号的复审 zip：

`bundle_code_review.py`、`bundle_full_review.py`、`bundle_incremental_review.py`、`bundle_round9_review.py`、`build_gemini_bundle.py`

## 想自己改数据的最小路径

1. 改 `modpack/undertow_ru_firepower/data/*.json`；
2. 跑 `python tools/verify_firepower_pack.py` 自检；
3. 跑 `python tools/rebuild_po.py` 重新生成中文词条（若改了英文 description；
4. 跑 `python tools/build_demo_package.py` 重新打包；
5. 用 `installer/Install-FirepowerDLC.ps1` 安装验证。
