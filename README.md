# VisionCurator AI

Two-stage curation studio for RAW+JPG photo libraries, whatever body you shoot with. It collapses thousands
of burst-shot pairs into a small set of technically clean, artistically selected frames — and keeps the
original RAW files untouched.

Stage 1 runs locally with OpenCV and perceptual hashing to discard blurry, mis-exposed and duplicated
frames. Stage 2 scores what survives for subject, lighting and composition, then promotes the keepers
to `AISelect/` together with Adobe XMP sidecars so the ratings show up in Lightroom Classic, Photoshop
and Capture One.

- **Desktop app**: CustomTkinter studio with grid/list views, RGB histogram, 1:1 pixel zoom inspector.
- **CLI**: the same engine drives `scripts/run_pipeline.py` for headless batch runs.
- **Non-destructive**: photos are copied or moved as RAW+JPG pairs; nothing is ever overwritten.

Documentation: [Architecture](docs/ARCHITECTURE.md) · [Design standard](docs/DESIGN_STANDARD.md) ·
[Curation SOP](docs/WORKFLOW.md) · [Agent skills](.agent/skills)

---

## Table of contents

- [What it does](#what-it-does)
- [Requirements](#requirements)
- [Install](#install)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [CLI usage](#cli-usage)
- [Keyboard shortcuts](#keyboard-shortcuts)
- [Project layout](#project-layout)
- [Development](#development)
- [Known limitations](#known-limitations)
- [License](#license)

---

## What it does

### Stage 1 — automated technical filtering

| Signal | Method | Output |
| --- | --- | --- |
| Focus / camera shake | Laplacian variance over the full frame plus corner-patch sampling | `sharpnessScore`, `effectiveSharpness` |
| Exposure | Mean luma banding and percentile spread | `exposureStatus`, `dynamicRange` |
| Highlight / shadow clipping | Share of pixels at `>= 250` or `<= 5` | `clipStatus` |
| ISO noise | Residual after Gaussian blur | `noiseStatus` |
| Depth of field | Border-vs-subject sharpness ratio | `dofStyle` (`CREAMY_BOKEH`, `DEEP_DOF`, …) |
| Composition | 3x3 edge-mass grid + left/right symmetry error | `style`, `compositionScore` |
| Duplicate bursts | 64-bit dHash, Hamming distance `<= 6` clusters | `bestShots`, `duplicates` |

Every frame gets a **TQI** (Technical Quality Index, 0–100) built from the signals above, which maps to a
1–5 star rating written into the XMP sidecar. The cut-offs behind those verdicts are named constants in
[`src/core/thresholds.py`](src/core/thresholds.py) — retuning for another body means editing that one file.

### Stage 2 — visual curation

- **YOLOv8** object detection decides the subject category (person, flower, pet, still life) and suppresses
  known false positives when the colour profile says "botanical". The result is stored as a stable id from
  [`src/core/categories.py`](src/core/categories.py); the Vietnamese words the older reports used stay
  readable through that module's legacy keywords, so an existing cache still filters.
- Heuristic sub-scores model the aesthetics literature rather than shipping weights: **NIMA-style aesthetic
  score** (1.0–10.0), **smile/blink detection** from eye sharpness, and **golden-ratio crop suggestions**
  for 1:1, 4:5 and 16:9.
- Frames that clear the bar are copied to `AISelect/<session>/{RAW,JPG}/` next to an
  `AI_Selection_Notes.md` critique.

### Curation folders

| Folder | Meaning |
| --- | --- |
| `ImageSelected/` | Stage 1 survivors, split into `RAW/` and `JPG/` |
| `AISelect/<session>/` | Stage 2 keepers plus the written critique |
| `TrashQuarantine/<session>/` | Frames the photographer rejected (recoverable, never deleted) |
| `<session>/.curation_db.json` | Per-folder analysis cache — re-runs are near instant |
| `<session>/.curation_thumbnails/` | Disk thumbnail cache (RAM layer on top) |

---

## Requirements

- **Python 3.10+** (developed and tested against 3.12)
- Windows (the launcher and path handling assume Windows; the core engine is portable)
- A photo library shot in RAW+JPEG. The scanned extensions live in [`src/core/formats.py`](src/core/formats.py):
  `.JPG`, `.JPEG`, `.PNG` as the analyzable preview and `.CR2`, `.CR3`, `.NEF`, `.ARW` as the RAW member of a
  pair. `.DNG`, `.ORF`, `.RW2` and `.RAF` are declared in that file but stay disabled — see
  [Known limitations](#known-limitations).

## Install

```bash
git clone https://github.com/kzxl/vision-curator.git
cd vision-curator
python -m pip install -r requirements.txt
```

`ultralytics` pulls a large dependency tree. It is only needed for Stage 2 — Stage 1 and the GUI's instant
preview work without it, and the YOLO weights (`yolov8n.pt`) download on first use.

## Quick start

**One click (Windows)** — double-click `Start_VisionCurator.bat`. It locates `python`/`py`, installs missing
dependencies and launches the studio.

**From a shell**

```bash
python app_desktop.py
```

The window opens on the configured source folder. Use **Browse Folder** in the sidebar to point at a
session directory, then **Start Full AI Analysis**.

## Configuration

The library location is resolved by `src/core/config.py` in this order — first match wins:

1. Environment variable `VISIONCURATOR_ROOT` (and `VISIONCURATOR_DEFAULT_FOLDER` for the session name)
2. `.visioncurator.json` in the project root:

   ```json
   { "library_root": "D:\\Canon 5D2", "default_folder": "2026_08_02" }
   ```

3. Built-in fallback `d:\Canon 5D2` — the author's original library, kept only so the repo runs unchanged on
   that machine. Set one of the two options above for yours.

`.visioncurator.json` is gitignored, so each machine keeps its own library path.

## CLI usage

```bash
# Stage 1: technical filter + dedup + export into ImageSelected/
python scripts/run_pipeline.py --dir "D:\Photos\2026_08_02"

# Preview what Stage 1 would do without touching files
python scripts/photo_pipeline.py --dir "D:\Photos\2026_08_02" --dry-run

# Looser/tighter duplicate threshold (default 6)
python scripts/photo_pipeline.py --dir "D:\Photos\2026_08_02" --threshold 8

# Stage 2: AI visual curation into AISelect/
python scripts/run_ai_stage2.py --dir "2026_08_02"

# Quarantine obviously broken files
node scripts/photo_cleaner.js --dir "D:\Photos"
```

## Keyboard shortcuts

| Key | Action |
| --- | --- |
| `↑` `↓` `←` `→` | Move through the filtered photo list |
| `Space` | Open the 1:1 pixel zoom inspector |
| `Delete` | Move the selected RAW+JPG pair to `TrashQuarantine/` |
| `Grid` / `List` button | Switch between thumbnail cards and the detail table |

## Project layout

```
vision-curator/
├── app_desktop.py              # GUI entry point
├── Start_VisionCurator.bat     # Windows launcher (installs deps, starts the app)
├── requirements.txt            # Runtime dependencies
├── pyproject.toml              # Package metadata, pytest and ruff configuration
├── docs/
│   ├── ARCHITECTURE.md         # Module map, data flow, layering rules
│   ├── DESIGN_STANDARD.md      # Conventions every change must follow
│   ├── WORKFLOW.md             # The two-stage curation SOP
│   └── reports/                # One-off run reports
├── scripts/
│   ├── photo_pipeline.py       # Stage 1 implementation (thin CLI over src/core)
│   ├── run_pipeline.py         # Stage 1 entry point
│   ├── run_ai_stage2.py        # Stage 2 entry point
│   ├── photo_cleaner.js        # Legacy Node.js quarantine tool
│   ├── *.js                    # Legacy Node.js CLI mirror (self-contained)
│   └── archive/                # One-shot drive consolidation tools, not part of the pipeline
├── src/
│   ├── core/                   # Engine: analysis, dedup, export, curation, config, format registry
│   └── gui/                    # CustomTkinter widgets
└── tests/                      # Engine unit tests, synthetic images only
```

## Development

```bash
python -m pip install -e ".[dev]"
pytest
```

`tests/` needs no photo library — it builds gradient and checkerboard frames in memory, so the whole
suite runs in about a second. See [docs/DESIGN_STANDARD.md](docs/DESIGN_STANDARD.md) for the conventions
new code is expected to follow.

## Known limitations

- **Nikon and Sony negatives are enabled but not field-verified.** `.CR2`/`.CR3` are checked against the
  author's library; `.NEF`/`.ARW` are in the whitelist with pairing, embedded-preview and sidecar behaviour
  covered by fixtures ([`tests/test_thumbnail_manager.py`](tests/test_thumbnail_manager.py)), but no output has
  been opened against a real Nikon or Sony file. `.DNG`, `.ORF`, `.RW2` and `.RAF` stay in
  `UNVERIFIED_RAW_EXTENSIONS`, so a negative of those bodies next to its JPEG is ignored — neither paired nor
  exported.
- **A negative alone cannot be scored.** OpenCV decodes the camera JPEG, not the RAW container, so a frame
  without its `.JPG` sibling is analysed as `exposureStatus: "ERROR"` and fails the filter. It still previews in
  the studio through the embedded JPEG, and its rating writes to `<name>.<RAW>.xmp`.
- Scoring thresholds were tuned on a library of portraits and floral work shot on one body and lens set.
  Different sensors (higher resolution, different noise profile) need the bands retuned.
- The Node.js toolchain in `scripts/` predates the Python engine and duplicates its rules; it still works
  but does not share code with `src/core`.
- `imagehash` dHash runs on the JPG preview, so a corrupt preview can hide a RAW-only duplicate.
- The GUI and `scripts/*.js` have no automated coverage — manual smoke testing only.

Full list with file references: [docs/ARCHITECTURE.md — known debt](docs/ARCHITECTURE.md#known-debt).

## License

MIT — see [LICENSE](LICENSE).

Source: [github.com/kzxl/vision-curator](https://github.com/kzxl/vision-curator).
