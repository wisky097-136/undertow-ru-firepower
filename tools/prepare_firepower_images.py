#!/usr/bin/env python3
"""Batch download (or ingest from local raw_images/) and center-crop portraits
for undertow_ru_firepower. Saves 100% of LLM tokens for image handling.

Usage:
    python3 tools/prepare_firepower_images.py
    python3 tools/prepare_firepower_images.py --local-only --raw-dir raw_images
"""
import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("Please install Pillow first: pip install Pillow")

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "modpack" / "undertow_ru_firepower" / "data" / "image_manifest.json"
OUT_DIR = ROOT / "modpack" / "undertow_ru_firepower" / "assets" / "portraits"


def download_image(url: str, dest: Path) -> bool:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            dest.write_bytes(resp.read())
        return True
    except Exception as exc:
        print(f"  [WARN] Failed download {dest.name}: {exc}")
        return False


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", default=str(ROOT / "raw_images"))
    parser.add_argument("--local-only", action="store_true")
    args = parser.parse_args()

    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    target_w, target_h = data.get("target_size", [640, 360])
    fmt = data.get("output_format", "png").lower()
    raw_dir = Path(args.raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    ok, missing = 0, []
    for unit_id, url in data["items"].items():
        # Check any pre-placed local file first
        local = next((p for p in raw_dir.glob(f"{unit_id}.*") if p.is_file()), None)
        if local is None and not args.local_only:
            tmp = raw_dir / f"{unit_id}.src"
            if download_image(url, tmp):
                local = tmp
        if local is None:
            missing.append(unit_id)
            continue
        try:
            with Image.open(local) as img:
                img = img.convert("RGB")
                cropped = ImageOps.fit(img, (target_w, target_h), method=Image.Resampling.LANCZOS)
                out_path = OUT_DIR / f"{unit_id}.{fmt}"
                cropped.save(out_path)
                print(f"  [OK] {unit_id} -> {out_path.name} ({target_w}x{target_h})")
                ok += 1
        except Exception as exc:
            print(f"  [ERR] Cannot process {unit_id}: {exc}")
            missing.append(unit_id)

    print(f"\nDone: {ok} processed, {len(missing)} missing.")
    if missing:
        print("Missing:", ", ".join(missing))


if __name__ == "__main__":
    main()
