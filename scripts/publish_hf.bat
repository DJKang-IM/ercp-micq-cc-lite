@echo off
REM Publish ercp-micq-cc-lite to Hugging Face (requires: hf auth login)
setlocal
cd /d %~dp0..

echo === 1. Export COCO ===
python scripts\via_to_coco.py ^
  --via-glob "..\SEGMENTATION\labels\cbd\round_*\labeled*.json" ^
  --via "..\SEGMENTATION\labels\scope\scope_100.json" ^
  --via "..\SEGMENTATION\labels\findings\findings_propose.json" ^
  --meta "..\MIQR-CC-Dataset\metadata.csv" ^
  --out data\coco\instances_all.json

echo === 2. Coarse 256px bundle (needs local MIQR-CC processed/) ===
if exist "..\MIQR-CC-Dataset\processed" (
  python scripts\build_coarse_lite.py ^
    --images-root "..\MIQR-CC-Dataset" ^
    --meta "..\MIQR-CC-Dataset\metadata.csv"
) else (
  echo SKIP build_coarse_lite — no processed images on this machine
)

echo === 3. Push to Hugging Face ===
hf auth whoami || (echo Run: hf auth login & exit /b 1)
hf repos create DJKang-IM/ercp-micq-cc-lite --type dataset --exist-ok
hf upload DJKang-IM/ercp-micq-cc-lite . . --repo-type dataset --exclude ".git/*" --commit-message "Update lite preview"

REM Optional: create empty gated full dataset repo (enable gating in HF web UI)
hf repos create DJKang-IM/ercp-micq-cc --type dataset --exist-ok

echo === Done ===
echo Lite public:  https://huggingface.co/datasets/DJKang-IM/ercp-micq-cc-lite
echo Full gated:   https://huggingface.co/datasets/DJKang-IM/ercp-micq-cc
endlocal
