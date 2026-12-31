# -*- coding: utf-8 -*-
"""打包 Round 7 增量复审包（给 Gemini 只发差异，不发全量 7 文件包）。

产物：桌面 firepower_v0.2_round7_delta_<stamp>.zip
结构：
  00_README_ROUND7.md          本轮改了什么/为什么/怎么验证（含文件:行号）
  01_changed_data/             7 个改动的 JSON（完整文件）
  02_changed_tools/            7 个改动/新增的脚本
  03_docs_installer/           docs 与安装器
  04_selfcheck.txt             verify + leaks 输出
  05_file_hashes.csv           每文件 sha256
"""
from __future__ import annotations

import datetime as dt
import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

﻿def _desktop() -> Path:
    r"""可见桌面：读注册表 User Shell Folders；本机桌面重定向到 OneDrive\Desktop。"""
    home = Path.home()
    try:
        import winreg
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
        ) as k:
            raw, _ = winreg.QueryValueEx(k, "Desktop")
            p = Path(str(raw).replace("%USERPROFILE%", str(home)))
            if p.is_dir():
                return p
    except Exception:
        pass
    od = home / "OneDrive" / "Desktop"
    if od.is_dir():
        return od
    return home / "Desktop"

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = _desktop()
PACK = ROOT / "modpack" / "undertow_ru_firepower"
PY = sys.executable

DATA_FILES = [
    "uavs.json",
    "encyclopedia.json",
    "aircraft.json",
    "support_catalog.json",
    "infantry.json",
    "elite_infantry_attachments.json",
    "artillery.json",
]
TOOL_FILES = [
    "apply_round7.py",
    "patch_round7.py",
    "patch_dronecount_note.py",
    "apply_balance_v03.py",
    "gen_docs.py",
    "build_gemini_bundle.py",
    "bundle_full_review.py",
]
DOC_FILES = [
    "locale/zh_dlc.po",
    "DECISIONS.md",
    "REVIEW_PACK.md",
    "COPY_MANIFEST.md",
    "ACCEPTANCE.md",
]

