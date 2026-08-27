#!/usr/bin/env python3
"""Export VIA JSON annotation projects to COCO instances format.

Supports ERCP-MICQ region classes: duct (polygon), scope (polyline → buffered polygon),
stone / stricture (polygon). Merges multiple VIA files into one COCO JSON.

Usage:
  python via_to_coco.py --via ../SEGMENTATION/labels/cbd/round_10/labeled_20260821.json \\
      --meta ../../MIQR-CC-Dataset/metadata.csv \\
      --out ../data/coco/instances_cbd_round10.json

  python via_to_coco.py --via-glob "../../SEGMENTATION/labels/cbd/round_*/labeled*.json" \\
      --merge --out ../data/coco/instances_cbd_all.json
"""
from __future__ import annotations

import argparse
import glob
import json
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

LICENSE = {
    "id": 1,
    "name": "CC BY-NC-SA 4.0",
    "url": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
}

INFO = {
    "description": "ERCP-MICQ-CC-lite — coarse ERCP CBD/scope annotations (VIA → COCO export)",
    "version": "lite-0.1",
    "year": datetime.now(timezone.utc).year,
    "contributor": "ERCP-MICQ team",
    "url": "https://huggingface.co/datasets/DJKang-IM/ercp-micq-cc",
    "date_created": datetime.now(timezone.utc).isoformat(),
}

# VIA region class → COCO category (supercategory, name)
CATEGORY_MAP = {
    "duct": ("anatomy", "extrahepatic_cbd"),
    "scope": ("device", "endoscope"),
    "stone": ("finding", "filling_defect_stone"),
    "stricture": ("finding", "caliber_stricture"),
}


def load_meta(meta_csv: Path | None) -> pd.DataFrame | None:
    if meta_csv is None or not meta_csv.exists():
        return None
    return pd.read_csv(meta_csv)


def image_size(filename: str, meta: pd.DataFrame | None, images_root: Path | None) -> tuple[int, int]:
    if images_root:
        for stem in (filename, Path(filename).name):
            for base in (images_root, images_root / "processed"):
                p = base / stem
                if not p.suffix:
                    p = p.with_suffix(".png")
                if p.exists():
                    import PIL.Image

                    with PIL.Image.open(p) as im:
                        return im.size  # w, h
    if meta is not None:
        hit = meta[meta["processed_image_path"].astype(str).str.endswith(filename)]
        if not hit.empty:
            row = hit.iloc[0]
            if images_root:
                p = images_root / row["processed_image_path"]
                if p.exists():
                    import PIL.Image

                    with PIL.Image.open(p) as im:
                        return im.size
    return 512, 512  # fallback when pixels unavailable (metadata-only export)


def polyline_to_polygon(xs: list, ys: list, half_width: float = 4.0) -> list[float]:
    """Buffer a polyline into a closed polygon for COCO segmentation."""
    pts = np.stack([np.asarray(xs, dtype=np.float32), np.asarray(ys, dtype=np.float32)], axis=1)
    if len(pts) < 2:
        return []
    left, right = [], []
    for i in range(len(pts)):
        if i == 0:
            tangent = pts[1] - pts[0]
        elif i == len(pts) - 1:
            tangent = pts[-1] - pts[-2]
        else:
            tangent = pts[i + 1] - pts[i - 1]
        norm = np.linalg.norm(tangent)
        if norm < 1e-6:
            continue
        perp = np.array([-tangent[1], tangent[0]], dtype=np.float32) / norm * half_width
        left.append(pts[i] + perp)
        right.append(pts[i] - perp)
    if not left:
        return []
    ring = left + right[::-1]
    flat: list[float] = []
    for x, y in ring:
        flat.extend([float(x), float(y)])
    return flat


def polygon_flat(xs: list, ys: list) -> list[float]:
    flat: list[float] = []
    for x, y in zip(xs, ys):
        flat.extend([float(x), float(y)])
    return flat


def bbox_from_seg(flat: list[float]) -> list[float]:
    xs = flat[0::2]
    ys = flat[1::2]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    return [x0, y0, x1 - x0, y1 - y0]


def area_from_seg(flat: list[float]) -> float:
    pts = np.array([[flat[i], flat[i + 1]] for i in range(0, len(flat), 2)], dtype=np.float32)
    if len(pts) < 3:
        return 0.0
    return float(abs(cv2.contourArea(pts)))


