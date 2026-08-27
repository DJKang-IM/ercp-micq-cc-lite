#!/usr/bin/env python3
"""Build ERCP-MICQ-CC-lite coarse preview assets (256px max, simplified masks).

NEVER writes full-resolution masks or original fluoro frames to the lite bundle.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SEG = ROOT.parent / "SEGMENTATION"
if str(SEG) not in sys.path:
    sys.path.insert(0, str(SEG))

from apply_cbd_redraw import fill_closed_loop  # noqa: E402
from paths import all_cbd_labeled_jsons, cbd_round_labeled_jsons_only, LABELS_SCOPE, LABELS_FINDINGS  # noqa: E402

LITE_SIZE = 256
EPS_FRAC = 0.015  # polygon simplification vs perimeter


def letterbox_hw(h: int, w: int, size: int = LITE_SIZE) -> tuple[float, int, int]:
    scale = size / max(h, w)
    nh, nw = max(1, int(round(h * scale))), max(1, int(round(w * scale)))
    return scale, nh, nw


def resize_mask(mask: np.ndarray, nh: int, nw: int) -> np.ndarray:
    return cv2.resize(mask, (nw, nh), interpolation=cv2.INTER_NEAREST)


def simplify_polygon(xs: list, ys: list, eps_frac: float = EPS_FRAC) -> tuple[list[int], list[int]]:
    pts = np.stack([xs, ys], axis=1).astype(np.float32)
    if len(pts) < 3:
        return xs, ys
    peri = cv2.arcLength(pts, True)
    approx = cv2.approxPolyDP(pts, max(1.0, eps_frac * peri), True)
    xs_o = [int(p[0][0]) for p in approx]
    ys_o = [int(p[0][1]) for p in approx]
    return xs_o, ys_o


def rasterize_regions(
    regions: list,
    h: int,
    w: int,
    scale: float,
    nh: int,
    nw: int,
    class_name: str,
) -> np.ndarray:
    full = np.zeros((h, w), dtype=np.uint8)
    for region in regions:
        ra = region.get("region_attributes") or {}
        if ra.get("class") != class_name:
            continue
        sa = region.get("shape_attributes") or {}
        if sa.get("name") == "polygon":
            xs, ys = simplify_polygon(sa["all_points_x"], sa["all_points_y"])
            full = np.maximum(full, fill_closed_loop((h, w), xs, ys))
        elif sa.get("name") == "polyline" and class_name == "scope":
            # thin tube approximation at coarse scale
            pts = np.stack(
                [np.asarray(sa["all_points_x"]), np.asarray(sa["all_points_y"])],
                axis=1,
            ).round().astype(np.int32)
            cv2.polylines(full, [pts], False, 1, thickness=max(3, int(round(8 * scale))), lineType=cv2.LINE_8)
    small = resize_mask(full, nh, nw)
    return (small > 0).astype(np.uint8) * 255


def load_all_via() -> list[tuple[Path, dict]]:
    bundles: list[tuple[Path, dict]] = []
    globs = [
        *cbd_round_labeled_jsons_only(),
        *all_cbd_labeled_jsons(),
        LABELS_SCOPE / "scope_100.json",
        LABELS_FINDINGS / "findings_propose.json",
    ]
    seen: set[Path] = set()
    for p in globs:
        p = p.resolve()
        if p in seen or not p.exists():
            continue
        seen.add(p)
        bundles.append((p, json.loads(p.read_text(encoding="utf-8"))))
    return bundles


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--images-root", type=Path, required=True, help="MIQR-CC-Dataset root (processed/ inside)")
    ap.add_argument("--meta", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "coarse_256")
    args = ap.parse_args()

    meta = pd.read_csv(args.meta) if args.meta and args.meta.exists() else None
    out_img = args.out / "preview_images"
    out_msk = args.out / "masks"
    out_img.mkdir(parents=True, exist_ok=True)
    out_msk.mkdir(parents=True, exist_ok=True)

    records: list[dict] = []
    by_filename: dict[str, dict] = {}

    for via_path, data in load_all_via():
        for rec in data.get("_via_img_metadata", {}).values():
            fn = Path(rec["filename"]).name
            if fn in by_filename:
                by_filename[fn]["regions"].extend(rec.get("regions") or [])
                continue
            by_filename[fn] = {
                "filename": fn,
                "regions": list(rec.get("regions") or []),
                "file_attributes": rec.get("file_attributes") or {},
                "via_sources": [str(via_path.relative_to(SEG.parent))],
            }

    for fn, item in sorted(by_filename.items()):
        rel = None
        if meta is not None:
            hit = meta[meta["processed_image_path"].astype(str).str.endswith(fn)]
            if not hit.empty:
                rel = hit.iloc[0]["processed_image_path"]
        img_path = args.images_root / (rel or f"processed/{fn}")
        if not img_path.exists():
            print("skip (no image)", fn)
            continue

        rgb = np.array(Image.open(img_path).convert("RGB"))
        h, w = rgb.shape[:2]
        scale, nh, nw = letterbox_hw(h, w)
        preview = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA)
        stem = Path(fn).stem
        Image.fromarray(preview).save(out_img / f"{stem}_256.jpg", quality=72)

        for cls in ("duct", "scope", "stone", "stricture"):
            m = rasterize_regions(item["regions"], h, w, scale, nh, nw, cls)
            if m.any():
                Image.fromarray(m).save(out_msk / f"{stem}_{cls}_256.png")

        fa = item["file_attributes"]
        records.append(
            {
                "filename": fn,
                "patient_id": fa.get("patient_id", ""),
                "diagnosis_label": fa.get("Label", ""),
                "preview_path": f"preview_images/{stem}_256.jpg",
                "lite_max_px": LITE_SIZE,
            }
        )

    pd.DataFrame(records).to_csv(args.out / "manifest.csv", index=False)
    print("lite bundle", args.out, "| samples", len(records))


if __name__ == "__main__":
    main()
