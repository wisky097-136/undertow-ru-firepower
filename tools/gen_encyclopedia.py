#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 data/encyclopedia.json（26 条，带立绘照片）+ docs/ENCYCLOPEDIA_COPY_REQUEST.md（给 Gemini 的撰稿规格）。

依据（原版 0.8.6.2 反编译源码，逐条有行号）：
- encyclopedia.json 顶层 { "_comment": str, "entries": { key: entry } }；entry 只读 photo/description/page/id
  （ui/combat_guide_data.gd:89-142；core/mod_content.gd:19 "encyclopedia.json": {"entries":"map"} 整条按键替换）。
- key 必须等于数据 id（vehicle/uav/ugv/artillery/aircraft 小写；infantry 大写）。
- 正文取 Localization.pick(own,"description")，没有才回退数据 description（combat_guide_data.gd:117/139）→ 百科正文整段替换数据描述。
- photo.file 非 res:// 时走 Image.load_from_file（core/mod_content.gd load_texture）；photo 为 null 显示 "No picture"。
- 章节由 family/class 推导（combat_guide_data.gd:28-35），百科字段不参与；无解锁逻辑。
- 支援类条目（炮营/飞机/防空/弹头）的数值表由 ui/support_dossier.gd 自动排版（:107-356），文案不要重复这些数字。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "modpack" / "undertow_ru_firepower"
D = PACK / "data"
VAN = Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\pck_extracted\src\data")
PHOTO_BASE = "user://mods/undertow_ru_firepower/assets/portraits"

cat = json.loads((D / "support_catalog.json").read_text(encoding="utf-8"))
art = json.loads((D / "artillery.json").read_text(encoding="utf-8"))
air = json.loads((D / "aircraft.json").read_text(encoding="utf-8"))
uav = json.loads((D / "uavs.json").read_text(encoding="utf-8"))
van_enc = json.loads((VAN / "encyclopedia.json").read_text(encoding="utf-8"))["entries"]

CHAPTER_TITLE = {
    "artillery": "Artillery and Mortars",
    "aircraft": "Combat Aircraft and Attack Helicopters",
    "air_defence": "Area Air Defence",
    "uav": "Unmanned Aircraft and Loitering Munitions",
    "infantry": "Infantry",
}