README = """# Round 7 增量复审包 — firepower v0.2

上一轮你（Gemini）全量复审给出的 4 条必改 + 5 条建议，已全部落地。本包只含**本轮改动的文件**，
不需要再读全量 7 文件包。每条改动都给了「文件 + 定位方式 + 改成什么 + 怎么验证」。

## 一、4 条必改

### 1. apply_balance_v03.py 非幂等（你指出的 `ammo[rid] += 2`）
- 文件：`02_changed_tools/apply_balance_v03.py`（第 75–95 行区域）
- 改法：删掉 `ammo[rid] += 2`，改为 `PRECISION_TARGET` 表 + `if ammo[rid] != want: ammo[rid] = want`。
  目标值（v0.3 定稿）：`ru_2s43_malva` KRASNOPOL_M2=6、`ru_2s44_giatsint_k`=6、`ru_2s35_koalitsiya`=5、
  `ru_tos_2` TOS_THERMOBARIC=8、`ru_tos_3`=6、`ru_tornado_s` 9M544=4、`ru_iskander_m` ISKANDER_M=3。
- 验证：连续跑两次，第二次 changes=0（相对第二次的 `log` 不再出现 ammo 变化）。

### 2. 305 中文重复拼接句
- 文件：`01_changed_data/aircraft.json` → `loadouts.mi28nm_lmur.description_zh`、
  `loadouts.ka52m_305.description_zh`
- 改法：整句重写为单一版本：“每架携带两枚产品-305 LMUR 与六枚 9K121 Vikhr……双机编队共四枚 305。”
  （旧版重复了 `每架两枚 305 与六枚 Vikhr，双机共四枚 305` 尾句）
- 连带：`03_docs_installer/locale/zh_dlc.po` 已由 `rebuild_po.py` 从 JSON 重新生成 → 104 条 / 23,944 B，
  你原来说的 :181 重复句已不存在。

### 3. uavs.json 三处图文打架
- `italmas_54`：`propulsion: "electric"` → **`"piston"`**（与单位简介 “Long-range piston…” 和
  `encyclopedia.json.entries.italmas_54` 的 “Piston-powered…” 一致）
- `kub_2e`：武器数据不动（`ammo_type HEAT / penetration 600 / explosive_kg 3.0`），重写
  `description` / `description_zh` 为：“聚能战斗部可击穿车体顶甲，但对正面复合装甲与加固工事收效有限”
- `molniya_2`：武器数据不动（`penetration 320`），简介改为：“RPG 系聚能战斗部可击穿车体顶甲，
  但反应装甲与复合装甲会削弱效果”；`encyclopedia.json` 里 “lacks the penetration required against
  modern MBT roofs” 一并改成 “can crack hull roofs, though ERA and composite arrays blunt it”
- 验证：`04_selfcheck.txt` 的 `verify_firepower_pack.py` exit=0（含 29 百科键一致性检查）。

### 4. 安装器增量 PO 缺文件头
- 文件：`03_docs_installer/Install-FirepowerDLC.ps1`（第 152–175 行区域）
- 改法：解析 `zh_dlc.po` 时区分 header 与 entries，`$dlcFull = $dlcHeader + "\\r\\n\\r\\n" + $dlcEntries`；
  增量模式写入的是**带 `Content-Type` / `Language: zh` 头部的合法 PO**，不再是裸词条。
- 验证：`zh_dlc.po` 头部 6 行为 msgid ""/msgstr ""/Content-Type/Language: zh/X-Language-Name/Plural-Forms；
  实机 B4 点检会重点确认中文生效。

## 二、5 条建议（已清）

| 项 | 处理 |
|---|---|
| `gen_docs.py` COPY_MANIFEST 错乱 | 计数改动态：战机（6）/挂载（16）/模块（8）；删掉 `[a.get(...)]` 的 Python 列表括号；三支精锐改用新增的 `desc_short` / `desc_short_zh` 字段，描述不再为空（见 `03_docs_installer/COPY_MANIFEST.md`） |
| 残留“隐身” | `support_catalog` 的 `s70_okhotnik` → “低可探测无人作战飞机”、`su_57` → “低可探测多用途”；`DECISIONS.md` D-003 整段改写（Su-35SM 改回 **4 挂载**、S-70 改 **1 挂 R-73M**、隐私语义改“低可探测”并没有 stealth 字段） |
| `REVIEW_PACK.md:13` 6 个模块 | 已改 8 个模块（生成器模板同步） |
| 复审指南 drone_count 注 | 两份生成器（`build_gemini_bundle.py` / `bundle_full_review.py`）红线后加注：`molniya_2` / `izdeliye_53` 是 3 机分队（`airframes: 3`），每次战斗损失 1 架，不是单机 3 条命 |
| infantry 中英口径 | `RU_COMMAND_SQUAD` 英文改 “brigade signals service”，与中文“旅指挥部直属”一致 |

## 三、请重点看这两点

1. `apply_balance_v03.py` 现在的幂等是否成立（连续跑两次）；
2. `Install-FirepowerDLC.ps1` 增量分支写出的 `zh.po` 头部是否完整、`$dlcFull` 的换行拼接在 PS 5.1 下是否正确。

其余改动都是文案/计数，`04_selfcheck.txt` 里 `verify` 与 `leaks` 均 exit=0。
"""


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return f"$ {' '.join(str(c) for c in cmd)}\nexit={p.returncode}\n{(p.stdout or '').strip()}\n{(p.stderr or '').strip()}\n"


def main() -> int:
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M")
    out = DESKTOP / f"firepower_v0.2_round7_delta_{stamp}.zip"
    hashes = []
    selfcheck = []
    selfcheck.append(run([PY, str(ROOT / "tools" / "verify_firepower_pack.py")]))
    selfcheck.append(run([PY, str(ROOT / "tools" / "verify_no_dev_leaks.py")]))

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("00_README_ROUND7.md", README)
        for name in DATA_FILES:
            src = PACK / "data" / name
            arc = f"01_changed_data/{name}"
            zf.write(src, arc)
            hashes.append((arc, sha256(src), src.stat().st_size))
        for name in TOOL_FILES:
            src = ROOT / "tools" / name
            arc = f"02_changed_tools/{name}"
            zf.write(src, arc)
            hashes.append((arc, sha256(src), src.stat().st_size))
        src = ROOT / "Installer" / "Install-FirepowerDLC.ps1"
        zf.write(src, "03_docs_installer/Install-FirepowerDLC.ps1")
        hashes.append(("03_docs_installer/Install-FirepowerDLC.ps1", sha256(src), src.stat().st_size))
        for name in DOC_FILES:
            src = ROOT / "docs" / name
            arc = f"03_docs_installer/{name}"
            zf.write(src, arc)
            hashes.append((arc, sha256(src), src.stat().st_size))
        zf.writestr("04_selfcheck.txt", "\n".join(selfcheck))
        csv = ["path,sha256,bytes"] + [f"{a},{b},{c}" for a, b, c in hashes]
        zf.writestr("05_file_hashes.csv", "\n".join(csv) + "\n")

    print(f"zip  : {out}")
    print(f"files: {len(hashes) + 3}  ({out.stat().st_size:,} B)")
    print(f"sha256: {sha256(out)}")
    for a, b, c in hashes:
        print(f"  {a:52s} {c:>10,} B  {b[:16]}…")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
