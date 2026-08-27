# VIA JSON → COCO Export Guide

ERCP-MICQ annotations are authored in **VIA (VGG Image Annotator) JSON v2**.
This document explains how to export them to **COCO instances** format for training tools (Detectron2, MMDetection, etc.).

---

## Format comparison

| | VIA JSON | COCO instances |
|---|----------|----------------|
| **Human labels** | ✅ primary | derived export |
| **Image pixels** | not embedded | separate `images/` folder |
| **Scope** | `polyline` | buffered → `polygon` segmentation |
| **CBD** | closed `polygon`, class `duct` | `extrahepatic_cbd` category |
| **Findings** | `stone` / `stricture` draft polygons | optional categories |
| **Diagnosis** | `file_attributes.Label` | custom field on `images[]` |
| **NIfTI / DICOM** | ❌ | ❌ |

**We do not use COCO as the source of truth.** VIA JSON under `SEGMENTATION/labels/` is canonical.

---

## Three ways to export

### 1. VIA GUI (single project)

1. Open project in VIA (`MIQR-CC-bile-duct-candidates/via/MIQR-VIA.exe`)
2. **Annotations → Export Annotations (COCO format)**
3. Save `instances.json`

**Limitations (built-in VIA export):**

- Skips **`polyline`** (scope centerlines) — only `rect`, `circle`, `ellipse`, `polygon`, `point`
- Skips region attributes that are not dropdown/radio/checkbox
- Assigns new integer IDs when VIA image keys are non-numeric

For scope + CBD together, use the Python exporter below.

### 2. Python batch exporter (recommended)

```bat
cd D:\ERCP-MICQ\ercp-micq-cc-lite

python scripts/via_to_coco.py ^
  --via ..\SEGMENTATION\labels\cbd\round_10\labeled_20260821.json ^
  --via ..\SEGMENTATION\labels\cbd\round_20\labeled_260822.json ^
  --via ..\SEGMENTATION\labels\cbd\round_40\labeled_20260822.json ^
  --via ..\SEGMENTATION\labels\cbd\round_50\labeled.json ^
  --via ..\SEGMENTATION\labels\scope\scope_100.json ^
  --via ..\SEGMENTATION\labels\findings\findings_propose.json ^
  --meta ..\MIQR-CC-Dataset\metadata.csv ^
  --images-root ..\MIQR-CC-Dataset\processed ^
  --out data\coco\instances_all.json
```

Or glob:

```bat
python scripts/via_to_coco.py ^
  --via-glob "..\SEGMENTATION\labels\cbd\round_*\labeled*.json" ^
  --meta ..\MIQR-CC-Dataset\metadata.csv ^
  --out data\coco\instances_cbd.json
```

**Scope polyline handling:** centerline is expanded to a fixed-width tube polygon (`--polyline-width 4.0` half-width in pixels). Tune for your downstream task.

### 3. Lite coarse bundle (256 px, publication)

For Hugging Face **ercp-micq-cc-lite** — never ships full-res:

```bat
python scripts/build_coarse_lite.py ^
  --images-root ..\MIQR-CC-Dataset ^
  --meta ..\MIQR-CC-Dataset\metadata.csv ^
  --out data\coarse_256
```

Outputs:

```
data/coarse_256/
  preview_images/{stem}_256.jpg    # max 256 px JPEG
  masks/{stem}_{class}_256.png     # duct | scope | stone | stricture
  manifest.csv
```

Then optionally re-export COCO from merged VIA at coarse resolution by rasterizing masks (future script) or use full-coord COCO + separate coarse PNGs.

---

## COCO schema (ERCP-MICQ extensions)

Standard COCO fields plus ERCP-specific metadata:

```json
{
  "info": { "description": "ERCP-MICQ-CC-lite", "version": "lite-0.1" },
  "licenses": [{ "id": 1, "name": "CC BY-NC-SA 4.0", "url": "..." }],
  "categories": [
    { "id": 1, "name": "extrahepatic_cbd", "supercategory": "anatomy" },
    { "id": 2, "name": "endoscope", "supercategory": "device" },
    { "id": 3, "name": "filling_defect_stone", "supercategory": "finding" },
    { "id": 4, "name": "caliber_stricture", "supercategory": "finding" }
  ],
  "images": [{
    "id": 1,
    "file_name": "1023_image12187.png",
    "width": 512,
    "height": 512,
    "diagnosis_label": "Lithiasis",
    "patient_id": "1023",
    "via_source": "round_10/labeled_20260821"
  }],
  "annotations": [{
    "id": 1,
    "image_id": 1,
    "category_id": 1,
    "segmentation": [[192, 194, 191, 211, "..."]],
    "bbox": [132, 127, 137, 274],
    "area": 12345.0,
    "iscrowd": 0,
    "via_class": "duct"
  }]
}
```

---

## VIA source layout (canonical)

```
SEGMENTATION/labels/
  scope/scope_100.json          polyline, class=scope
  cbd/round_*/labeled*.json   polygon, class=duct
  hval/hval_28_redraw.json    human validation redraw
  findings/findings_propose.json   stone|stricture|duct drafts
```

Example VIA region (CBD):

```json
{
  "shape_attributes": {
    "name": "polygon",
    "all_points_x": [192, 191, 189, "..."],
    "all_points_y": [194, 211, 218, "..."]
  },
  "region_attributes": { "class": "duct" }
}
```

Example file-level diagnosis (not a COCO category):

```json
"file_attributes": { "Label": "Lithiasis", "patient_id": "1023" }
```

---

## Class mapping table

| Layer | Field | Values | Used in training? |
|-------|-------|--------|-------------------|
| Pixel GT | `region_attributes.class` | `duct`, `scope`, `stone`, `stricture` | duct/scope yes; findings draft only |
| Image diagnosis | `file_attributes.Label` | Lithiasis, Normal, Malignant/Benign Stricture, Biliary Leaks | sampling / reporting only |
| Stone vs stricture score | algorithm | `S72/T28` soft % | not in VIA GT — see FINDINGS doc |

---

## Import COCO back into VIA

VIA supports **Import Annotations (COCO format)** from the same menu.
Category dropdown options must match `region_attributes.class` radio/dropdown config in the project `_via_attributes`.

---

## License footer (all published exports)

> CC BY-NC-SA 4.0, Non-commercial, Citation required. Full version gated at [huggingface.co/datasets/DJKang-IM/ercp-micq-cc](https://huggingface.co/datasets/DJKang-IM/ercp-micq-cc)

This is a coarse preview. For research collaboration contact: [GitHub Issues](https://github.com/DJKang-IM/ercp-micq-cc-lite/issues).
