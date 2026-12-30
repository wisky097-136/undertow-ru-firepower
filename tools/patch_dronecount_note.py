# -*- coding: utf-8 -*-
"""给两份复审指南的红线补注 drone_count 例外（molniya_2 / izdeliye_53 是 3 机分队）。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTE = (
    "- 注：`molniya_2` / `izdeliye_53` 是 **3 机分队**（`airframes: 3`），每次战斗只损失 1 架，"
    "不是单机 3 条命，`drone_count` 仍为 1。"
)

for rel in ("tools/build_gemini_bundle.py", "tools/bundle_full_review.py"):
    p = ROOT / rel
    lines = p.read_text(encoding="utf-8").splitlines()
    out, done = [], False
    for line in lines:
        out.append(line)
        if "drone_count" in line and "airframes" not in line and not done:
            indent = line[: len(line) - len(line.lstrip())]
            out.append(indent + NOTE)
            done = True
    assert done, f"{rel}: no drone_count line found"
    p.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"patched {rel}")
