#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""verify_no_dev_leaks.py — 发版前置：确保 modpack 里没有开发期残留。

检查项（命中任意一条即 exit 2）：
1. 禁止的扩展名：*.bak *.diff *.orig *.tmp *.py *.ps1 *.log *.zip *.7z
2. 禁止的目录名：__pycache__ overrides dev_tools raw_images backups .git .idea
3. 文件里出现开发机绝对路径（E:\\SteamLibrary / C:\\Users\\34007 / %APPDATA% 之外）
4. 文件里出现临时脚本名（mk_*.py / build_po.py / apply_gemini.py / _probe 等）
5. mod.json 里 modules[].path 必须真实存在
6. 包内不得出现 SQLite/存档类文件（*.json 只允许 data/ maps/ mod.json + manifest 类）

用法：python tools/verify_no_dev_leaks.py
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "modpack" / "undertow_ru_firepower"

BAD_EXT = {".bak", ".diff", ".orig", ".tmp", ".py", ".ps1", ".log", ".zip", ".7z", ".pdb"}
BAD_DIRS = {"__pycache__", "overrides", "dev_tools", "raw_images", "backups", ".git", ".idea"}
BAD_TEXT = [
    re.compile(r"[A-Za-z]:\\SteamLibrary\\", re.I),
    re.compile(r"[A-Za-z]:\\Users\\34007\\", re.I),
    re.compile(r"mk_[a-z0-9_]+\.py", re.I),
    re.compile(r"build_po\.py|apply_gemini\.py|_probe|write_uavs"),
]
ALLOWED_JSON_DIRS = {"data", "maps"}
errors = []
warnings = []


def walk():
    for p in sorted(PACK.rglob("*")):
        if p.is_file():
            yield p


files = list(walk())
if not files:
    errors.append(f"pack directory empty or missing: {PACK}")

for p in files:
    rel = p.relative_to(PACK).as_posix()
    if p.suffix.lower() in BAD_EXT:
        errors.append(f"[1] forbidden extension: {rel}")
    for d in p.parts[:-1]:
        if d in BAD_DIRS:
            errors.append(f"[2] forbidden directory: {rel}")
    if p.suffix.lower() == ".json":
        parent = p.parent.name
        in_scenarios = rel.startswith("scenarios/")
        if parent not in ALLOWED_JSON_DIRS and p.name != "mod.json" and not in_scenarios:
            warnings.append(f"[6] json outside data/maps: {rel}")
    if p.suffix.lower() in {".json", ".po", ".md", ".txt"}:
        text = p.read_text(encoding="utf-8", errors="replace")
        for rx in BAD_TEXT:
            m = rx.search(text)
            if m:
                errors.append(f"[3/4] dev path/script leak in {rel}: {m.group(0)!r}")
                break

# mod.json modules 必须指向真实文件（modules 是 {名字: 相对路径} 字典，不是列表）
mod_json = PACK / "mod.json"
if mod_json.exists():
    data = json.loads(mod_json.read_text(encoding="utf-8"))
    modules = data.get("modules", {})
    if not isinstance(modules, dict) or not modules:
        errors.append(f"[5] mod.json modules must be a non-empty dict, got {type(modules).__name__}")
    else:
        for name, mpath in modules.items():
            if not isinstance(mpath, str) or not mpath:
                errors.append(f"[5] mod.json module {name!r}: path must be a string")
            elif not (PACK / mpath).exists():
                errors.append(f"[5] mod.json module path missing: {mpath}")
    if not data.get("id") or data.get("id") != "undertow_ru_firepower":
        errors.append(f"[5] mod.json id mismatch: {data.get('id')!r}")
else:
    errors.append("[5] mod.json missing")

print(f"pack files   : {len(files)}")
print(f"warnings     : {len(warnings)}")
for w in warnings:
    print("  WARN", w)
if errors:
    for e in errors:
        print("  FAIL", e)
    print(f"FAIL: {len(errors)} dev leak(s)")
    sys.exit(2)
print("OK: no dev leaks")