def build_categories() -> tuple[list[dict], dict[str, int]]:
    categories: list[dict] = []
    name_to_id: dict[str, int] = {}
    for i, (via_cls, (supercat, coco_name)) in enumerate(CATEGORY_MAP.items(), start=1):
        categories.append({"id": i, "name": coco_name, "supercategory": supercat})
        name_to_id[via_cls] = i
    return categories, name_to_id


def via_to_coco(
    via_paths: list[Path],
    meta_csv: Path | None = None,
    images_root: Path | None = None,
    polyline_half_width: float = 4.0,
) -> dict:
    meta = load_meta(meta_csv)
    categories, cls_to_cat = build_categories()
    coco = {
        "info": dict(INFO),
        "licenses": [LICENSE],
        "categories": categories,
        "images": [],
        "annotations": [],
    }

    image_id_by_filename: dict[str, int] = {}
    next_image_id = 1
    next_ann_id = 1

    for via_path in via_paths:
        data = json.loads(via_path.read_text(encoding="utf-8"))
        source_tag = via_path.parent.name + "/" + via_path.stem
        for rec in data.get("_via_img_metadata", {}).values():
            filename = Path(rec["filename"]).name
            if filename not in image_id_by_filename:
                w, h = image_size(filename, meta, images_root)
                fa = rec.get("file_attributes") or {}
                coco["images"].append(
                    {
                        "id": next_image_id,
                        "file_name": filename,
                        "width": w,
                        "height": h,
                        "license": LICENSE["id"],
                        "via_source": source_tag,
                        "diagnosis_label": fa.get("Label", ""),
                        "patient_id": fa.get("patient_id", ""),
                    }
                )
                image_id_by_filename[filename] = next_image_id
                next_image_id += 1

            image_id = image_id_by_filename[filename]
            for region in rec.get("regions") or []:
                sa = region.get("shape_attributes") or {}
                ra = region.get("region_attributes") or {}
                via_cls = ra.get("class", "")
                if via_cls not in cls_to_cat:
                    continue
                shape = sa.get("name", "")
                seg_flat: list[float] = []
                if shape == "polygon":
                    seg_flat = polygon_flat(sa.get("all_points_x", []), sa.get("all_points_y", []))
                elif shape == "polyline":
                    seg_flat = polyline_to_polygon(
                        sa.get("all_points_x", []),
                        sa.get("all_points_y", []),
                        half_width=polyline_half_width,
                    )
                else:
                    continue
                if len(seg_flat) < 6:
                    continue
                coco["annotations"].append(
                    {
                        "id": next_ann_id,
                        "image_id": image_id,
                        "category_id": cls_to_cat[via_cls],
                        "segmentation": [seg_flat],
                        "area": area_from_seg(seg_flat),
                        "bbox": bbox_from_seg(seg_flat),
                        "iscrowd": 0,
                        "via_class": via_cls,
                    }
                )
                next_ann_id += 1

    return coco


def main() -> None:
    ap = argparse.ArgumentParser(description="VIA JSON → COCO instances export")
    ap.add_argument("--via", action="append", default=[], help="VIA JSON path (repeatable)")
    ap.add_argument("--via-glob", default="", help="Glob for VIA JSON files")
    ap.add_argument("--meta", type=Path, default=None, help="MIQR-CC metadata.csv for image sizes")
    ap.add_argument("--images-root", type=Path, default=None, help="Optional processed/ root for width/height")
    ap.add_argument("--out", type=Path, required=True, help="Output COCO JSON path")
    ap.add_argument("--polyline-width", type=float, default=4.0, help="Half-width px for scope polyline buffer")
    args = ap.parse_args()

    paths: list[Path] = [Path(p) for p in args.via]
    if args.via_glob:
        paths.extend(Path(p) for p in sorted(glob.glob(args.via_glob, recursive=True)))
    paths = sorted({p.resolve() for p in paths if p.exists()})
    if not paths:
        raise SystemExit("no VIA JSON files found")

    coco = via_to_coco(paths, args.meta, args.images_root, args.polyline_width)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(coco, indent=2), encoding="utf-8")
    print(
        "wrote",
        args.out,
        "| images",
        len(coco["images"]),
        "| annotations",
        len(coco["annotations"]),
        "| from",
        len(paths),
        "VIA files",
    )


if __name__ == "__main__":
    main()
