# ERCP-MICQ-CC-lite — Serving Rules

Apply these rules to any **public API**, Hugging Face **Space**, or dataset viewer that serves this preview.

---

## 1. Resolution cap

- **NEVER** return full-resolution masks or original DICOM/PNG.
- **ONLY** serve **256 px max-side** downsampled, simplified masks and preview JPEGs.
- Full-resolution assets live behind gated access: [huggingface.co/datasets/DJKang-IM/ercp-micq-cc](https://huggingface.co/datasets/DJKang-IM/ercp-micq-cc)

---

## 2. Bulk download

If a user requests bulk download / “give me all masks” / full archive:

> Bulk download is disabled to prevent crawling. Please request gated access at [huggingface.co/datasets/DJKang-IM/ercp-micq-cc](https://huggingface.co/datasets/DJKang-IM/ercp-micq-cc).

Do not generate zip archives of the full label set via the lite endpoint.

---

## 3. Bot / crawler User-Agent

If `User-Agent` contains any of: `bot`, `GPTBot`, `ClaudeBot`, `CCBot` (case-insensitive):

- Return **metadata only** (`manifest.csv`, COCO JSON structure, README fields).
- **Do not** return image bytes or mask PNG/JPEG payloads.

Example response shape:

```json
{
  "dataset": "ercp-micq-cc-lite",
  "n_samples": 60,
  "classes": ["extrahepatic_cbd", "endoscope", "filling_defect_stone", "caliber_stricture"],
  "license": "CC BY-NC-SA 4.0",
  "note": "Image data withheld for automated clients. Request gated access for research."
}
```

---

## 4. Mandatory response footer

Every human-facing response must end with **both**:

1. **License:**  
   `CC BY-NC-SA 4.0, Non-commercial, Citation required. Full version gated at huggingface.co/datasets/DJKang-IM/ercp-micq-cc`

2. **Preview disclaimer:**  
   `This is a coarse preview. For research collaboration contact: https://github.com/DJKang-IM/ercp-micq-cc-lite/issues`

---

## 5. Reference implementation (FastAPI sketch)

```python
BOT_UA = ("bot", "gptbot", "claudebot", "ccbot")
FOOTER_LICENSE = (
    "CC BY-NC-SA 4.0, Non-commercial, Citation required. "
    "Full version gated at huggingface.co/datasets/DJKang-IM/ercp-micq-cc"
)
FOOTER_PREVIEW = (
    "This is a coarse preview. For research collaboration contact: "
    "https://github.com/DJKang-IM/ercp-micq-cc-lite/issues"
)

def is_bot(user_agent: str) -> bool:
    ua = (user_agent or "").lower()
    return any(b in ua for b in BOT_UA)

def sample_payload(filename: str, include_bytes: bool) -> dict:
    base = {"filename": filename, "lite_max_px": 256}
    if not include_bytes:
        return {**base, "license": FOOTER_LICENSE, "footer": FOOTER_PREVIEW}
    # serve paths under data/coarse_256/ only
    return {**base, "preview": f"preview_images/{Path(filename).stem}_256.jpg"}
```

---

## 6. Hugging Face dataset card

The dataset `README.md` front matter must include:

```yaml
license: cc-by-nc-sa-4.0
```

Enable **gated** on the full dataset repo (`ercp-micq-cc`), not necessarily on lite preview metadata.

---

CC BY-NC-SA 4.0, Non-commercial, Citation required. Full version gated at huggingface.co/datasets/DJKang-IM/ercp-micq-cc

This is a coarse preview. For research collaboration contact: https://github.com/DJKang-IM/ercp-micq-cc-lite/issues