# 原版同章对照（人工指定，理由见“定位”一列；跨阵营对照用 ↔ 标注）
COUNTERPART = {
    "ru_2s41_drok":            ("rak_120 / m41d_120", "同章最近的原版 120 mm 与 81/82 mm 迫击炮营（都是轻、快、便宜）"),
    "ru_2s40_floks":           ("msta_152 / m119a3_105", "原版没有 82 mm 速射自动迫，只能对照“高射速小口径”与“152 榴”两端"),
    "ru_2s42_lotos":           ("vena_120", "原版唯一空降自行迫榴炮 2S31 Vena"),
    "ru_2s43_malva":           ("msta_152 / caesar_155", "轮式 152 自行榴：原版对应 CAESAR 的“轮式快速转移”思路，火力对应 2S19"),
    "ru_2s44_giatsint_k":      ("msta_152", "152 mm 牵引加农炮，原版无同型，对照 2S19 的射程与弹道"),
    "ru_2s35_koalitsiya":      ("koalitsiya_152", "同型：原版已有 2S35，我们只是把它做成可采购营"),
    "ru_tos_2":                ("msta_152 / krab_155", "原版没有温压炮；对照“近距离面压制”的极端化"),
    "ru_tos_3":                ("msta_152 / krab_155", "同上，轮式底盘、更远射程版"),
    "ru_tornado_s":            ("krab_155 / m109a7_155", "300 mm 火箭炮：原版只有 155 榴，量级对照即可"),
    "ru_iskander_m":           ("m109a7_155", "战役级弹道导弹，原版无同型，只作“射程天花板”对照"),
    "su35sm":                  ("su35", "同型升级：原版 Su-35 只有 R-77 制空，我们补成 CAP/CAS/SEAD 三用"),
    "su57":                    ("f35a_pl", "跨阵营对照：原版唯一的低可探测战机是波兰 F-35A"),
    "s70_okhotnik":            ("f35a_pl", "跨阵营对照：原版没有任何低可探测无人机"),
    "su_34m_umpk":             ("su34", "同型：原版 Su-34 只有对地/SEAD，我们加 UMPK 滑翔炸弹"),
    "mi_28nm":                 ("ah64e_pl / ka52m", "原版俄系攻击直升机只有 Ka-52；Mi-28NM 是“单旋翼+桅顶雷达”的另一条线"),
    "ka_52m_305":              ("ka52m", "同型：原版已有 Ka-52M + LMUR 挂载，我们做成可采购整机"),
    "pantsir_sm":              ("pantsir_s1", "同族：原版已有 Pantsir-S1"),
    "supercam_s350":           ("orlan_30", "原版俄系侦察无人机只有 Orlan-10/30，Supercam 是同级补充"),
    "orlan_30_dlc":            ("orlan_30", "同型（我们这版是可采购整机条目）"),
    "forpost_ru":              ("orlan_30", "中空长航时侦察，原版无同型，对照 Orlan-30 的“更远更久”"),
    "orion_ucav":              ("skyraider_r80d", "原版唯一察打一体是 Skyraider R80D，Orion 是更大的固定翼版本"),
    "molniya_2":               ("fpv_drone", "同档：原版廉价 FPV 消耗品"),
    "kub_2e":                  ("lancet_3", "巡飞弹：原版 Lancet-3 同族"),
    "lancet_3m":               ("lancet_3", "同型升级：更大战斗部/更远航程"),
    "italmas_54":              ("lancet_3 / warmate_loitering", "远程巡飞弹，原版无同射程型号"),
    "izdeliye_53":             ("lancet_3", "喷气动力巡飞弹，原版无同速型号"),
}


def resolve(item):
    did = item.get("data_id", item["unit_id"])
    if did in art.get("batteries", {}):
        return "artillery", art["batteries"][did]
    if did in air.get("aircraft", {}):
        return "aircraft", air["aircraft"][did]
    if did in air.get("area_air_defence", {}):
        return "air_defence", air["area_air_defence"][did]
    if did in uav.get("uavs", {}):
        return "uav", uav["uavs"][did]
    raise KeyError(did)


entries = {}
rows = []
for item in cat["items"]:
    uid = item["unit_id"]
    did = item.get("data_id", uid)          # 百科全书 key = 数据 id（data_id），不是目录 unit_id
    chapter, rec = resolve(item)
    name = rec.get("name") or item.get("name_zh") or uid
    name_zh = rec.get("name_zh") or item.get("name_zh") or ""
    en = rec.get("description") or rec.get("desc") or item.get("desc_short") or ""
    zh = rec.get("description_zh") or item.get("desc_short_zh") or ""
    entries[did] = {
        "photo": {
            "file": f"{PHOTO_BASE}/{uid}.png",
            "caption": name,
            "caption_zh": name_zh,
            "caption_pl": "",
            "credit": "UNDERTOW DEMO russia pack",
            "license": "used with permission",
            "source": "reference screenshot",
            "title": f"{name}",
        },
        "description": en,
        "description_zh": zh,
        "page": "",
        "id": did,
    }
    facts = []
    if chapter == "artillery":
        facts.append(f"{rec.get('caliber_mm')} mm / {rec.get('guns')} 门 / 散布 {rec.get('dispersion_cep_m')} m")
        facts.append("弹药 " + "、".join(f"{k}×{v}" for k, v in (rec.get("ammo") or {}).items()))
        facts.append(f"反炮兵信号 {rec.get('signature')} / 打了就跑 {rec.get('shoot_and_scoot')}")
    elif chapter == "aircraft":
        facts.append(f"编队 {rec.get('flight')} 架 / 出动 {rec.get('sorties')} 次 / 角色 {rec.get('type')}")
        facts.append("挂载 " + "、".join(rec.get("loadouts") or []))
        sig = rec.get("signature") or {}
        facts.append(f"信号 雷达{sig.get('radar')}/红外{sig.get('ir')}")
    elif chapter == "air_defence":
        facts.append(f"射程 {rec.get('range_km')} km / 导弹 {rec.get('missiles')} 发 / 单发杀伤 {rec.get('pk')}")
    else:
        facts.append(f"类别 {rec.get('class')} / 机动 {rec.get('max_action_points')} / 攻击距离 {rec.get('attack_range')}")
    cp, why = COUNTERPART.get(did, ("—", ""))
    rows.append(dict(uid=did, chapter=chapter, name=name, name_zh=name_zh,
                     tier=item.get("tier", ""), cost=item.get("cost_lp"),
                     facts=" · ".join(facts), en=en.strip(), zh=zh.strip(), cp=cp, why=why))

