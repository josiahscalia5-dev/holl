# Tools/qc - repeatable visual QC for the approved opening (owner directive 2026-12-06 21:25)

His approved frame vs an ACTUAL Unity capture, object by object. Numbers support the eye; they are never the art score.

- `bwk_qc.py` - region crops (36 landscape objects + 10 phone objects from `regions_opening.json`), pixelmatch difference maps,
  CIEDE2000 colour difference, SSIM, edge agreement (outline / placement), detail (flat vs textured), lightness / colourfulness / hue
  shifts with plain-language hints, numbered sheets, `QC_REPORT.md`, `qc.json`, `Captures/qc/history.csv`; `--prev <tag>` marks every
  object IMPROVED / same / REGRESSED? against an earlier run.
- `pm_batch.mjs` - mapbox/pixelmatch 8 (MIT, installed locally in `node_modules/`, not in git). Diff colours: RED = Unity lighter /
  paler than his, BLUE = Unity darker, grey = matching.
- `regions_opening.json` - the audit inventory boxes (his 1536x864 space; scaled automatically to his 1280x720 frame).

His reference: `Reference/approved_video_frames_1206/00_opening_exact_f0000_t00.000s.png` (the frame in his own comparison image;
the older still `Reference/approved_opening_screen_1536.png` has the same layout).

```
QC="uv run --quiet --python 3.12 --with numpy --with pillow --with scikit-image --with opencv-python-headless python -I Tools/qc/bwk_qc.py --his Reference/approved_video_frames_1206/00_opening_exact_f0000_t00.000s.png"
$QC --unity Captures/sprite_hybrid_1205/play/<run>_compare_1920x1080.png --tag <run>_landscape --label "<what this is>" [--prev w7_bake_landscape]
$QC --mode phone --unity Captures/sprite_hybrid_1205/play/<run>_gameplay_opening_1080x1920.png --tag <run>_phone [--prev w7_bake_phone]
```
Quick-pass renders work too (`Captures/step1_1130/vr2/it<NN>/compare_0s_scenery.png`), but owner proof = real Play Mode frames.
Outputs: `Captures/qc/<tag>/` (sheet_00 = full frame his | Unity | pixelmatch | colour difference; sheet_01+ = numbered objects).
Baseline (BEFORE, real Play Mode w7_bake): tags `w7_bake_landscape`, `w7_bake_phone`. Audit: `Captures/qc/AUDIT_INVENTORY_1206.md`.
