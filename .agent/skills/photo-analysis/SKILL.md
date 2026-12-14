---
name: photo-analysis
description: Analyse technical photo quality (focus, exposure, contrast, motion blur) to shortlist keepers from a RAW+JPEG shoot on any DSLR or mirrorless body.
---

# Photo Analysis Skill

Rules the engine uses to score a frame. Every number below is a named constant in
[`src/core/thresholds.py`](../../../src/core/thresholds.py); the bands are applied by
[`src/core/photo_analyzer.py`](../../../src/core/photo_analyzer.py). Keep this document and those files in sync.

## 1. Quality metrics

### A. Sharpness

- **Method**: Laplacian variance over the full frame, cross-checked against corner patches
  (`goodFeaturesToTrack`, 80 px windows) so a sharp subject beats a sharp background.
- **Bands** (`effectiveSharpness`):
  - `> 150` — `SHARP`: critical focus on the subject, eye detail intact.
  - `50 – 150` — `MODERATE`: acceptable, inspect at 1:1 before keeping.
  - `< 50` — `BLURRY`: missed focus or camera shake.

### B. Exposure

- **Method**: mean luma of the grayscale frame.
- **Bands**:
  - `60 – 200` — `NORMAL`.
  - `< 60` — `UNDEREXPOSED`.
  - `> 200` — `OVEREXPOSED`.

### C. Contrast and dynamic range

- **Method**: 95th percentile minus 5th percentile, plus the share of pixels at `>= 250` or `<= 5`.
- **Reject thresholds**: `EXTREME_CLIPPING` when highlights exceed 1.5% **and** shadows exceed 2.0%.

### D. Noise, depth of field, composition

| Signal | Rule |
| --- | --- |
| `noiseStatus` | residual after Gaussian blur: `> 7.5` HIGH, `> 4.5` MODERATE, else CLEAN |
| `dofStyle` | `CREAMY_BOKEH` when subject > 50 and border sharpness < 45% of it; `DEEP_DOF` when border > 75% |
| `composition.style` | `RULE_OF_THIRDS` at edge mass > 40% on third lines; `SYMMETRIC` under 18% left/right error; `CENTERED` above 35% centre mass |

---

## 2. TQI and star rating

`TQI` (Technical Quality Index) starts at **70** and is adjusted by the signals above — up to +25 for focus,
+10 exposure, ±5 clipping/noise/bokeh/eyes/colour, +10 or −15 for the aesthetic score, then clamped to 0–100.

| TQI | Stars |
| --- | --- |
| `>= 80` | ★★★★★ |
| `>= 65` | ★★★★ |
| `>= 50` | ★★★ |
| `< 50` and `BLURRY` | ★ |
| `< 50` otherwise | ★★ |

`isQualityPass` is `stars >= 3`.

---

## 3. Per-frame procedure

1. Read the camera JPEG preview that ships beside the negative (`.CR2`, `.CR3`, `.NEF`, `.ARW`). Scoring reads
   that JPEG only — a negative with no JPEG beside it is shown and exported, but never given a technical score.
2. Convert once to grayscale; reuse it for every downstream signal.
3. Compute sharpness, focal sharpness, face/eye, palette, horizon, noise, bokeh, clipping, saturation.
4. Derive the aesthetic, crop and emotion sub-scores.
5. Compose TQI → stars → `isQualityPass`, and store the whole record in `.curation_db.json`.

A frame that cannot be decoded returns an explicit `exposureStatus: "ERROR"` record rather than a score.

---

## 4. Commands

```bash
python scripts/run_pipeline.py --dir <session-folder>      # Stage 1 scan and filter
python scripts/photo_pipeline.py --dir <session> --dry-run  # report only
```