# ---- 3 支精锐步兵（数据在 infantry.json，key 用大写数据 id）----
inf = json.loads((D / "infantry.json").read_text(encoding="utf-8"))["infantry"]
ELITE_CP = {
    "RU_SNIPER_PAIR":   ("llf_sniper_team / pl_sniper_pair", "同角色：北约狙击双人组；我们把它做成 80 格激光指示手"),
    "RU_RECON_SQUAD":   ("llf_recon_team / pl_recon_patrol", "同角色：北约侦察组；我们给它 120 格激光指示"),
    "RU_COMMAND_SQUAD": ("llf_recon_team", "原版没有“指挥部激光组”；定位是 120 格最远一环 + 6 人指挥编组"),
}
for iid, rec in inf.items():
    en = rec.get("description") or ""
    zh = rec.get("description_zh") or ""
    name = rec.get("name") or iid
    entries[iid] = {
        "photo": {
            "file": f"{PHOTO_BASE}/{iid.lower()}.png",
            "caption": name,
            "caption_zh": rec.get("name_zh") or "",
            "caption_pl": "",
            "credit": "UNDERTOW DEMO russia pack",
            "license": "used with permission",
            "source": "reference screenshot",
            "title": f"{name}",
        },
        "description": en,
        "description_zh": zh,
        "page": "",
        "id": iid,
    }
    cp, why = ELITE_CP.get(iid, ("—", ""))
    facts = (f"{int(rec.get('max_soldiers') or 0)} 人 / 隐蔽 {rec.get('base_concealment')} / "
             f"视野 {rec.get('spotting_rating')} / 激光 {rec.get('laser_designator')} 格")
    rows.append(dict(uid=iid, chapter="infantry", name=name, name_zh=rec.get("name_zh") or "",
                     tier="mid", cost=rec.get("cost"), facts=facts,
                     en=en.strip(), zh=zh.strip(), cp=cp, why=why))

(D / "encyclopedia.json").write_text(
    json.dumps({"_comment": "Undertow: Russian Firepower — encyclopedia entries for the 26 DLC units. "
                            "Keys MUST equal the data ids; photos resolve via user:// for local mods.",
                "entries": entries}, ensure_ascii=False, indent="\t") + "\n", encoding="utf-8")

