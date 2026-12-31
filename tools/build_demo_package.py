"""Build the player-facing demo installer package.

Layout inside the zip (extract anywhere, run install_firepower.cmd):
  modpack/undertow_ru_firepower/...     data + portraits
  Installer/Install-FirepowerDLC.ps1
  Installer/Uninstall-FirepowerDLC.ps1
  install_firepower.cmd / uninstall_firepower.cmd
  README_安装说明.txt
  docs/ACCEPTANCE.md / docs/COPY_MANIFEST.md
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import time
import zipfile
from pathlib import Path

def _desktop() -> Path:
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

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(r"E:\SteamLibrary\steamapps\workshop\content\1286220\3834750007\sw_work\firepower_v02_work")
VER = json.loads((ROOT / "modpack" / "undertow_ru_firepower" / "mod.json").read_text(encoding="utf-8"))["version"]
PACK = ROOT / "modpack" / "undertow_ru_firepower"
INSTALLER = ROOT / "Installer"
DOCS = ROOT / "docs"
DESKTOP = _desktop()

README_ZH = """西线暗潮 · 俄军场外支援扩展 v{VER}（demo）
========================================

适用：Steel Wolverines 0.8.6.2（Steam / PC）
性质：纯数据 mod + 一键安装器；不改游戏本体、不改原版战役、不替换任何脚本。

【安装】
  1. 解压本压缩包到任意目录（路径不要含中文最稳妥）。
  2. 双击「安装火力包.cmd」（英文名 install_firepower.cmd 是同一份，双击哪个都行）。
  3. 启动游戏 → 遭遇战 / PvP 支援列表里应能看到 10 个俄军炮兵营、6 架机、9 型无人机、3 支精锐步兵。
  4. 想先看会改哪些文件：右键「安装火力包.cmd」→ 用 PowerShell 运行
     Installer\\Install-FirepowerDLC.ps1 -DryRun

【卸载】
  双击「卸载火力包.cmd」（英文名 uninstall_firepower.cmd 同）：删除 mod 目录、恢复安装前的 userdata 快照、自检残留。
  默认不动 SteamWolverines.pck。
  日志在 %APPDATA%\\Godot\\app_userdata\\Steel Wolverines- Modern Armored Combat\\UndertowFirepowerLogs\\

【与 Ryo 汉化 mod 共存】
  安装器会检测 Ryo：有 Ryo 时只装本包的增量 PO（不覆盖 Ryo 词条）；无 Ryo 时装完整中文 PO + 字体。

【已知限制】
  - support_catalog 的解锁/阶段门控在 PvP 不生效（PvP 全开放，用 LP 价格/库存/冷却控节奏）。
  - 第 4 个空袭挂载位没有独立视觉；立绘为占位图；"低可探测"≠雷达不可见。
  - 包内中文文案需与游戏内 PO 配合，若某处仍显示英文请截图回报。

【反馈】
  出问题请附：UndertowFirepowerLogs 下最新日志 + 截图。卸载后应完全复原。
"""


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def main() -> None:
    ts = time.strftime("%Y%m%d_%H%M")
    stage = DESKTOP / f"_stage_firepower_v02_{ts}"
    if stage.exists():
        shutil.rmtree(stage)
    (stage / "modpack").mkdir(parents=True)
    (stage / "docs").mkdir()
    shutil.copytree(PACK, stage / "modpack" / "undertow_ru_firepower")
    (stage / "Installer").mkdir()
    for n in ("Install-FirepowerDLC.ps1", "Uninstall-FirepowerDLC.ps1"):
        shutil.copy2(INSTALLER / n, stage / "Installer" / n)
    for n in ("install_firepower.cmd", "uninstall_firepower.cmd",
              "安装火力包.cmd", "卸载火力包.cmd"):
        shutil.copy2(ROOT / n, stage / n)
    for n in ("ACCEPTANCE.md", "COPY_MANIFEST.md"):
        shutil.copy2(DOCS / n, stage / "docs" / n)
    # locale payload: DLC-only catalogue always; full base PO + Noto fonts for the no-Ryo case
    (stage / "docs" / "locale").mkdir()
    shutil.copy2(DOCS / "locale" / "zh_dlc.po", stage / "docs" / "locale" / "zh_dlc.po")
    locale_base = ROOT / "locale_base"
    if locale_base.exists():
        (stage / "locale_base").mkdir()
        for n in ("zh_base.po", "zh.ttf", "zh-bold.ttf"):
            p = locale_base / n
            if p.exists():
                shutil.copy2(p, stage / "locale_base" / n)
            else:
                print(f"  WARN locale_base/{n} missing (full-Chinese mode will skip it)")
    (stage / "README_安装说明.txt").write_text(README_ZH, encoding="utf-8")

    man = ["# 包内文件 SHA256", "", "| 文件 | 字节 | SHA256 |", "|---|---|---|"]
    for p in sorted(stage.rglob("*")):
        if p.is_file():
            man.append(f"| `{p.relative_to(stage).as_posix()}` | {p.stat().st_size:,} | `{sha(p)}` |")
    (stage / "PACKAGE_MANIFEST.md").write_text("\n".join(man) + "\n", encoding="utf-8")

    zpath = DESKTOP / f"WESTERN_UNDERTOW_FIREPOWER_v{VER}_{ts}.zip"
    if zpath.exists():
        zpath.unlink()
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(stage.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(stage))
    files = [p for p in stage.rglob("*") if p.is_file()]
    print(f"zip   : {zpath}  ({zpath.stat().st_size:,} B)")
    print(f"files : {len(files)}  ({sum(p.stat().st_size for p in files):,} B)")
    print(f"sha256: {sha(zpath)}")
    print(f"stage : {stage}")


if __name__ == "__main__":
    main()
