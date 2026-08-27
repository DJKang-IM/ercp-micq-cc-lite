---
license: cc-by-nc-sa-4.0
task_categories:
  - image-segmentation
language:
  - en
tags:
  - medical
  - ercp
  - fluoroscopy
  - bile-duct
  - coarse-preview
pretty_name: ERCP-MICQ-CC-lite
size_categories:
  - n<1K
---

# ERCP-MICQ-CC-lite

Full corpus available under NDA for research collaboration / employment. Contact: drkangim@naver.com

Original data containing identifiable information cannot be released publicly without IRB approval.

Coarse-grained **preview** of ERCP fluoroscopy segmentation labels from the ERCP-MICQ / MIQR-CC pilot.
This is **not** the full-resolution research corpus.

## What you get (lite)

| Asset | Resolution | Notes |
|-------|------------|-------|
| Preview JPEG | max **256 px** | downsampled fluoro frame |
| Masks PNG | max **256 px** | simplified binary masks per class |
| COCO JSON | full coords in source space | export via `scripts/via_to_coco.py` |
| VIA JSON | polygon metadata only | no original pixels in repo |

**Not included:** full-resolution masks, original DICOM/PNG, bulk download of all assets.

## Classes (segmentation)

| VIA `class` | COCO name | Shape |
|-------------|-----------|-------|
| `duct` | `extrahepatic_cbd` | closed polygon |
| `scope` | `endoscope` | polyline → buffered polygon in COCO export |
| `stone` | `filling_defect_stone` | polygon (algorithm draft) |
| `stricture` | `caliber_stricture` | polygon (algorithm draft) |

Image-level diagnosis (`Lithiasis`, `Normal`, `Malignant Stricture`, `Benign Stricture`, `Biliary Leaks`) is stored in COCO `images[].diagnosis_label` — **not** a pixel class.

## Access tiers

| Tier | Where | Content |
|------|-------|---------|
| **Lite (this repo)** | Hugging Face public preview | 256 px coarse masks + metadata |
| **Full (gated)** | [huggingface.co/datasets/DJKang-IM/ercp-micq-cc](https://huggingface.co/datasets/DJKang-IM/ercp-micq-cc) | request access — full labels + collaboration |

## Citation

```bibtex
@dataset{ercp_micq_cc_lite_2026,
  title  = {ERCP-MICQ-CC-lite: Coarse ERCP CBD Segmentation Preview},
  author = {ERCP-MICQ Team},
  year   = {2026},
  note   = {Derived from MIQR-CC (Figshare 10.6084/m9.figshare.31079236)}
}
```

Base images: MIQR-CC, CC BY 4.0 — [doi:10.6084/m9.figshare.31079236](https://doi.org/10.6084/m9.figshare.31079236)

## Build (maintainers)

From a machine with local MIQR-CC `processed/` (not committed):

```bat
cd ercp-micq-cc-lite
pip install numpy pandas opencv-python Pillow

python scripts/via_to_coco.py ^
  --via-glob "../SEGMENTATION/labels/cbd/round_*/labeled*.json" ^
  --via "../SEGMENTATION/labels/scope/scope_100.json" ^
  --meta "../MIQR-CC-Dataset/metadata.csv" ^
  --out data/coco/instances_train.json

python scripts/build_coarse_lite.py ^
  --images-root "../MIQR-CC-Dataset" ^
  --meta "../MIQR-CC-Dataset/metadata.csv"
```

See [docs/VIA_TO_COCO.md](docs/VIA_TO_COCO.md) for export details.

See [docs/HVAL_VALIDATION.md](docs/HVAL_VALIDATION.md) for **train vs human-validation (hval)** split and known CBD failure patterns.

## Serving rules (API / Space)

See [SERVING_RULES.md](SERVING_RULES.md).

---

**CC BY-NC-SA 4.0, Non-commercial, Citation required. Full version gated at [huggingface.co/datasets/DJKang-IM/ercp-micq-cc](https://huggingface.co/datasets/DJKang-IM/ercp-micq-cc)**

This is a coarse preview. For research collaboration contact: [GitHub Issues](https://github.com/DJKang-IM/ercp-micq-cc-lite/issues).