# ---------------------------------------------------------------- Gemini 撰稿需求
L = []
A = L.append
A("# 百科全书文案需求（undertow_ru_firepower v0.2）")
A("")
A("> 给 Gemini：这份文件把**原版百科的格式、原版正文的真实写法、我们的 26 件装备定位**全部写清楚。")
A("> 你的产出 = 26 条中文正文 + 26 句图注（英文可选）。不需要碰代码、JSON 结构或文件名。")
A("")
A("## 1. 原版百科的读取机制（已逐行核实，0.8.6.2）")
A("")
A("| 项 | 事实 | 源码 |")
A("|---|---|---|")
A("| 文件 | `src/data/encyclopedia.json`，`{ \"entries\": { <数据id>: {...} } }`，按键**整条替换** | `core/mod_content.gd:19` |")
A("| 条目字段 | 只读 4 个：`photo`(dict/null)、`description`(str)、`page`(别名)、`id` | `ui/combat_guide_data.gd:89-142` |")
A("| 正文来源 | `Localization.pick(entry,\"description\")`，缺省才回退数据 `description`；**整段替换，不追加** | 同上 :117 / :139 |")
A("| 照片 | `photo.file` 非 res:// 时走 `Image.load_from_file`（PNG 可用）；null 显示 \"No picture\" | `data/mod_content.gd` load_texture |")
A("| 章节 | 9 章由 family/class 自动推导，作者不能指定 | `ui/combat_guide_data.gd:28-35` |")
A("| 解锁 | 无。首局全书可见 | 全书无过滤逻辑 |")
A("| 数值表 | 支援类条目（炮营/飞机/防空/弹头）由代码自动排版，不来自文案 | `ui/support_dossier.gd:107-356` |")
A("| 中文 | `description_zh` 经 locale 后缀直接生效，**不需要写 PO** | `core/localization.gd` pick |")
A("")
A("## 2. 原版正文长什么样（真实条目，照这个水准和口吻写）")
A("")
A("**例 1｜F-35A（`f35a_pl`，正文 697 字符，全条有照片）**")
A("")
A("> The F-35A Lightning II is the conventional-runway version of the stealth fighter, flown on this front by two air forces. "
  "Poland bought 32 and calls them the F-35A Husarz; the U.S. Air Force flies its F-35As from RAF Lakenheath in England with the 48th Fighter Wing. "
  "Both carry their weapons inside the airframe to keep its radar signature low, so a pair can fly fighter cover with AMRAAMs, drop GPS-guided munitions, "
  "or hunt radars with anti-radiation missiles — one airframe, three jobs.")
A("")
A("**例 2｜JLTV CROWS（`jltv_crows`，565 字符）**")
A("")
A("> M1278 JLTV Heavy Guns Carrier with an M153 CROWS remote weapon station and an M2 .50 cal heavy machine gun; the gunner fights from under armor through "
  "a stabilized day/thermal sight. Driver, commander and gunner leave one seat for a passenger. The U.S. Army fields it as the JLTV M2 CROWS. "
  "Lithuania, whose some 500 JLTVs are the largest fleet outside the United States, fields it as the JLTV RWS, …")
A("")
A("**例 3｜照片图注（`k9_155`，英/波双语 + credit）**")
A("")
A("> caption: \"A Polish Army K9 155 mm self-propelled howitzer fires during a live-fire demonstration at Bemowo Piskie.\"")
A("> credit: \"U.S. Army photo by …\"")
A("")
A("**从这三条能总结出的原版写法（务必照做）**")
A("")
A("1. **整体军事志书口吻**，第三人称，像 Jane's / 部队情报通报，不像游戏说明。")
A("2. **允许写真实世界事实**：采购数量、部队番号、基地、绰号、改进型。这正是原版在做的事。")
A("3. **一句定性 → 一到两句用法/能力 → 一句局限**，通常 3–4 句。")
A("4. **绝不写**参数数字堆（参数表自动排版）、不写“回合/AP/卡片/AI/模组/解锁”。")
A("5. 原版大量条目（如 bmp_2m、bmp_2）正文是**空的**，只有照片——所以正文质量完全取决于你写得好不好，写空也不报错。")
A("")
A("**书页实际版式（以炮营为例）**")
A("")
A("```")
A("┌ 标题：2S43 Malva 152 mm            ← 数据 name（自动）")
A("├ 类型：Off-map artillery battery    ← 自动")
A("├ [照片] + 图注                      ← 你写的 caption_zh")
A("├ 正文一段                          ← 你写的 description_zh（整段替换）")
A("├ // FIRE SUPPORT PROFILE           ← 自动：口径/门数/弹药库存")
A("├ // BATTERY                        ← 自动")
A("├ // RESPONSE (TURNS…)              ← 自动：4 档反应回合")
A("├ // ACCURACY (CEP)                 ← 自动：5 档散布")
A("└ // SURVIVABILITY                  ← 自动：反炮兵信号/打了就跑/转移")
A("```")
A("")
A("## 3. 我们 26 件装备的定位与对标（写文案的核心依据）")
A("")
A("> “对标”= 原版百科里最接近的条目（同章、同角色或同型）。写文案时可以对照它说明强弱，**但只能写数据支持的差异**。")
A("")
A("| # | 数据 id | 章 | 我方装备 | 原版对标 | 定位/差异化说明 | 采购 |")
A("|---|---|---|---|---|---|---|")
for i, r in enumerate(rows, 1):
    A(f"| {i} | `{r['uid']}` | {r['chapter']} | {r['name_zh'] or r['name']} | {r['cp']} | {r['why']} | {r['cost']} LP |")
