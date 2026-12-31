#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2026-12-31 拍板落地：A1+A2+A4 冻结为 v0.3.1，B/C/D 全部 STANDBY。

做三件事（幂等）：
  1. mod.json version -> 0.3.1
  2. encyclopedia su35sm 文案与 8 发放点/120 子弹药对齐
  3. docs/DECISIONS.md 追加 D-006 / D-007（边界拍板 + 78/88 闭关）
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\firepower_v02_work")
PACK = ROOT / "modpack" / "undertow_ru_firepower"
VERSION = "0.3.1"

DECISIONS = """
## D-006 包边界拍板（2026-12-31 09:22）
- 本包**严守场外火力包边界**：禁止写入/覆盖 `vehicles.json`，任何车辆面板改动一律拒绝。
- B1（2A72 换 3UBR11 95 mm）、B2、B3（强抬正甲）全部否决：既破史实，又仍挡不住 100 mm `MK258_30`/`DM33_30`，
  且整条记录替换会与原版后续车辆更新冲突。
- 结论：俄军步战强度的缺口，用**场外火力（末敏弹、温压、激光炮）遏制北约载具的进攻节奏**来补，不动车体数据。

## D-007 航空末敏弹 A 组冻结（v0.3.1）
- 拍板以磁盘已落地值为准，**不回改、不叠加旧版 Option 1**：
  `su35sm_rbk500_spbe`：`per_aircraft 8`、`cep_m 60`、`blast_rings[0/1/2].vehicle_hit 0.34/0.30/0.18`
  （环 0 保持 0.34，**不**抬到 0.44）；`su35sm`：`sorties 3`、`response_turns 3`、`cost 60`（不降价）。
- v0.4 预案（杠杆 A 其余项、B 价格与 `min_phase`、C 反步兵/`S-70` OFAB、D 无人机生存）继续 **STANDBY**，
  等一轮 v0.3.0+ 实测战报后再按决策树选档；若启用 B 杠杆，再单独评估 `su35sm.cost 60 -> 52`。
- 战报 78 mm vs 当前 88 mm 差异：0800 战报早于 `apply_spbe_fix2.py`（0828，环 0 78->88），属**版本时间差**，已确认关闭。
"""


def main() -> int:
    errors = []

    mod_p = PACK / "mod.json"
    mod = json.loads(mod_p.read_text(encoding="utf-8"))
    mod["version"] = VERSION
    mod_p.write_text(json.dumps(mod, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"mod.json version -> {VERSION}")

    enc_p = PACK / "data" / "encyclopedia.json"
    enc = json.loads(enc_p.read_text(encoding="utf-8"))
    e = enc["entries"]["su35sm"]
    en = e.get("description", "")
    zh = e.get("description_zh", "")
    if "four RBK-500 dispensers" in en:
        en = en.replace("four RBK-500 dispensers: sixty sensor-fuzed submunitions",
                        "eight RBK-500 dispensers: one hundred and twenty sensor-fuzed submunitions")
        en = en.replace("four RBK-500 dispensers", "eight RBK-500 dispensers")
    if "4 枚 RBK-500" in zh:
        zh = zh.replace("4 枚 RBK-500", "8 枚 RBK-500").replace("60 枚末敏子弹药", "120 枚末敏子弹药")
    if "four RBK-500" in en or "4 枚 RBK-500" in zh:
        errors.append("encyclopedia su35sm: 计数替换未完全生效")
    e["description"] = en
    if zh:
        e["description_zh"] = zh
    enc_p.write_text(json.dumps(enc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("encyclopedia su35sm -> 8 dispensers / 120 submunitions")

    dec_p = ROOT / "docs" / "DECISIONS.md"
    text = dec_p.read_text(encoding="utf-8")
    if "## D-006" not in text:
        text = text.rstrip() + "\n" + DECISIONS
        dec_p.write_text(text, encoding="utf-8")
        print("DECISIONS.md += D-006 / D-007")
    else:
        print("DECISIONS.md 已含 D-006，跳过")

    if errors:
        print("ERRORS:", "; ".join(errors))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
