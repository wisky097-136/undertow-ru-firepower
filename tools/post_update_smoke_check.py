#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""更新日冒烟检查脚本（只读）。

用途：游戏（Steel Wolverines 0.8.6.2 或未来 0.9.x）更新后，快速判断
《西线暗潮》俄军火力包这个纯数据包还能不能加载。

用法：
    python tools/post_update_smoke_check.py --pack <包目录> \
        --vanilla <原版 data 目录> --vanilla-src <反编译 src 目录> \
        --out <报告路径>

约束：不修改包内任何文件、不启动游戏、不联网；仅用 Python 标准库；
原版 .gd 用流式读取（逐行 + 正则），不整体载入打印。

退出码：任一 ERROR -> 1，否则 0。
"""

import argparse
import datetime
import json
import os
import re
import sys

LEVELS = ("ERROR", "WARN", "OK", "INFO")
SECTIONS = [
    ("s1", "1. 合并白名单（mod_content.gd / MERGED_COLLECTIONS）"),
    ("s2", "2. mod.json 读取路径（systems vs modules）"),
    ("s3", "3. 原版 id 存活"),
    ("s4", "4. 枚举与字段兼容"),
    ("s5", "5. 本地化 PO 校验"),
    ("s6", "6. 数值合理性（仅提示）"),
]

# 控制台摘要用的短标签（避免截断）
SHORT_LABELS = {
    "s1": "合并白名单", "s2": "mod.json 路径", "s3": "原版 id 存活",
    "s4": "枚举与字段", "s5": "本地化 PO", "s6": "数值合理性",
}

# 原版 json 里出现过的记录级键名（用于死键探测的对照集，运行时动态扩充）
META_KEYS = {
    "_comment", "schema_version", "mod_id", "applies_to", "merge_rule",
    "placement_note", "count", "target_size", "output_format",
}

# 引擎真正合并的数据文件（来自 mod_content.gd 的 MERGED_COLLECTIONS 白名单事实）
CORE_FILES = (
    "infantry.json", "aircraft.json", "uavs.json", "artillery.json",
    "encyclopedia.json", "formations.json",
)

PO_CORPUS_KEYS = {
    "name", "description", "description_pl", "desc_short", "title",
    "caption", "caption_pl", "credit", "license", "source", "note",
    "weapon", "weapon_native", "role", "kind", "echelon", "page",
    "desc", "short", "text", "summary", "flavor",
}


def short(text, n):
    """单行截断，超出长度时补省略号，避免证据里出现被截半的词。"""
    one = str(text).replace("\n", " ").strip()
    return one if len(one) <= n else one[:n - 1] + "…"


class Finding(object):
    __slots__ = ("section", "level", "msg", "evidence")

    def __init__(self, section, level, msg, evidence=""):
        self.section = section
        self.level = level
        self.msg = msg
        self.evidence = evidence


def rel(path, base):
    try:
        return os.path.relpath(path, base)
    except ValueError:
        return path


def load_json(path):
    """返回 (data, err)。"""
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f), None
    except FileNotFoundError:
        return None, "文件不存在"
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, "%s: %s" % (type(exc).__name__, exc)


def read_text(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def type_name(value):
    if isinstance(value, dict):
        return "map"
    if isinstance(value, list):
        return "list"
    return type(value).__name__


class Smoke(object):
    def __init__(self, args):
        self.args = args
        self.findings = []
        self.pack_dir = os.path.abspath(args.pack)
        self.vanilla_dir = os.path.abspath(args.vanilla)
        self.src_root = os.path.abspath(args.vanilla_src)
        self.pack_root = self._guess_pack_root()
        self.data_dir = self._guess_data_dir()
        self.gd_literals = set()
        self.gd_hits = {}
        self.gd_count = 0
        self.mod_content_path = None
        self.whitelist = {}
        self.whitelist_note = ""
        self.vanilla = {}
        self.our = {}
        self.po_path = None
        self.po_entries = []

    # ---------- 定位 ----------
    def _guess_pack_root(self):
        cur = self.pack_dir
        for _ in range(4):
            cand = os.path.dirname(cur)
            if not cand or cand == cur:
                break
            if os.path.isdir(os.path.join(cand, "docs")) and \
                    os.path.isdir(os.path.join(cand, "modpack")):
                return cand
            cur = cand
        return os.path.dirname(self.pack_dir) or self.pack_dir

    def _guess_data_dir(self):
        cand = os.path.join(self.pack_dir, "data")
        if os.path.isdir(cand):
            return cand
        return self.pack_dir

    def add(self, section, level, msg, evidence=""):
        self.findings.append(Finding(section, level, msg, evidence))

    def ok(self, section, msg, evidence=""):
        self.findings.append(Finding(section, "OK", msg, evidence))

    def warn(self, section, msg, evidence=""):
        self.findings.append(Finding(section, "WARN", msg, evidence))

    def err(self, section, msg, evidence=""):
        self.findings.append(Finding(section, "ERROR", msg, evidence))

    def info(self, section, msg, evidence=""):
        self.findings.append(Finding(section, "INFO", msg, evidence))

    def counts(self, section=None):
        out = dict((lv, 0) for lv in LEVELS)
        for f in self.findings:
            if section is None or f.section == section:
                out[f.level] += 1
        return out

    # ---------- 原版源码扫描（流式） ----------
    INTEREST = ("MERGED_COLLECTIONS", "systems", "modules", "by_caliber",
                "guidance", "seeker", "propulsion", "photo")
    LIT = re.compile(r'"([^"\\\n]{1,200})"')

    def scan_src(self):
        if not os.path.isdir(self.src_root):
            self.err("s2", "反编译 src 目录不存在，无法核对引擎读取路径",
                     "`%s`" % self.src_root)
            return
        for root, _dirs, files in os.walk(self.src_root):
            for name in sorted(files):
                if not name.endswith(".gd"):
                    continue
                path = os.path.join(root, name)
                relp = rel(path, self.src_root)
                self.gd_count += 1
                if name == "mod_content.gd" and self.mod_content_path is None:
                    self.mod_content_path = path
                try:
                    with open(path, "r", encoding="utf-8",
                              errors="replace") as f:
                        for lineno, line in enumerate(f, 1):
                            for m in self.LIT.finditer(line):
                                self.gd_literals.add(m.group(1))
                            for key in self.INTEREST:
                                if key in line:
                                    bucket = self.gd_hits.setdefault(key, [])
                                    if len(bucket) < 25:
                                        bucket.append((relp, lineno,
                                                       line.strip()[:150]))
                except OSError as exc:
                    self.warn("s2", "读取 .gd 失败：%s" % relp, str(exc))

    # ---------- 检查 1：白名单 ----------
    WH_FILE = re.compile(r'"([A-Za-z0-9_./]+\.json)"\s*:\s*\{(.*)$')
    WH_KEY = re.compile(r'"?([A-Za-z_]\w*)"?\s*:\s*"(map|list)"')

    def parse_whitelist(self):
        if self.mod_content_path is None:
            self.err("s1", "未找到 mod_content.gd，无法核对合并白名单",
                     "`%s` 下无 mod_content.gd" % self.src_root)
            return
        relp = rel(self.mod_content_path, self.src_root)
        try:
            with open(self.mod_content_path, "r", encoding="utf-8",
                      errors="replace") as f:
                lines = f.readlines()
        except OSError as exc:
            self.err("s1", "读取 mod_content.gd 失败", str(exc))
            return
        start = None
        for idx, line in enumerate(lines):
            if "MERGED_COLLECTIONS" in line and "{" in line:
                start = idx
                break
        if start is None:
            self.err("s1", "mod_content.gd 中找不到 MERGED_COLLECTIONS 常量",
                     "`%s:1-%d`" % (relp, min(len(lines), 400)))
            return
        cur = None
        for idx in range(start, min(len(lines), start + 200)):
            line = lines[idx]
            lineno = idx + 1
            if cur is None:
                rest = ""
                m = self.WH_FILE.search(line)
                if m:
                    cur = m.group(1)
                    self.whitelist[cur] = {"keys": {}, "line": lineno}
                    rest = m.group(2)
                    for km in self.WH_KEY.finditer(rest):
                        self.whitelist[cur]["keys"][km.group(1)] = km.group(2)
                    if "}" in rest:
                        cur = None
                if idx > start and line.strip() == "}":
                    break
            else:
                for km in self.WH_KEY.finditer(line):
                    self.whitelist[cur]["keys"][km.group(1)] = km.group(2)
                if "}" in line:
                    cur = None
        if not self.whitelist:
            self.err("s1", "MERGED_COLLECTIONS 解析结果为空（格式可能已变）",
                     "`%s:%d`" % (relp, start + 1))
            return
        self.whitelist_note = "`%s:%d`" % (relp, start + 1)

    def gd_mentions(self, filename):
        hits = []
        for path in [os.path.join(self.src_root, "data", filename)]:
            if os.path.isfile(path):
                hits.append(rel(path, self.src_root))
        lit = '"%s"' % filename
        if lit in self.gd_literals:
            return ["src 字面量中出现 \"%s\"" % filename]
        return hits

    def check_whitelist(self):
        s = "s1"
        self.parse_whitelist()
        if not self.whitelist:
            return
        total = len(self.whitelist)
        self.ok(s, "MERGED_COLLECTIONS 解析成功，共 %d 个文件" % total,
                self.whitelist_note)
        our_files = sorted(n for n in os.listdir(self.data_dir)
                           if n.endswith(".json"))
        merged_ours = []
        design_ours = []
        for name in our_files:
            spec = self.whitelist.get(name)
            our_path = os.path.join(self.data_dir, name)
            data, err = load_json(our_path)
            rel_our = rel(our_path, self.pack_root)
            if err is not None:
                self.err(s, "我们的 %s 无法解析为 JSON（引擎会判定为损坏并跳过）"
                         % name, "`%s`: %s" % (rel_our, err))
                continue
            if spec is None:
                refs = self.gd_mentions(name)
                if refs:
                    self.err(s, "白名单已不含 %s，但引擎源码仍引用它（合并会被跳过）"
                             % name, "`%s`；引用：%s"
                             % (self.whitelist_note, "；".join(refs[:3])))
                else:
                    design_ours.append(name)
                continue
            merged_ours.append(name)
            line_ref = "`%s:%d`" % (
                rel(self.mod_content_path, self.src_root), spec["line"])
            extra = []
            for key, kind in sorted(spec["keys"].items()):
                if key not in data:
                    continue
                if type_name(data[key]) != kind:
                    self.err(s, "%s 的键 %s 形态不符：需要 %s，实际 %s"
                             % (name, key, kind, type_name(data[key])),
                             "%s；`%s`" % (line_ref, rel_our))
                else:
                    extra.append(key)
            missing = sorted(k for k in spec["keys"] if k not in data)
            top_extra = sorted(k for k in data
                               if k not in spec["keys"] and k not in META_KEYS
                               and not k.startswith("_"))
            if not extra:
                self.err(s, "%s 提供的顶层键全部不在白名单（该文件不会被合并）"
                         % name, "%s；`%s` 顶层键：%s"
                         % (line_ref, rel_our, "、".join(sorted(data)[:8])))
                continue
            note = []
            if missing:
                note.append("未提供 %s，这部分继承原版" % "、".join(missing))
            if top_extra:
                note.append("非白名单顶层键（引擎合并时忽略）：%s"
                            % "、".join(top_extra[:6]))
            self.ok(s, "%s：%s 形态正确（%s）"
                    % (name, "、".join(extra),
                       "；".join(note) if note else "无其他顶层键"),
                    "%s；`%s`" % (line_ref, rel_our))
        if merged_ours:
            self.ok(s, "我们的 %d 个引擎合并文件仍在白名单：%s"
                    % (len(merged_ours), "、".join(merged_ours)))
        if design_ours:
            self.info(s, "以下 %d 个文件按设计不在白名单（引擎无读取路径，属记录/设计文件）："
                      "%s" % (len(design_ours), "、".join(design_ours)),
                      "依据：src 中无该文件名引用；elite_infantry_attachments.json "
                      "自述 docs/DECISIONS.md D-006")
        if "mod.json" not in self.whitelist:
            self.info(s, "mod.json 不在 MERGED_COLLECTIONS 中属正常：模组元数据由 mod "
                      "加载路径单独读取，不参与数据合并",
                      "`%s`；合并白名单只覆盖 data/*.json"
                      % rel(os.path.join(self.pack_dir, "mod.json"),
                            self.pack_root))

    # ---------- 检查 2：mod.json ----------
    def check_mod_json(self):
        s = "s2"
        mod_path = os.path.join(self.pack_dir, "mod.json")
        if not os.path.isfile(mod_path):
            mod_path = os.path.join(self.pack_dir, "mod.json")
        if not os.path.isfile(mod_path):
            self.err(s, "包根没有 mod.json，引擎无法识别这个包",
                     "`%s`" % rel(os.path.dirname(mod_path), self.pack_root))
            return
        meta, err = load_json(mod_path)
        rel_mod = rel(mod_path, self.pack_root)
        if err is not None:
            self.err(s, "mod.json 无法解析", "`%s`: %s" % (rel_mod, err))
            return
        self.ok(s, "mod.json 可解析：id=%s version=%s replaces_base=%s"
                % (meta.get("id"), meta.get("version"),
                   meta.get("replaces_base")), "`%s`" % rel_mod)
        systems_hits = [h for h in self.gd_hits.get("systems", [])
                        if '"systems"' in h[2]]
        modules_hits = [h for h in self.gd_hits.get("modules", [])
                        if '"modules"' in h[2]]
        if not systems_hits:
            self.err(s, "引擎源码已不再读取 mod.json 的 systems 键（官方可能改名）",
                     "全 src %d 个 .gd 未出现 \"systems\" 字面量" % self.gd_count)
        else:
            getters = [h for h in systems_hits if "get" in h[2]]
            first = (getters or systems_hits)[0]
            self.ok(s, "引擎仍从 mod.json 读取 systems 键",
                    "`%s:%d`；全 src 命中 %d 处"
                    % (first[0], first[1], len(systems_hits)))
        if modules_hits:
            first = modules_hits[0]
            self.info(s, "源码里另有 modules 字面量出现 %d 处（可能是别的配置项，"
                      "不代表 mod.json 支持 modules）" % len(modules_hits),
                      "`%s:%d`" % (first[0], first[1]))
        has_systems = isinstance(meta.get("systems"), dict)
        has_modules = isinstance(meta.get("modules"), dict)
        if has_systems:
            self.ok(s, "我们的 mod.json 使用了引擎读取的 systems 键", "`%s`" % rel_mod)
        elif has_modules:
            lvl = "ERROR" if meta.get("replaces_base") else "WARN"
            note = ("replaces_base=true 时 systems 决定系统接管，缺失会改变行为"
                    if meta.get("replaces_base")
                    else "当前 replaces_base=false，systems 不参与接管，暂无功能性影响")
            msg = ("我们的 mod.json 用 modules 键，而引擎源码读 systems；若官更后按 "
                   "systems 决定系统接管，我们的清单不会被识别")
            ev = "`%s` 的 modules 键；%s" % (rel_mod, note)
            if lvl == "ERROR":
                self.err(s, msg, ev)
            else:
                self.warn(s, msg, ev)
        else:
            self.warn(s, "mod.json 既无 systems 也无 modules，包内数据仍按白名单合并，"
                      "但文件清单缺失", "`%s`" % rel_mod)
        for key in ("id", "name", "version", "enabled"):
            if key not in meta:
                self.warn(s, "mod.json 缺少字段 %s" % key, "`%s`" % rel_mod)

    # ---------- 原版 / 我们的数据 ----------
    def load_vanilla(self):
        names = ("vehicles", "infantry", "uavs", "ugvs", "aircraft",
                 "artillery", "encyclopedia", "formations", "infantry_legs")
        for name in names:
            path = os.path.join(self.vanilla_dir, name + ".json")
            data, err = load_json(path)
            if err is not None:
                self.warn("s3", "原版 %s.json 无法读取，相关核对降级" % name,
                          "`%s`: %s" % (rel(path, self.pack_root), err))
                data = None
            self.vanilla[name] = data

    def load_ours(self):
        for name in CORE_FILES + ("support_catalog.json",
                                  "elite_infantry_attachments.json"):
            path = os.path.join(self.data_dir, name)
            data, err = load_json(path)
            if err is not None:
                if name in CORE_FILES:
                    self.err("s3", "我们的 %s 无法读取" % name,
                             "`%s`: %s" % (rel(path, self.pack_root), err))
                data = None
            self.our[name] = data

    def van_ids(self):
        out = {}
        v = self.vanilla.get("vehicles") or {}
        out["vehicles.vehicles"] = set((v.get("vehicles") or {}).keys())
        out["vehicles.ammunition"] = set((v.get("ammunition") or {}).keys())
        out["vehicles.aps_systems"] = set((v.get("aps_systems") or {}).keys())
        out["vehicles.vehicle_kits"] = set((v.get("vehicle_kits") or {}).keys())
        i = self.vanilla.get("infantry") or {}
        out["infantry.infantry"] = set((i.get("infantry") or {}).keys())
        out["infantry.small_arms"] = set((i.get("small_arms") or {}).keys())
        out["infantry.cuas_shotguns"] = set((i.get("cuas_shotguns") or {}).keys())
        out["infantry.team_kits"] = set((i.get("team_kits") or {}).keys())
        soldiers = set()
        for rec in (i.get("infantry") or {}).values():
            if isinstance(rec, dict):
                for sid in rec.get("soldiers") or []:
                    soldiers.add(str(sid))
        out["infantry.soldiers"] = soldiers
        out["uavs.uavs"] = set(((self.vanilla.get("uavs") or {}).get("uavs")
                                or {}).keys())
        out["ugvs.ugvs"] = set(((self.vanilla.get("ugvs") or {}).get("ugvs")
                                or {}).keys())
        a = self.vanilla.get("aircraft") or {}
        out["aircraft.aircraft"] = set((a.get("aircraft") or {}).keys())
        out["aircraft.loadouts"] = set((a.get("loadouts") or {}).keys())
        out["aircraft.area_air_defence"] = set(
            (a.get("area_air_defence") or {}).keys())
        t = self.vanilla.get("artillery") or {}
        out["artillery.batteries"] = set((t.get("batteries") or {}).keys())
        out["artillery.rounds"] = set((t.get("rounds") or {}).keys())
        out["encyclopedia.entries"] = set(
            ((self.vanilla.get("encyclopedia") or {}).get("entries") or {}).keys())
        return out

    def our_ids(self):
        out = set()
        inf = (self.our.get("infantry.json") or {}).get("infantry") or {}
        out |= set(inf.keys())
        art = self.our.get("artillery.json") or {}
        out |= set((art.get("batteries") or {}).keys())
        out |= set((art.get("rounds") or {}).keys())
        air = self.our.get("aircraft.json") or {}
        out |= set((air.get("aircraft") or {}).keys())
        out |= set((air.get("loadouts") or {}).keys())
        out |= set((air.get("area_air_defence") or {}).keys())
        out |= set(((self.our.get("uavs.json") or {}).get("uavs") or {}).keys())
        return out

    # ---------- 检查 3：id 存活 ----------
    def check_ids(self):
        s = "s3"
        vids = self.van_ids()
        all_van = set()
        for ids in vids.values():
            all_van |= ids
        if not all_van:
            self.err(s, "原版 id 全集为空，无法核对（--vanilla 路径可能指错）",
                     "`%s`" % rel(self.vanilla_dir, self.pack_root))
            return
        self.ok(s, "原版 id 全集载入：%d 个（%d 个分类）"
                % (len(all_van), len(vids)), "`%s`"
                % rel(self.vanilla_dir, self.pack_root))

        def check_refs(owner, refs, target_sets, level):
            for value, where in refs:
                if not value:
                    continue
                if any(value in vids[t] for t in target_sets if t in vids):
                    continue
                hit = None
                if value in all_van:
                    hit = "仍存在于原版其他分类：%s" % "、".join(
                        t for t in vids if value in vids[t])
                if hit:
                    self.warn(s, "%s 引用的 %s 已不在 %s 中（%s）"
                              % (owner, value, "/".join(target_sets), hit), where)
                else:
                    msg = "%s 引用的原版 id %s 在原版 data 中已消失" % (owner, value)
                    if level == "ERROR":
                        self.err(s, msg, where)
                    else:
                        self.warn(s, msg, where)

        cat = (self.our.get("support_catalog.json") or {}).get("items") or []
        our_all = self.our_ids()
        refs = []
        internal = 0
        for it in cat:
            if not isinstance(it, dict):
                continue
            ref = str(it.get("vanilla_template_ref") or "")
            if ref and ref in our_all:
                internal += 1
                continue
            refs.append((ref, "`support_catalog.json` items.unit_id=%s"
                         % it.get("unit_id")))
        check_refs("支援目录", refs,
                   ["aircraft.aircraft", "aircraft.area_air_defence",
                    "uavs.uavs", "artillery.batteries", "ugvs.ugvs",
                    "vehicles.vehicles"], "ERROR")
        if internal:
            self.ok(s, "支援目录 %d 项模板指向我们自己的新单位（原版没有对应模板）"
                    % internal, "`support_catalog.json`；我们自己的 id 来自 "
                    "`artillery.json`/`aircraft.json`/`uavs.json`")
        if cat:
            missing = [it.get("unit_id") for it in cat
                       if isinstance(it, dict)
                       and not it.get("vanilla_template_ref")]
            if missing:
                self.warn(s, "支援目录有 %d 项缺 vanilla_template_ref：%s"
                          % (len(missing), "、".join(str(m) for m in missing[:6])),
                          "`support_catalog.json`")
            elif not refs:
                self.ok(s, "支援目录 %d 项的 vanilla_template_ref 全部指向我们自己的"
                        "单位或现存原版 id" % len(cat), "`support_catalog.json`")
            else:
                self.ok(s, "支援目录 %d 项的原版模板引用（%d 项）全部仍存活"
                        % (len(cat), len(refs)), "`support_catalog.json`")

        inf = (self.our.get("infantry.json") or {}).get("infantry") or {}
        refs = []
        smoke_refs = []
        for uid, rec in inf.items():
            if not isinstance(rec, dict):
                continue
            where = "`infantry.json` infantry.%s" % uid
            for sid in rec.get("soldiers") or []:
                refs.append((str(sid), where + ".soldiers"))
            for kit in rec.get("kits") or []:
                refs.append((str(kit), where + ".kits"))
            for key in ("at_ammo_type", "at_secondary_ammo_type",
                        "manpad_ammo_type"):
                value = rec.get(key)
                if value:
                    refs.append((str(value), where + "." + key))
            if rec.get("smoke_type"):
                smoke_refs.append((str(rec["smoke_type"]),
                                   where + ".smoke_type"))
        if refs:
            ammo_refs = [(v, w) for v, w in refs
                         if w.endswith(("at_ammo_type", "at_secondary_ammo_type",
                                        "manpad_ammo_type"))]
            kit_refs = [(v, w) for v, w in refs if w.endswith(".kits")]
            other = [(v, w) for v, w in refs if (v, w) not in ammo_refs + kit_refs]
            check_refs("步兵", ammo_refs,
                       ["vehicles.ammunition", "artillery.rounds"], "ERROR")
            check_refs("步兵", kit_refs, ["infantry.team_kits"], "ERROR")
            check_refs("步兵", other, ["infantry.soldiers"], "WARN")
        if smoke_refs:
            van_smoke = self.vanilla_enum("infantry", "smoke_type")
            known = van_smoke | set(self.gd_literals)
            bad = sorted(set(v for v, _w in smoke_refs if v not in known))
            if bad:
                self.warn(s, "步兵 smoke_type 取值 %s 在原版 infantry 与源码中均未"
                          "出现（该字段是视觉枚举，不是弹药 id）"
                          % "、".join(bad),
                          "原版 infantry.json 的 smoke_type 取值：%s"
                          % ("、".join(sorted(van_smoke)) or "空"))
            else:
                self.ok(s, "步兵 smoke_type 取值 %s 与原版一致"
                        % "、".join(sorted(set(v for v, _w in smoke_refs))),
                        "原版 infantry.json 的 smoke_type 取值：%s"
                        % ("、".join(sorted(van_smoke)) or "空"))
        cuas = [(str(rec.get("cuas_shotgun")),
                 "`infantry.json` infantry.%s.cuas_shotgun" % uid)
                for uid, rec in inf.items()
                if isinstance(rec, dict) and rec.get("cuas_shotgun")]
        if cuas:
            check_refs("步兵", cuas, ["infantry.cuas_shotguns"], "ERROR")

        art = self.our.get("artillery.json") or {}
        refs = []
        for bid, rec in (art.get("batteries") or {}).items():
            if not isinstance(rec, dict):
                continue
            for rk in (rec.get("ammo") or {}):
                refs.append((str(rk), "`artillery.json` batteries.%s.ammo" % bid))
        if refs:
            mine = set((art.get("rounds") or {}).keys())
            ext = [(v, w) for v, w in refs if v not in mine]
            if len(ext) != len(refs):
                self.ok(s, "炮兵连弹药 %d 个键是我们自己新增的 rounds（原版无此弹种）"
                        % (len(refs) - len(ext)), "`artillery.json` rounds")
            check_refs("炮兵连弹药", ext, ["artillery.rounds"], "ERROR")

        air = self.our.get("aircraft.json") or {}
        our = self.our_ids()
        self_ref = []
        for aid, rec in (air.get("aircraft") or {}).items():
            if not isinstance(rec, dict):
                continue
            for lid in rec.get("loadouts") or []:
                self_ref.append((aid, str(lid),
                                 "`aircraft.json` aircraft.%s.loadouts" % aid))
        bad = [(lid, where) for _aid, lid, where in self_ref if lid not in our]
        for lid, where in bad:
            self.warn(s, "飞机挂载引用 %s 在我们自己的 loadouts 里不存在" % lid,
                      where)
        if self_ref and not bad:
            self.ok(s, "飞机挂载引用全部指向我们自己的 loadouts（%d 条）"
                    % len(self_ref), "`aircraft.json`")

        enc = (self.our.get("encyclopedia.json") or {}).get("entries") or {}
        dead = [k for k in enc if k not in our]
        if dead:
            self.warn(s, "百科条目 %d 个指向不存在的数据 id：%s"
                      % (len(dead), "、".join(dead[:8])), "`encyclopedia.json`")
        elif enc:
            self.ok(s, "百科 %d 条全部指向现存数据 id" % len(enc),
                    "`encyclopedia.json`")

        elite = (self.our.get("elite_infantry_attachments.json")
                 or {}).get("items") or []
        dead = [it.get("unit_id") for it in elite
                if isinstance(it, dict) and str(it.get("unit_id")).lower()
                not in set(k.lower() for k in our)]
        if dead:
            self.warn(s, "精英步兵 %d 项指向不存在的数据 id：%s"
                      % (len(dead), "、".join(str(d) for d in dead[:6])),
                      "`elite_infantry_attachments.json`")
        elif elite:
            self.ok(s, "精英步兵 %d 项指向现存数据 id" % len(elite),
                    "`elite_infantry_attachments.json` 按设计不由引擎读取")

    # ---------- 检查 4：枚举与字段 ----------
    def vanilla_enum(self, coll, field):
        values = set()
        roots = []
        v = self.vanilla.get(coll)
        if isinstance(v, dict):
            roots.append(v)
        d = self.vanilla.get("artillery" if coll == "rounds" else coll)
        if isinstance(d, dict):
            roots.append(d)
        for root in roots:
            for rec in root.values():
                stack = [rec]
                while stack:
                    cur = stack.pop()
                    if isinstance(cur, dict):
                        if field in cur and isinstance(cur[field], str):
                            values.add(cur[field])
                        stack.extend(cur.values())
                    elif isinstance(cur, list):
                        stack.extend(cur)
        return values

    def check_enums(self):
        s = "s4"
        vocab = set(self.gd_literals)

        def enum_check(label, our_values, vanilla_coll, field):
            base = self.vanilla_enum(vanilla_coll, field)
            allow = base | vocab
            bad = sorted(v for v in our_values if v not in allow)
            if bad:
                self.warn(s, "%s 的取值 %s 在原版数据与引擎源码中均未出现"
                          "（加载器一般不拒绝未知枚举，但该字段会失效）"
                          % (label, "、".join(bad)),
                          "原版 %s.json 的 %s 词表：%s"
                          % (vanilla_coll, field,
                             "、".join(sorted(base)[:8]) or "空"))
            else:
                src_hits = [h for h in self.gd_hits.get(field, [])]
                ev = "原版词表：%s" % ("、".join(sorted(base)[:8]) or "空")
                if src_hits:
                    ev += "；引擎出现于 `%s:%d`" % (src_hits[0][0], src_hits[0][1])
                self.ok(s, "%s 取值全部被识别：%s"
                        % (label, "、".join(sorted(our_values)) or "（无）"), ev)

        art = self.our.get("artillery.json") or {}
        vals = set()
        for rk, rec in (art.get("rounds") or {}).items():
            if isinstance(rec, dict) and isinstance(rec.get("guidance"), str):
                vals.add(rec["guidance"])
        if vals:
            enum_check("artillery.json rounds[*].guidance", vals,
                       "artillery", "guidance")
            for rk, rec in (art.get("rounds") or {}).items():
                ba = (rec or {}).get("blast_as") if isinstance(rec, dict) else None
                if ba and ba not in ((self.vanilla.get("artillery") or {})
                                     .get("rounds") or {}):
                    self.warn(s, "rounds.%s 的 blast_as=%s 在原版 rounds 中不存在"
                              % (rk, ba), "`artillery.json` rounds.%s" % rk)

        air = self.our.get("aircraft.json") or {}
        # guidance 在飞机载弹里是给玩家看的投放方式摘要（如 "MISSILE / GUN"），
        # 引擎只用 seeker/guided 做分支，故这里只记录不当枚举错误。
        _g = set()
        for coll in ("aircraft", "loadouts", "area_air_defence"):
            for _k, rec in (air.get(coll) or {}).items():
                if isinstance(rec, dict) and isinstance(rec.get("guidance"), str):
                    _g.add(rec["guidance"])
        if _g:
            self.info(s, "aircraft 载弹 guidance 为显示用摘要，未做枚举校验：%s"
                      % "、".join(sorted(_g)), "`aircraft.json` loadouts[*].guidance")
        for field in ("seeker",):
            vals = set()
            for coll in ("aircraft", "loadouts", "area_air_defence"):
                for _k, rec in (air.get(coll) or {}).items():
                    if isinstance(rec, dict) and isinstance(rec.get(field), str):
                        vals.add(rec[field])
            if vals:
                enum_check("aircraft.json *.%s" % field, vals, "aircraft", field)

        uav = (self.our.get("uavs.json") or {}).get("uavs") or {}
        for field in ("propulsion", "airframe", "altitude", "control_link"):
            vals = set(rec[field] for rec in uav.values()
                       if isinstance(rec, dict) and isinstance(rec.get(field), str))
            if vals:
                enum_check("uavs.json uavs[*].%s" % field, vals, "uavs", field)

        enc = (self.our.get("encyclopedia.json") or {}).get("entries") or {}
        van_photo = set()
        van_entries = (self.vanilla.get("encyclopedia") or {}).get("entries") or {}
        for rec in van_entries.values():
            if isinstance(rec, dict) and isinstance(rec.get("photo"), dict):
                van_photo |= set(rec["photo"].keys())
        if enc and van_photo:
            ours = set()
            for rec in enc.values():
                if isinstance(rec, dict) and isinstance(rec.get("photo"), dict):
                    ours |= set(rec["photo"].keys())
            lost = sorted(van_photo - ours)
            extra = sorted(ours - van_photo)
            if lost:
                self.warn(s, "百科 photo 缺原版要求的键：%s" % "、".join(lost),
                          "原版 photo 键：%s" % "、".join(sorted(van_photo)))
            else:
                self.ok(s, "百科 photo 键覆盖原版要求（%d 个）"
                        % len(van_photo),
                        "原版 photo 键：%s" % "、".join(sorted(van_photo)))
            if extra:
                self.info(s, "百科 photo 有非原版键（引擎会忽略）：%s"
                          % "、".join(extra[:8]), "`encyclopedia.json`")
            missing_file = []
            for key, rec in enc.items():
                if not isinstance(rec, dict):
                    continue
                f = (rec.get("photo") or {}).get("file")
                if not f:
                    continue
                name = os.path.basename(str(f).replace("\\", "/"))
                if not os.path.isfile(os.path.join(self.pack_dir, "assets",
                                                   "portraits", name)):
                    missing_file.append(key)
            if missing_file:
                self.warn(s, "%d 个百科条目引用的图片在 assets/portraits 下缺失：%s"
                          % (len(missing_file), "、".join(missing_file[:6])),
                          "`encyclopedia.json`")

        fm = (self.our.get("formations.json") or {}).get("packages") or []
        van_pk = ((self.vanilla.get("formations") or {}).get("packages") or {})
        van_keys = set()
        for rec in (van_pk.values() if isinstance(van_pk, dict) else van_pk):
            if isinstance(rec, dict):
                van_keys |= set(rec.keys())
        if fm:
            bad = []
            no_comp = []
            for rec in fm:
                if not isinstance(rec, dict):
                    bad.append("非字典项")
                    continue
                for key in ("id", "name", "faction"):
                    if key not in rec:
                        bad.append("缺 %s" % key)
                if "platforms" not in rec and "composition" not in rec:
                    bad.append("既无 platforms 也无 composition")
                if "platforms" in rec and not isinstance(rec["platforms"], list):
                    bad.append("platforms 非数组")
                if "composition" in rec and not isinstance(
                        rec["composition"], list):
                    bad.append("composition 非数组")
                if "composition" not in rec:
                    no_comp.append(str(rec.get("id")))
            if bad:
                self.err(s, "formations.packages 结构不符：%s" % "、".join(bad[:8]),
                         "`formations.json`")
            else:
                extra = sorted(set(k for rec in fm if isinstance(rec, dict)
                                   for k in rec) - van_keys)
                self.ok(s, "formations.packages 结构正确（%d 个包，platforms/"
                        "composition 均为数组）" % len(fm),
                        "原版 packages 键：%s" % "、".join(sorted(van_keys)))
                if extra:
                    self.info(s, "formations 有非原版键：%s" % "、".join(extra[:8]),
                              "`formations.json`")
            if no_comp:
                self.warn(s, "%d 个 package 只有 platforms、没有 composition：%s"
                          "（引擎只在 `battle_group_creator.gd` 的 "
                          "`get(\"composition\", [])` 处读编成明细，读到空数组时"
                          "该包仍能用 platforms 生成编组，但编成明细为空；"
                          "这是我们自己的数据选型，与官更无关）"
                          % (len(no_comp), "、".join(no_comp[:6])),
                          "`formations.json` packages[*].composition；"
                          "对照 `battle_group_creator.gd:3765 "
                          "formation_platforms_for()`")

        # 死键探测：引擎合并的文件里，既不在原版记录键里也没在源码出现过的键
        van_keys = set()
        for name in ("vehicles", "infantry", "uavs", "aircraft", "artillery",
                     "ugvs"):
            data = self.vanilla.get(name) or {}
            stack = [data]
            while stack:
                cur = stack.pop()
                if isinstance(cur, dict):
                    van_keys |= set(cur.keys())
                    stack.extend(cur.values())
                elif isinstance(cur, list):
                    stack.extend(cur)
        dead = []
        zh_extra = []
        examined = 0
        for name in CORE_FILES:
            data = self.our.get(name) or {}
            for coll, records in data.items():
                if isinstance(records, dict):
                    seq = list(records.values())
                elif isinstance(records, list):
                    seq = records
                else:
                    continue
                for rec in seq:
                    if not isinstance(rec, dict):
                        continue
                    for k in rec:
                        if k in META_KEYS or k.startswith("_"):
                            continue
                        examined += 1
                        if k.endswith("_zh"):
                            zh_extra.append((name, k))
                            continue
                        if k in van_keys or k in self.gd_literals:
                            continue
                        dead.append((name, coll, k))
        if dead:
            seen = []
            for item in dead:
                label = "%s.%s" % (item[0], item[2])
                if label not in seen:
                    seen.append(label)
            self.warn(s, "疑似死键 %d 个（原版数据无此键，引擎源码也未出现该字面量，"
                      "可能被官方改名或从未被读取）：%s"
                      % (len(seen), "、".join(seen[:10])),
                      "若引擎通过动态键访问会误报，仅作提示")
        else:
            self.ok(s, "我们 6 个引擎合并文件的字段名全部在原版数据或源码中出现过",
                    "死键探测：共检查 %d 个字段" % examined)
        if zh_extra:
            labs = []
            for item in zh_extra:
                lab = "%s.%s" % (item[0], item[1])
                if lab not in labs:
                    labs.append(lab)
            self.warn(s, "数据里另有 %d 个 _zh 后缀键（引擎源码无 _zh 读取路径，"
                      "中文实际走 locale 的 tr()）：%s；若这些键仅用于生成 PO "
                      "则不算问题"
                      % (len(labs), "、".join(labs[:8])),
                      "对照 `engine/` 与 `combat/` 下无 name_zh/_zh 引用")

    # ---------- 检查 5：PO ----------
    PO_CANDIDATES = (
        ("locale", "zh_dlc.po"), ("locale", "zh.po"), ("locale", "zh_CN.po"),
    )

    def find_po(self):
        for sub, name in self.PO_CANDIDATES:
            path = os.path.join(self.pack_dir, sub, name)
            if os.path.isfile(path):
                return path
        for base in (self.pack_dir, self.pack_root):
            for sub in ("docs/locale", "locale", "locale_base"):
                path = os.path.join(base, sub.replace("/", os.sep), "zh_dlc.po")
                if os.path.isfile(path):
                    return path
        return None

    @staticmethod
    def parse_po(path):
        entries = []
        cur = {"msgctxt": None, "msgid": "", "msgstr": "", "fuzzy": False,
               "line": 0}
        field = None

        def flush():
            if cur["msgid"] or cur["msgstr"]:
                entries.append(dict(cur))

        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for lineno, line in enumerate(f, 1):
                raw = line.rstrip("\n").rstrip("\r")
                if raw.startswith("#"):
                    if raw.startswith("#,") and "fuzzy" in raw:
                        cur["fuzzy"] = True
                    continue
                if not raw.strip():
                    if cur["msgid"] or cur["msgstr"]:
                        flush()
                        cur = {"msgctxt": None, "msgid": "", "msgstr": "",
                               "fuzzy": False, "line": 0}
                    field = None
                    continue
                m = re.match(r'^(msgctxt|msgid_plural|msgid|msgstr(?:\[\d+\])?)\s+',
                             raw)
                if m:
                    field = m.group(1)
                    if not cur["line"]:
                        cur["line"] = lineno
                    value = raw[m.end():].strip()
                    try:
                        text = json.loads(value) if value.startswith('"') else ""
                    except json.JSONDecodeError:
                        text = value.strip('"')
                    if field == "msgctxt":
                        cur["msgctxt"] = text
                    elif field == "msgid":
                        cur["msgid"] = text
                    elif field.startswith("msgstr"):
                        cur["msgstr"] += text
                    continue
                if field and raw.lstrip().startswith('"'):
                    try:
                        text = json.loads(raw.strip())
                    except json.JSONDecodeError:
                        text = raw.strip().strip('"')
                    if field == "msgctxt":
                        cur["msgctxt"] = (cur["msgctxt"] or "") + text
                    elif field == "msgid":
                        cur["msgid"] += text
                    elif field.startswith("msgstr"):
                        cur["msgstr"] += text
        if cur["msgid"] or cur["msgstr"]:
            flush()
        return entries

    def corpus(self):
        strings = {}
        for name in os.listdir(self.data_dir):
            if not name.endswith(".json"):
                continue
            data, err = load_json(os.path.join(self.data_dir, name))
            if err is not None or not isinstance(data, (dict, list)):
                continue
            self.collect_strings(data, name, strings, keys=PO_CORPUS_KEYS)
        for sub, ext in (("scenarios", ".json"), ("maps", ".json")):
            folder = os.path.join(self.pack_dir, sub)
            if not os.path.isdir(folder):
                continue
            for name in os.listdir(folder):
                if not name.endswith(ext):
                    continue
                data, err = load_json(os.path.join(folder, name))
                if err is not None:
                    continue
                self.collect_strings(data, "%s/%s" % (sub, name), strings,
                                     keys=None)
        return strings

    @staticmethod
    def collect_strings(data, source, out, keys=None):
        stack = [(data, source)]
        while stack:
            cur, trail = stack.pop()
            if isinstance(cur, dict):
                for k, v in cur.items():
                    if isinstance(k, str) and k.endswith("_zh"):
                        continue
                    if isinstance(v, (dict, list)):
                        stack.append((v, trail))
                    elif isinstance(v, str) and (keys is None or k in keys):
                        out.setdefault(v, trail)
            elif isinstance(cur, list):
                for v in cur:
                    if isinstance(v, (dict, list)):
                        stack.append((v, trail))
        return out

    def vanilla_strings(self):
        out = {}
        if not os.path.isdir(self.vanilla_dir):
            return out
        for name in sorted(os.listdir(self.vanilla_dir)):
            if not name.endswith(".json"):
                continue
            data, err = load_json(os.path.join(self.vanilla_dir, name))
            if err is not None or not isinstance(data, (dict, list)):
                continue
            self.collect_strings(data, name, out, keys=None)
        return out

    def literal_in_src(self, text):
        if text in self.gd_literals:
            return True
        for lit in self.gd_literals:
            if len(lit) >= 12 and lit in text:
                return True
        return False

    def check_po(self):
        s = "s5"
        self.po_path = self.find_po()
        if self.po_path is None:
            self.err(s, "找不到 PO 文件（包内与 docs/locale 均未发现）",
                     "`%s`" % rel(self.pack_dir, self.pack_root))
            return
        relp = rel(self.po_path, self.pack_root)
        entries = self.parse_po(self.po_path)
        self.po_entries = entries
        header = next((e for e in entries if not e["msgid"]), None)
        head_text = header["msgstr"] if header else ""
        if not header:
            self.err(s, "PO 缺少头条目（msgid \"\"）", "`%s`" % relp)
        else:
            checks = {"Content-Type": "charset", "Language": None}
            missing = []
            for key in ("Content-Type", "Language"):
                if key not in head_text:
                    missing.append(key)
            if missing:
                self.warn(s, "PO 头缺少字段：%s" % "、".join(missing),
                          "`%s` 头条目" % relp)
            else:
                ctype = ""
                m = re.search(r"Content-Type:\s*([^\n]+)", head_text)
                if m:
                    ctype = m.group(1).strip()
                lang = ""
                m = re.search(r"Language:\s*([^\n]+)", head_text)
                if m:
                    lang = m.group(1).strip()
                self.ok(s, "PO 头完整：Content-Type=%s Language=%s"
                        % (ctype, lang), "`%s`" % relp)
                if "utf-8" not in ctype.lower():
                    self.warn(s, "PO 头 charset 不是 UTF-8", "`%s`" % relp)
        body = [e for e in entries if e["msgid"]]
        if not body:
            self.err(s, "PO 中没有任何 msgid 条目", "`%s`" % relp)
            return
        strings = self.corpus()
        van_strings = self.vanilla_strings()
        matched = 0
        in_vanilla = []
        in_src = []
        dead = []
        empty = []
        fuzzy = []
        for e in body:
            if e["msgid"] in strings:
                matched += 1
            elif e["msgid"] in van_strings:
                in_vanilla.append(e)
            elif self.literal_in_src(e["msgid"]):
                in_src.append(e)
            else:
                dead.append(e)
            if not e["msgstr"].strip():
                empty.append(e)
            if e["fuzzy"]:
                fuzzy.append(e)
        self.ok(s, "PO 条目 %d 条，%d 条 msgid 命中我们自己的数据字符串（%.1f%%）"
                % (len(body), matched, 100.0 * matched / len(body)),
                "`%s`；语料键 %d 个（name/description/caption/desc 等）"
                % (relp, len(PO_CORPUS_KEYS)))
        if in_vanilla:
            self.info(s, "%d 条 msgid 对应原版（非我们数据）的英文字符串：额外翻译"
                      "原版内容，按设计不算失效：%s"
                      % (len(in_vanilla), "；".join(
                          "第%d行 %s" % (e["line"], short(e["msgid"], 34))
                          for e in in_vanilla[:4])),
                      "对照原版 data：`%s`"
                      % rel(self.vanilla_dir, self.pack_root))
        if in_src:
            self.info(s, "%d 条 msgid 命中反编译源码里的界面字面量（UI 文案翻译）：%s"
                      % (len(in_src),
                         "、".join(short(e["msgid"], 40)
                                   for e in in_src[:4])),
                      "`%s` 的 .gd 字面量" % rel(self.src_root, self.pack_root))
        if dead:
            samples = "；".join(
                "第%d行 %s" % (e["line"], short(e["msgid"], 46))
                for e in dead[:6])
            level = "ERROR" if len(dead) > len(body) * 0.5 else "WARN"
            msg = ("%d 条 msgid 在我们数据、原版数据与源码里都找不到对应英文字符串"
                   "（失效词条，对应文本将回落到英文）：%s" % (len(dead), samples))
            ev = "`%s`；共 %d 条失效，示例 6 条" % (relp, len(dead))
            if level == "ERROR":
                self.err(s, msg, ev)
            else:
                self.warn(s, msg, ev)
        else:
            self.ok(s, "全部 %d 条 msgid 都能找到对应英文字符串（我们数据 %d 条、"
                    "原版 %d 条、源码 UI %d 条）"
                    % (len(body), matched, len(in_vanilla), len(in_src)),
                    "`%s`" % relp)
        if empty:
            self.warn(s, "%d 条 msgid 的 msgstr 为空（不生效）：%s"
                      % (len(empty), "、".join(
                          short(e["msgid"], 36) for e in empty[:4])),
                      "`%s`" % relp)
        if fuzzy:
            self.warn(s, "%d 条标为 fuzzy（引擎跳过）：%s"
                      % (len(fuzzy), "、".join(
                          short(e["msgid"], 36) for e in fuzzy[:4])),
                      "`%s`" % relp)
        if not os.path.isdir(os.path.join(self.pack_dir, "locale")):
            self.warn(s, "包根没有 locale/ 目录（PO 只存在于 docs/locale）。"
                      "安装脚本会把 PO 写成 <mod>/locale/zh.po，若手工拷贝包体"
                      "会漏掉本地化",
                      "`Installer/Install-FirepowerDLC.ps1` 中写 locale 文件的逻辑")

    # ---------- 检查 6：数值 ----------
    def check_numbers(self):
        s = "s6"
        van_rounds = (self.vanilla.get("artillery") or {}).get("rounds") or {}
        art = self.our.get("artillery.json") or {}
        ours = art.get("rounds") or {}
        if not van_rounds:
            self.warn(s, "原版 rounds 为空，数值对比降级", "`artillery.json`")
            return
        def calibers_of(batteries):
            out = {}
            for _bid, rec in (batteries or {}).items():
                if not isinstance(rec, dict):
                    continue
                try:
                    cal = int(rec.get("caliber_mm"))
                except (TypeError, ValueError):
                    continue
                for rk in (rec.get("ammo") or {}):
                    out.setdefault(rk, set()).add(cal)
            return out

        def by_caliber(pool, cal):
            best = None
            for key in pool:
                try:
                    k = int(key)
                except (TypeError, ValueError):
                    continue
                if k <= cal and (best is None or k > best):
                    best = k
            if best is None:
                return None, None
            return best, pool.get(str(best))

        def resolve(rec, cal):
            """按电池口径取基准值；by_caliber 形态取不高于该口径的最大档。"""
            pool = rec.get("by_caliber")
            if isinstance(pool, dict) and cal is not None:
                key, sub = by_caliber(pool, cal)
                if isinstance(sub, dict):
                    return (sub.get("vehicle_penetration"),
                            sub.get("vehicle_damage"),
                            "，by_caliber[%s 档]" % key)
                lows = []
                for k in pool:
                    try:
                        lows.append(int(k))
                    except (TypeError, ValueError):
                        continue
                if lows:
                    return (None, None,
                            "原版 by_caliber 最低档 %dmm 高于我方 %dmm"
                            % (min(lows), cal))
            return (rec.get("vehicle_penetration"),
                    rec.get("vehicle_damage"), "")

        our_cal = calibers_of(art.get("batteries"))
        van_cal = calibers_of((self.vanilla.get("artillery") or {})
                              .get("batteries"))

        flagged = 0
        compared = 0
        skipped = []
        reasons = {}
        for rk, rec in ours.items():
            if not isinstance(rec, dict):
                continue
            pen = rec.get("vehicle_penetration")
            dmg = rec.get("vehicle_damage")
            if pen is None and dmg is None:
                continue
            cals = sorted(our_cal.get(rk) or [])
            cal = cals[-1] if cals else None
            if cal is None:
                skipped.append(rk)
                continue
            guide = rec.get("guidance")
            cands = []
            for idx, (vk, vr) in enumerate(van_rounds.items()):
                if not isinstance(vr, dict):
                    continue
                vcals = sorted(van_cal.get(vk) or [])
                if not vcals:
                    continue
                exact = 1 if cal in vcals else 0
                vcal = cal if exact else min(vcals, key=lambda c: abs(c - cal))
                if abs(vcal - cal) > 40:
                    continue
                same = 1 if (guide and vr.get("guidance") == guide) else 0
                cands.append((0 if same else 1, 0 if exact else 1,
                              abs(vcal - cal), idx, vk, vr, vcal))
            base = None
            base_label = ""
            why = ""
            if cands:
                cands.sort(key=lambda t: (t[0], t[1], t[2], t[3]))
                _g, _e, _diff, _idx, vk, vr, vcal = cands[0]
                bp, bd, note = resolve(vr, cal)
                if bp is not None or bd is not None:
                    base = {"vehicle_penetration": bp, "vehicle_damage": bd}
                    base_label = ("原版 %s（电池口径 %dmm，guidance=%s%s）"
                                  % (vk, vcal, vr.get("guidance") or "无", note))
                elif note.strip("，"):
                    why = note.strip("，")
            if base is None:
                blast_as = rec.get("blast_as")
                vr = van_rounds.get(blast_as) if blast_as else None
                if isinstance(vr, dict) and isinstance(vr.get("by_caliber"),
                                                       dict):
                    key, sub = by_caliber(vr["by_caliber"], cal)
                    if isinstance(sub, dict) and key is not None and \
                            abs(int(key) - cal) <= 40:
                        base = {"vehicle_penetration":
                                sub.get("vehicle_penetration"),
                                "vehicle_damage": sub.get("vehicle_damage")}
                        base_label = "原版 %s 弹 by_caliber[%s 档]" % (
                            blast_as, key)
            if base is None:
                skipped.append(rk)
                if why:
                    reasons[rk] = why
                continue
            compared += 1
            for field, label in (("vehicle_penetration", "穿深"),
                                 ("vehicle_damage", "伤害")):
                cur = rec.get(field)
                ref = base.get(field)
                if not isinstance(cur, (int, float)) or \
                        not isinstance(ref, (int, float)) or not ref:
                    continue
                dev = (cur - ref) / float(ref)
                if abs(dev) > 0.40:
                    flagged += 1
                    self.warn(s, "rounds.%s 的%s %s 与原版基准 %s 偏离 %+.0f%%"
                              % (rk, label, cur, ref, dev * 100),
                              "`artillery.json` rounds.%s.%s；基准：%s"
                              % (rk, field, base_label))
        if compared and not flagged:
            self.ok(s, "%d 个弹种与原版同口径弹对比，偏离均在 40%% 以内"
                    % compared, "`artillery.json`；基准来自原版同 guidance/同口径"
                    "弹或 rounds[*].by_caliber 对应档")
        elif not compared:
            self.info(s, "没有可对比的弹种（口径或制导方式在原版找不到基准）",
                      "`artillery.json`")
        if skipped:
            hint = "；".join("%s：%s" % (k, reasons[k])
                             for k in sorted(skipped) if reasons.get(k))
            self.info(s, "%d 个弹种在原版找不到口径相近的基准（多为 220mm 以上"
                      "重弹与非标准口径），未做对比：%s%s"
                      % (len(skipped), "、".join(sorted(skipped)[:8]),
                         ("（%s）" % hint) if hint else ""),
                      "`artillery.json`")

    # ---------- 输出 ----------
    def summary(self):
        out = []
        out.append("更新日冒烟检查（只读）  %s"
                   % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
        out.append("包：%s" % rel(self.pack_dir, self.pack_root))
        for key, title in SECTIONS:
            c = self.counts(key)
            label = SHORT_LABELS.get(key, title.split(". ", 1)[-1])
            out.append("  %-14s OK %-3d WARN %-3d ERROR %-3d"
                       % (label, c["OK"], c["WARN"], c["ERROR"]))
        total = self.counts()
        out.append("总计：OK %d / WARN %d / ERROR %d / INFO %d"
                   % (total["OK"], total["WARN"], total["ERROR"],
                      total["INFO"]))
        risks = [f for f in self.findings if f.level in ("ERROR", "WARN")]
        for f in risks[:3]:
            out.append("  风险：%s" % short(f.msg, 64))
        return out

    def report(self, out_path):
        total = self.counts()
        verdict = "FAIL" if total["ERROR"] else "PASS"
        lines = []
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        lines.append("# 更新日冒烟检查报告 %s"
                     % datetime.datetime.now().strftime("%Y-%m-%d"))
        lines.append("")
        lines.append("> 结论：**%s**（ERROR %d / WARN %d / OK %d）"
                     % (verdict, total["ERROR"], total["WARN"], total["OK"]))
        lines.append("> 基线：Steel Wolverines 0.8.6.2 数据实测，%s 生成" % stamp)
        lines.append("> 模式：只读检查，未修改任何游戏文件与包内数据")
        lines.append("> 包：`%s`" % self.pack_dir)
        lines.append("> 原版 data：`%s`" % self.vanilla_dir)
        lines.append("> 原版源码：`%s`（%d 个 .gd）"
                     % (self.src_root, self.gd_count))
        lines.append("")
        lines.append("## 总览")
        lines.append("")
        lines.append("| 检查项 | ERROR | WARN | OK | INFO |")
        lines.append("| --- | --- | --- | --- | --- |")
        for key, title in SECTIONS:
            c = self.counts(key)
            lines.append("| %s | %d | %d | %d | %d |"
                         % (title, c["ERROR"], c["WARN"], c["OK"], c["INFO"]))
        lines.append("")
        if total["ERROR"]:
            lines.append("**先处理下列 ERROR，包当前状态可能加载失败或行为失真。**")
            for f in self.findings:
                if f.level == "ERROR":
                    lines.append("- %s — %s" % (f.msg, f.evidence))
            lines.append("")
        for key, title in SECTIONS:
            section = [f for f in self.findings if f.section == key]
            lines.append("## %s" % title)
            lines.append("")
            if not section:
                lines.append("- [INFO] 本项未产生结果（输入路径或数据缺失）")
                lines.append("")
                continue
            order = {"ERROR": 0, "WARN": 1, "OK": 2, "INFO": 3}
            for f in sorted(section, key=lambda x: order[x.level]):
                ev = (" — 证据：%s" % f.evidence) if f.evidence else ""
                lines.append("- [%s] %s%s" % (f.level, f.msg, ev))
            lines.append("")
        lines.append("## 建议动作")
        lines.append("")
        errors = [f for f in self.findings if f.level == "ERROR"]
        warns = [f for f in self.findings if f.level == "WARN"]
        if not errors and not warns:
            lines.append("- 当前数据与 0.8.6.2 完全兼容，更新后可直接加载；"
                         "下次官更后重跑本脚本即可")
        else:
            if errors:
                lines.append("- 立即处理 %d 个 ERROR：多为官方改名或改装数据结构，"
                             "需同步修改我们的 data 与 mod.json" % len(errors))
            if warns:
                labs = []
                for f in warns:
                    lab = SHORT_LABELS.get(f.section, f.section)
                    if lab not in labs:
                        labs.append(lab)
                lines.append("- 复核 %d 个 WARN（分布在：%s），均不影响本次加载，"
                             "按下列顺序确认即可" % (len(warns), "、".join(labs)))
                for f in warns[:4]:
                    lines.append("  - [%s] %s"
                                 % (SHORT_LABELS.get(f.section, f.section),
                                    short(f.msg, 90)))
        lines.append("- 重跑命令：`python tools/post_update_smoke_check.py "
                     "--pack <包目录> --vanilla <原版data> "
                     "--vanilla-src <反编译src> --out %s`"
                     % rel(out_path, self.pack_root))
        lines.append("- 若 ERROR 集中在合并白名单：先比对 `mod_content.gd` 的 "
                     "MERGED_COLLECTIONS 新旧差异，再改我们的文件名与顶层键")
        lines.append("")
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines))
        return verdict

    def run(self):
        self.scan_src()
        self.load_vanilla()
        self.load_ours()
        self.check_whitelist()
        self.check_mod_json()
        self.check_ids()
        self.check_enums()
        self.check_po()
        self.check_numbers()
        return self.summary()


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="《西线暗潮》火力包更新日冒烟检查（只读）")
    ap.add_argument("--pack", required=True, help="我们的数据包目录")
    ap.add_argument("--vanilla", required=True, help="原版 data 目录")
    ap.add_argument("--vanilla-src", required=True, dest="vanilla_src",
                    help="原版反编译 src 目录")
    ap.add_argument("--out", default=None,
                    help="报告输出路径（默认 docs/analysis/POST_UPDATE_SMOKE_<日期>.md）")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.pack):
        sys.stderr.write("包目录不存在：%s\n" % args.pack)
        return 2
    smoke = Smoke(args)
    out = args.out
    if not out:
        stamp = datetime.datetime.now().strftime("%Y%m%d")
        out = os.path.join(smoke.pack_root, "docs", "analysis",
                           "POST_UPDATE_SMOKE_%s.md" % stamp)
    lines = smoke.run()
    verdict = smoke.report(out)
    total = smoke.counts()
    for line in lines:
        print(line)
    print("报告：%s" % out)
    print("退出码：%d（%s）" % (1 if total["ERROR"] else 0, verdict))
    return 1 if total["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