A("")
A("**三句话的写法（按章给模板）**")
A("")
A("- **炮兵**：①什么底盘/口径/定位 → ②在什么战况下被呼叫（快速反应？面压制？反炮兵？）→ ③代价（生存性差/弹种单一/威力不足/需要观察员）。")
A("- **战机**：①什么部队、什么编队 → ②能干什么（制空/对地/SEAD 组合）→ ③局限（无低可探测、怕密集防空、反应慢）。")
A("- **防空**：①什么系统、什么拦截层级 → ②对哪类目标致命（巡航导弹/打击机/直升机）→ ③盲区（低空、饱和、反辐射导弹）。")
A("- **无人机**：①什么类别（侦察/巡飞/FPV）→ ②怎么用（发现即打？消耗品？）→ ③脆弱点（电子战、防空、续航）。")
A("")
A("## 4. 逐条事实底稿（写文案只准用这些数字）")
A("")
for i, r in enumerate(rows, 1):
    A(f"### {i}. `{r['uid']}` — {r['name']} / {r['name_zh']}")
    A("")
    A(f"- 章节：{CHAPTER_TITLE[r['chapter']]}（`{r['chapter']}`）· 档位 {r['tier']} · 采购 {r['cost']} LP")
    A(f"- 关键数据：{r['facts']}")
    A(f"- 原版对标：`{r['cp']}` — {r['why']}")
    A(f"- 英文草稿：{r['en']}")
    A(f"- 中文草稿：{r['zh']}")
    A("")
A("## 5. 交付格式")
A("")
A("```json")
A("{")
A('  "ru_2s43_malva": {')
A('    "description_zh": "80–140 字正文……",')
A('    "caption_zh": "18 字以内图注",')
A('    "description_en": "optional 40-70 word English prose."')
A("  }")
A("}")
A("```")
A("")
A("只给要改写的键；漏掉的保留现有文案；必须是合法 JSON。")
A("")
A("## 6. 我们这边已就绪（你不用管）")
A("")
A("- `data/encyclopedia.json` 已生成 26 条：key = 数据 id，`photo.file` 指向 `user://mods/undertow_ru_firepower/assets/portraits/<id>.png`，中英草稿已填。")
A("- 你交回后我们只替换 `description_zh` / `caption_zh`（可选 `description_en`），photo 七键不动。")
A("- 26 张立绘已是最终尺寸（640×360 PNG），不需要再处理图片。")

req = ROOT / "docs" / "ENCYCLOPEDIA_COPY_REQUEST.md"
req.parent.mkdir(parents=True, exist_ok=True)
req.write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"encyclopedia.json: {len(entries)} entries, {(D / 'encyclopedia.json').stat().st_size:,} B")
print(f"copy request     : {req.stat().st_size:,} B")
