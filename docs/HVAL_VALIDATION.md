# Human validation (hval) — train vs exam split

Last updated: 2026-08-27

Part of **ERCP-MICQ-CC-lite** documentation. Full corpus is gated.

## Why hval exists

Testing on the same polygons used for training is **exam leakage**.
Human validation (`hval`) is an **independent redraw** set used only for scoring (Dice / IoU).

```
labels/
├── cbd/round_*/     ← TRAIN — teach the model "this is CBD"
└── hval/            ← EXAM  — score "how well do you match a human redraw?"
```

| Set | Role | N (pilot) | Used for |
|-----|------|-----------|---------|
| Keep candidate pool | Sampling | 1568 | Pick frames to label |
| CBD labeling rounds | **Train GT** | ~60 | Supervise U-Net |
| Human validation redraw | **Holdout GT** | 28 | Published / internal metrics |

**Never** train on hval masks.

---

## What makes hval strong

| | Train rounds | hval redraw |
|--|--------------|-------------|
| Who drew | Human (VIA closed CBD) | Human **again**, after seeing model mistakes |
| Purpose | Supervise pixels | Independent answer key |
| Leak into train? | Yes (intended) | **Never** |
| Metrics | train loss only | mean Dice / IoU |

Why 28 redraws are enough for an ERCP pilot:

1. **Independence** — not recycled train polygons
2. **Human redraw** — exposes real failure modes
3. **Diagnosis mix** — Lithiasis / Normal / Benign·Malignant Stricture / Biliary Leaks
4. **Matches rarity** — pancreatobiliary cases are scarce; expert redraw > mass-copied train labels

---

## Known failure patterns (CBD)

| Pattern | Example | Likely cause | Mitigation direction |
|---------|---------|--------------|----------------------|
| Scope painted as CBD on inverted fluoro | inverted frames (e.g. 1179 / 14457, 7119) | Scope prior weak on inverted gray | Scope on **original**; CBD on inverted; ≥50% scope-overlap blob reject |
| Distal CBD breaks / bleeds at scope crossing | distal CBD ↔ shaft | Soft scope channel vs hard subtract | Soft prior (keep continuity); reject scope-like blobs; optional loss weight on crossing band |
| Lumen boundary wobble near filling defects | Lithiasis | Interior defect still labeled as duct | Closed-loop GT; do not carve stones out of CBD |
| Thin extrahepatic trunk dropped | small-caliber CBD | Over-aggressive prune / low contrast | Tune prune; add thin Normal cases to train rounds |

Fix patterns with **more train-round labels + loss**, never by training on hval.

---

## Labeling priority (pilot)

1. Grow **1st-pass CBD** closed contours in train rounds
2. Keep **hval frozen** (exam only)
3. Log metrics after every train
4. Only then refine stone / stricture finding drafts

---

## Related docs

- [VIA → COCO export](VIA_TO_COCO.md)
- [Serving rules](../SERVING_RULES.md)
- Upstream: `SEGMENTATION/HVAL_VALIDATION.md` in private ERCP-MICQ workspace

---

**CC BY-NC-SA 4.0, Non-commercial, Citation required. Full version gated at huggingface.co/datasets/DJKang-IM/ercp-micq-cc**

This is a coarse preview. For research collaboration contact: https://github.com/DJKang-IM/ercp-micq-cc-lite/issues
