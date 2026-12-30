# -*- coding: utf-8 -*-
"""Round 7 — 修工具与文档侧的脚本（幂等化 / 文档生成 / 安装器 PO 头 / 复审指南注记）。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
log = []


def patch(rel, pairs):
    p = ROOT / rel
    text = p.read_text(encoding="utf-8")
    for old, new in pairs:
        assert old in text, f"{rel}: snippet not found:\n{old[:120]}"
        text = text.replace(old, new, 1)
    p.write_text(text, encoding="utf-8")
    log.append(f"patched {rel}")


# ---- 1. apply_balance_v03.py：精确弹药改绝对目标值（幂等） -----------------
patch("tools/apply_balance_v03.py", [
    (
        """for bid, b in art["batteries"].items():
    ammo = b.get("ammo") or {}
    for rid in list(ammo):
        if rid in PRECISION:
            log.append(f"{bid}: {rid} {ammo[rid]} -> {ammo[rid] + 2}")
            ammo[rid] += 2
""",
        """# 绝对值而非 +=，脚本可任意重跑（v0.3 定稿值）
PRECISION_TARGET = {
    ("ru_2s43_malva", "KRASNOPOL_M2"): 6,
    ("ru_2s44_giatsint_k", "KRASNOPOL_M2"): 6,
    ("ru_2s35_koalitsiya", "KRASNOPOL_M2"): 5,
    ("ru_tos_2", "TOS_THERMOBARIC"): 8,
    ("ru_tos_3", "TOS_THERMOBARIC"): 6,
    ("ru_tornado_s", "9M544"): 4,
    ("ru_iskander_m", "ISKANDER_M"): 3,
}
for bid, b in art["batteries"].items():
    ammo = b.get("ammo") or {}
    for rid in list(ammo):
        want = PRECISION_TARGET.get((bid, rid))
        if want is not None and ammo[rid] != want:
            log.append(f"{bid}: {rid} {ammo[rid]} -> {want}")
            ammo[rid] = want
""",
    ),
])

# ---- 2. gen_docs.py：COPY_MANIFEST 计数/方括号/精锐空描述 -----------------
patch("tools/gen_docs.py", [
    (
        "| `mod.json` | 6 个模块声明 | 是（模块→data 路径） |",
        "| `mod.json` | 8 个模块声明 | 是（模块→data 路径） |",
    ),
    (
        'lines += ["", "## 战机（3）", ""]',
        'lines += ["", f"## 战机（{len(air[\'aircraft\'])}）", ""]',
    ),
    (
        """    lines.append(f"- `{aid}`（{a.get('name_zh','')}）：{[a.get('description_zh','')]}")""",
        """    lines.append(f"- `{aid}`（{a.get('name_zh','')}）：{a.get('description_zh') or a.get('description','')}")""",
    ),
    (
        'lines += ["", "## 挂载（11）", ""]',
        'lines += ["", f"## 挂载（{len(air[\'loadouts\'])}）", ""]',
    ),
    (
        """    if lid.startswith(("su35sm_", "su57_", "s70_")):
        lines.append(f"- `{lid}`：{lo.get('description_zh','')}")""",
        """    lines.append(f"- `{lid}`：{lo.get('description_zh') or lo.get('description','')}")""",
    ),
    (
        """    lines.append(f"- `{e['unit_id']}`（{e.get('name_zh','')}）：{e.get('description_zh','')}")""",
        """    lines.append(f"- `{e['unit_id']}`（{e.get('name_zh','')}）：{e.get('desc_short_zh') or e.get('desc_short','')}")""",
    ),
])

# ---- 3. DECISIONS.md：去"隐身"字样、Su-35SM 改 4 挂载 ---------------------
patch("docs/DECISIONS.md", [
    (
        "- Su-35SM：对标 F-16（cost 80 / sorties 2 / 5 挂载，含 Kh-31P SEAD），俄味增量仅 OFAB-500 cep 18 + suppression 22。",
        "- Su-35SM：对标 F-16（cost 80 / sorties 2 / 4 挂载，含 Kh-31P SEAD），俄味增量仅 OFAB-500 cep 18 + suppression 22。",
    ),
    (
        "- Su-57：隐身多用途（cost 105 / sig 0.22 / first_look 1.8），4 挂：R-77M 制空、R-73 格斗、Kh-38ME 精确对地、**Kh-58UShK 反辐射（2 发）**。",
        "- Su-57：低可探测多用途（cost 105 / sig 0.22 / first_look 1.8），4 挂：R-77M 制空、R-73 格斗、Kh-38ME 精确对地、**Kh-58UShK 反辐射（2 发）**。",
    ),
    (
        "- S-70 Okhotnik：无人隐身僚机（cost 90 / sorties 2 / response 3 / turnaround 3 / sig 0.26 / first_look 1.65），2 挂：R-77M、KAB-500Kr；**不能当激光引导手**。",
        "- S-70 Okhotnik：无人低可探测僚机（cost 90 / sorties 2 / response 3 / turnaround 3 / sig 0.26 / first_look 1.65），1 挂：R-73M 格斗；**不能当激光引导手**。",
    ),
    (
        "- 隐身机制边界：原版无 stealth 字段，隐身=signature(radar/ir)+countermeasures+first_look；只降命中率与抢先手，**不降低被发现概率**（拦截探测是全局常量）。文案必须写明这一点。",
        "- 低可探测边界：原版无 stealth 字段，隐身语义由 signature(radar/ir)+countermeasures+first_look 承载；只降命中率与抢先手，**不降低被发现概率**（拦截探测是全局常量）。文案必须写明这一点。",
    ),
])

# ---- 4. Installer：增量模式保留 PO 头部（Content-Type / Language） --------
patch("Installer/Install-FirepowerDLC.ps1", [
    (
        """        $dlcLines = @(Get-Content -LiteralPath $dlcPo -Encoding UTF8)
        $cursor = 0
        while ($cursor -lt $dlcLines.Count -and $dlcLines[$cursor].Trim() -ne '') { $cursor++ }
        $dlcEntries = ($dlcLines[$cursor..($dlcLines.Count - 1)] -join "`r`n").Trim()
        if ($ryo.Present) {
            $localePlan.Enabled = $true
            $localePlan.Mode = 'incremental'
            $localePlan.PoText = $dlcEntries
""",
        """        $dlcLines = @(Get-Content -LiteralPath $dlcPo -Encoding UTF8)
        $cursor = 0
        while ($cursor -lt $dlcLines.Count -and $dlcLines[$cursor].Trim() -ne '') { $cursor++ }
        # 保留 PO 头部（Content-Type / Language: zh）：增量模式也必须是合法 PO，
        # 否则 mods\\<id>\\locale\\zh.po 解析失败、中文不生效。
        $dlcHeader = ''
        if ($cursor -gt 0) { $dlcHeader = (($dlcLines[0..($cursor - 1)]) -join "`r`n") }
        $dlcEntries = ($dlcLines[$cursor..($dlcLines.Count - 1)] -join "`r`n").Trim()
        $dlcFull = ($dlcHeader + "`r`n`r`n" + $dlcEntries).Trim()
        if ($ryo.Present) {
            $localePlan.Enabled = $true
            $localePlan.Mode = 'incremental'
            $localePlan.PoText = $dlcFull
""",
    ),
])

print(f"patched files: {len(log)}")
for line in log:
    print("  " + line)
