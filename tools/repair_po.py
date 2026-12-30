#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""repair_po.py - align docs/locale/zh_dlc.po msgids with the real data strings.

Gemini round-2 blocker B3: three aircraft `desc` strings contain a newline in the
JSON ("... · pair\nCAP or strike..."), but the PO msgid had a literal " / " instead,
so the engine lookup failed and the Chinese line never appeared.

The repair is conservative: for every PO entry whose msgid has no exact match in the
pack data, look for a unique "normalised" match (spaces/slashes collapsed to the
newline form). Only those entries are rewritten; translations are kept.
"""
import json, pathlib, re

ROOT = pathlib.Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\firepower_v02_work")
MOD = ROOT / "modpack" / "undertow_ru_firepower"
PO = ROOT / "docs" / "locale" / "zh_dlc.po"

def load(p):
    return json.loads(p.read_text(encoding="utf-8"))

# collect every English UI string that Localization can look up
strings = set()
for name, table in (("artillery.json", ("batteries", "rounds")),
                    ("aircraft.json", ("aircraft", "area_air_defence", "loadouts")),
                    ("uavs.json", ("uavs",)),
                    ("infantry.json", ("infantry",)),
                    ("elite_infantry_attachments.json", ("items",))):
    data = load(MOD / "data" / name)
    for table_name in table:
        _t = data.get(table_name) or {}
        _recs = _t if isinstance(_t, list) else list(_t.values())
        for rec in _recs:
            for key in ("name", "desc", "description", "description_en", "name_zh"):
                v = rec.get(key)
                if isinstance(v, str):
                    strings.add(v)
cat = load(MOD / "data" / "support_catalog.json")
for it in cat["items"]:
    for key in ("name_zh", "desc_short", "desc_short_zh"):
        if isinstance(it.get(key), str):
            strings.add(it[key])

text = PO.read_text(encoding="utf-8")
blocks = text.split("\n\n")
out = []
rewritten = []
orphans = []

def norm(s):
    return re.sub(r"\s*/\s*|\s*\n\s*", "\n", s).strip()

norm_index = {}
for s in strings:
    norm_index.setdefault(norm(s), []).append(s)

for block in blocks:
    lines = block.split("\n")
    idx = [i for i, ln in enumerate(lines) if ln.startswith("msgid ")]
    if not idx:
        out.append(block)
        continue
    mi = idx[0]
    raw = lines[mi][len("msgid "):]
    msgid = json.loads(raw)  # PO quoting is JSON compatible for our file
    # header block (msgid "") is fine
    if msgid and msgid not in strings:
        cands = norm_index.get(norm(msgid), [])
        if len(cands) == 1:
            lines[mi] = "msgid " + json.dumps(cands[0], ensure_ascii=False)
            rewritten.append((msgid, cands[0]))
        else:
            orphans.append(msgid)
    out.append("\n".join(lines))

PO.write_text("\n\n".join(out), encoding="utf-8")
print("rewritten msgids:")
for a, b in rewritten:
    print("  -", repr(a))
    print("  +", repr(b))
print("orphans (no data source found):", len(orphans))
for o in orphans:
    print("  ?", repr(o))
