# Architecture

How VisionCurator AI is organised, what crosses each boundary, and which compromises are currently load-bearing.

- [Layers](#layers)
- [Module reference](#module-reference)
- [Data flow](#data-flow)
- [Data contracts](#data-contracts)
- [Caching](#caching)
- [Rules](#rules)
- [Known debt](#known-debt)

---

## Layers

```
        app_desktop.py                 scripts/*.py           scripts/*.js (legacy)
              |                            |                        |
              v                            v                        v
    +-----------------+      thin CLI adapters, no business logic
    |     src/gui     |  ->  customtkinter widgets, threads, keyboard
    +-----------------+
              |
              v
    +-----------------+
    |    src/core     |  ->  analysis, dedup, export, curation, config
    +-----------------+
              |
              v
    OpenCV / Pillow / imagehash / exifread / ultralytics
```

Three rules keep this graph honest:

1. **`src/gui` may import `src/core`; `src/core` never imports `src/gui`.** The engine is reusable from a CLI or a notebook.
2. **`src/core/config` is the only module that knows where the library lives.** Nothing else builds a path from a literal drive letter.
3. **`scripts/` contains argument parsing and printing only.** If a decision about a photo is made in `scripts/`, it belongs in `src/core/`.

---

## Module reference

### `src/core` — engine

| Module | Responsibility | Public entry points |
| --- | --- | --- |
| `config.py` | Resolve library root and curation folders | `get_library_root`, `default_source_dir`, `image_selected_dir`, `ai_select_dir`, `trash_dir` |
| `formats.py` | Declare which extensions are previews and RAWs, and find a frame's sibling file | `PREVIEW_EXTENSIONS`, `RAW_EXTENSIONS`, `UNVERIFIED_RAW_EXTENSIONS`, `is_preview`, `is_raw`, `locate_raw`, `locate_preview` |
| `categories.py` | Stable subject-category ids, their display labels, and the mapping from detector classes | `PORTRAIT`, `FLORAL`, `PET`, `STILL_LIFE`, `category_of`, `label_of`, `matches` |
| `thresholds.py` | Name every scoring band, bonus and cut-off the photographer tunes | `SHARPNESS_BLURRY_BELOW`, `NOISE_HIGH_ABOVE`, `TQI_BASE`, `STARS_FIVE_TQI_MIN`, `DUPLICATE_DISTANCE_MAX`, `STAGE2_TQI_MIN` |
| `image_stats.py` | Reduce a whole frame without materialising a float64 copy of it | `means`, `stddev`, `percentiles` |
| `photo_analyzer.py` | Per-frame technical analysis, TQI scoring, dHash, per-folder result cache | `analyze_photo`, `analyze_photos_batch_parallel`, `get_exif_info`, `load_folder_db`, `save_folder_db` |
| `photo_deduplicator.py` | 64-bit dHash clustering (hashes packed into `uint64`, one popcount per seed), best-shot selection | `compute_dhash`, `hamming_distance`, `deduplicate_photos` |
| `photo_exporter.py` | RAW+JPG discovery, filtered export, Lightroom sidecars, Markdown report | `scan_photo_pairs`, `export_filtered_photos`, `export_organized_photos` |
| `ai_stage2_curator.py` | YOLOv8 subject detection, visual critique, `AISelect` promotion | `detect_ai_objects`, `generate_dynamic_visual_critique`, `process_ai_selection` |
| `nima_aesthetic_engine.py` | Aesthetic score 1.0–10.0 from colour, composition, purity, exposure | `evaluate_nima_aesthetic_score` |
| `emotion_detector.py` | Smile / blink signal derived from eye sharpness | `detect_portrait_emotion_and_smile` |
| `smart_crop_engine.py` | 1:1, 4:5, 16:9 crop rectangles around the subject centre | `calculate_golden_ratio_smart_crop` |
| `thumbnail_manager.py` | RAM + disk thumbnail cache, embedded JPEG extraction from a RAW file | `get_or_create_thumbnail`, `load_image_auto`, `clear_thumbnail_cache` |
| `xmp_writer.py` | Adobe XMP sidecar generation (rating, label, tags, description) | `write_adobe_xmp_sidecar` |

Only `ai_stage2_curator.py` uses a learned model (YOLOv8). `nima_aesthetic_engine.py`,
`emotion_detector.py` and `smart_crop_engine.py` are deterministic heuristics that borrow the vocabulary of
the NIMA/AVA literature — no weights are shipped or downloaded.

### `src/gui` — studio

| Module | Responsibility |
| --- | --- |
| `main_window.py` | `ctk.CTk` shell: owns `photos_data`, keyboard bindings, background analysis thread, wires callbacks into the child widgets |
| `sidebar.py` | Directory picker, section navigation, filter controls, run/export buttons |
| `photo_list_view.py` | Grid cards and Treeview list, async thumbnail loading, row refresh |
| `preview_panel.py` | Image preview, EXIF strip, AI critique text, action buttons |
| `zoom_viewer.py` | Toplevel 1:1 inspector with wheel zoom and drag pan |
| `histogram_widget.py` | RGB waveform overlay for the current frame |

`MainWindow` is the only widget allowed to orchestrate the engine; leaf widgets receive callbacks and never
import `src.core` analysis functions directly.

### `scripts/` — command line

| Script | Role |
| --- | --- |
| `photo_pipeline.py` | Stage 1 implementation: scan → analyse → dedup → export |
| `run_pipeline.py` | Stage 1 entry point (delegates to `photo_pipeline.main`) |
| `run_ai_stage2.py` | Stage 2 entry point over `src.core.ai_stage2_curator` |
| `photo_cleaner.js`, `run_pipeline.js`, `batch_curator.js`, `run_ai_stage2_all.js`, `*.js` | Legacy Node.js CLI, self-contained, predates the Python engine |
| `archive/` | One-shot `F:` drive consolidation tools, kept for the audit trail only |

---

## Data flow

### Stage 1 — batch filter

```mermaid
flowchart LR
    A[session folder] --> B[scan_photo_pairs]
    B --> C{cached in<br/>.curation_db.json?}
    C -- yes --> D[reuse record]
    C -- no --> E[analyze_photo<br/>ThreadPoolExecutor x8]
    E --> F[deduplicate_photos<br/>dHash, distance <= 6]
    D --> F
    F --> G[export_organized_photos]
    G --> H[ImageSelected/RAW + JPG]
    G --> I[Markdown report]
    G --> J[.xmp sidecars]
```

### Stage 2 — visual curation

`generate_dynamic_visual_critique` reads the analysis record, runs YOLOv8, applies the botanical
false-positive suppression, and returns a recommendation. `process_ai_selection` copies recommended pairs
into `AISelect/<session>/{RAW,JPG}/` and writes `AI_Selection_Notes.md`.

### GUI selection path

Selecting a card must never block the render loop, so the work is split:

1. `render_image` paints the preview synchronously (thumbnail comes from the two-layer cache).
2. If the record is already cached in `photos_data`, details are shown and the flow stops.
3. Otherwise a daemon thread runs `analyze_photo` + `generate_dynamic_visual_critique`, then
   `self.after(0, ...)` marshals the result back onto the Tk main thread.
4. The worker checks `active_selection_base_name` before publishing, so a fast arrow-key sequence cannot
   paint a stale frame over the current selection.

**Invariant**: nothing may call Tk widget methods from the worker thread — only via `after(0, ...)`.

---

## Data contracts

`scan_photo_pairs` → pair:

```python
{"baseName": "IMG_1234", "previewPath": str | None, "rawPath": str | None}
```

Keys name the **role** a file plays, not the vendor extension, so a `.NEF` cannot be stored under a
`.CR2`-shaped key. `.curation_db.json` persists only the analysis record — `pair` is stripped before writing —
so the cache survives a schema change to this record.

`analyze_photo` → analysis (flat dict, JSON-serialisable through `NumpyEncoder`). Core fields:
`fileName`, `filePath`, `fileSize`, `tqi` (0–100), `stars` (1–5), `isQualityPass`, `overallScore`,
`avgBrightness`, `sharpnessScore`, `effectiveSharpness`, `exposureStatus`, `sharpnessStatus`, plus nested
`focalAnalysis`, `faceAnalysis`, `colorPalette`, `horizonAnalysis`, `noiseAnalysis`, `bokehAnalysis`,
`clippingAnalysis`, `colorAnalysis`, `composition`, `nimaAnalysis`, `smartCrop`, `emotionAnalysis`, `exif`.

`analyze_photos_batch_parallel` returns the analysis dict **merged with** `{"pair": pair, "dHash": "<16 hex chars>"}` —
that merged shape is what `deduplicate_photos` and the GUI iterate over. The hash is taken in the same worker as the
analysis and stored on the record, so dedup decodes nothing and a warm cache skips both decodes.

`deduplicate_photos` → `{"clusters": [...], "duplicates": [...], "bestShots": [...]}`; each duplicate carries
`duplicateOf` and `clusterSize`.

`export_filtered_photos` → `{"outputDir", "reportPath", "selectedPhotos", "copiedFilesCount"}`.

`process_ai_selection` → `{"aiSelectDir", "reportPath", "count", "copiedCount"}`. Each critique record it
promotes gains `previewFile` / `rawFile` — the file names actually found and written into the notes.

A critique record from `generate_dynamic_visual_critique` carries `category` as a `src/core/categories.py` id
(`"floral"`, not `"Hoa & Cận cảnh"`) and `categoryLabel` as its English display text. `export_filtered_photos`
compares the id; only the label reaches a human, in the report and in the Lightroom tag.

`MainWindow.photos_data` → GUI row: `{"stt", "baseName", "previewPath", "rawPath", "status", "analysis", "exif"}`
where `status` is one of `🎨 AISelect`, `✅ ImageSelected`, `⚪ Unselected`.

---

## Caching

| Layer | Location | Key | Invalidation |
| --- | --- | --- | --- |
| Analysis results + dHash | `<session>/.curation_db.json` | `baseName` | delete the file |
| Thumbnails in RAM | `thumbnail_manager._MEM_CACHE` (max 1000) | absolute image path | process restart, `clear_thumbnail_cache` |
| Thumbnails on disk | `<session>/.curation_thumbnails/thumb_<base>.jpg` | image base name | delete the folder |
| RAW preview | largest complete embedded JPEG within the first `thumbnail_manager.EMBEDDED_JPEG_SCAN_BYTES` (8 MB) of a TIFF-based RAW | — | — |

The disk and RAM layers are keyed by path, so moving a session folder invalidates thumbnails but not the
analysis cache (which lives inside the folder).

---

## Rules

These are enforced in review; the long version lives in [DESIGN_STANDARD.md](DESIGN_STANDARD.md).

- Paths come from `src/core/config.py`. No drive-letter literals anywhere else.
- File-format decisions come from `src/core/formats.py`. No other module lists extensions or builds a sibling
  filename; supporting a new body means adding one entry to `RAW_EXTENSIONS` plus the pairing, thumbnail and
  sidecar tests that entry implies.
  A label that shows a file name calls `formats.display_name`, so a `.CR3`-only or `.PNG` frame is not printed
  as `.JPG`.
- Scoring bands come from `src/core/thresholds.py`. A new judgement rule adds a named constant there and a
  pinning test, instead of writing a bare number into the analyzer.
- Subject categories come from `src/core/categories.py`. A filter compares ids; a label is only ever printed.
  Adding a bucket means one id, one label, and the detector classes that map into it.
- A reduction over a decoded frame goes through `src/core/image_stats.py`. `np.std`, `np.var` and
  `np.percentile` on a 24 MP frame each allocate a ~190 MB float64 copy, which is what caps a batch run;
  the streaming equivalents cost the same values.
- A function that reads a photo belongs in `src/core`; a function that paints a photo belongs in `src/gui`.
- Cross-widget calls use the callbacks passed at construction time, never another widget's `_private` method.
- `except Exception` must name what failed and what the caller should assume — silent fallback scores are how
  a corrupt file becomes a "low quality photo".
- Every scoring rule the photographer relies on needs a test built from synthetic images, not from the library.
- User-visible strings and generated reports are English; the Vietnamese report templates in
  `ai_stage2_curator.py` and `photo_exporter.py`, plus the read-only legacy keywords in
  `categories.LEGACY_KEYWORDS`, are the remaining exceptions and are tracked below.

---

## Known debt

Ordered by how much they cost day to day.

1. **Nikon and Sony are enabled on fixtures, not on files.** `.CR2`/`.CR3` are checked against the author's
   library; `.NEF`/`.ARW` sit in `RAW_EXTENSIONS` with pairing, embedded-preview and sidecar behaviour pinned by
   `tests/test_thumbnail_manager.py`, which builds TIFF-shaped stand-ins rather than borrowing a real card
   dump. What remains unproven is where each body puts its preview and how big it is: a preview that starts
   beyond `EMBEDDED_JPEG_SCAN_BYTES` falls back to the smaller embedded JPEG. `.DNG`, `.ORF`, `.RW2` and `.RAF`
   are declared in `UNVERIFIED_RAW_EXTENSIONS` and stay invisible to pairing, thumbnails and export.
2. **Thresholds calibrated on one body.** Every band now lives in `src/core/thresholds.py`, so retuning is one
   reviewed file rather than a hunt through the analyzer — but the values themselves were fitted to a single
   DSLR shooting portraits and floral subjects. Sensor resolution and noise behaviour shift the constants, not
   the algorithm.
3. **Legacy Node.js mirror.** `scripts/*.js` re-implements analysis, dedup and export with their own hardcoded
   `d:\Canon 5D2` paths *and* their own copies of the scoring bands, so a change in `thresholds.py` does not
   reach them. Either port the callers to the Python CLI or delete the mirror.
4. **Mixed-language output.** Core `description` fields and the Stage 2 / export report templates are still
   Vietnamese while the GUI is English, so `AI_Selection_Notes.md` comes out bilingual. This is now presentation
   only: categories travel as the ids in `src/core/categories.py`, and `LEGACY_KEYWORDS` keeps older
   `.curation_db.json` records filterable. Translating the templates is a copy edit, not a behaviour change.
5. **Private cross-widget access.** `MainWindow._navigate_photo` calls `PhotoListView._select_photo_card`;
   the public selection API should live on the widget, not on its owner.
6. **Swallowed failures.** `get_exif_info`, `detect_face_and_eye_quality`, `analyze_color_harmony_palette`
   and `scan_photo_pairs` return plausible defaults on any exception; `analyze_photos_batch_parallel`
   substitutes `thresholds.FALLBACK_TQI_ON_ERROR` / `FALLBACK_STARS_ON_ERROR` for a crash. The curation DB
   therefore cannot distinguish "no metadata" from "could not read the file".
7. **`copiedFilesCount` is not a file count.** It counts selected photos, incremented even in `--dry-run`
   where no file is transferred.
8. **`stt` as a record key.** Vietnamese abbreviation for "ordinal" survives in the GUI row shape; `index` or
   `ordinal` would read correctly to every contributor.
9. **Dependency surface.** `requirements.txt` pins only lower bounds and lists `ultralytics` as required even
   though Stage 1 and preview do not use it; there is no lockfile, so a fresh machine is not reproducible.
10. **No logging.** Diagnostics go to `print()` with emoji prefixes, which cannot be filtered, timestamped or
    redirected to a file when a background thread fails.
11. **GUI is untested.** CustomTkinter needs a display, so the studio's selection and navigation paths —
    including the stale-frame guard — are covered only by manual smoke testing.
