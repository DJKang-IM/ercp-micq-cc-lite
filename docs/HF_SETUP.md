# Hugging Face publish checklist

## One-time

```bat
hf auth login
```

Use a token with **write** access to `DJKang-IM`.

## Publish lite preview

```bat
cd D:\ERCP-MICQ\ercp-micq-cc-lite
scripts\publish_hf.bat
```

Creates / updates:

| Repo | URL | Access |
|------|-----|--------|
| **ercp-micq-cc-lite** | https://huggingface.co/datasets/DJKang-IM/ercp-micq-cc-lite | public preview |
| **ercp-micq-cc** | https://huggingface.co/datasets/DJKang-IM/ercp-micq-cc | create empty → enable **Gated** in Settings |

## After first upload

1. HF dataset **Settings → Gated** → enable on `ercp-micq-cc` only
2. Link GitHub repo in dataset card: `https://github.com/DJKang-IM/ercp-micq-cc-lite`
3. Upload coarse PNGs after local build: `python scripts/build_coarse_lite.py ...`

---

CC BY-NC-SA 4.0, Non-commercial, Citation required. Full version gated at huggingface.co/datasets/DJKang-IM/ercp-micq-cc

This is a coarse preview. For research collaboration contact: https://github.com/DJKang-IM/ercp-micq-cc-lite/issues
