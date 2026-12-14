---
name: photo-export-workflow
description: Sync RAW+JPG pairs, attach exposure/focus tags, write curated folders and Adobe XMP sidecars, and generate the summary report.
---

# Photo Export Workflow Skill

The rules from scanning a memory card through writing the curated output. Implementation:
[`src/core/photo_exporter.py`](../../../src/core/photo_exporter.py) and
[`src/core/xmp_writer.py`](../../../src/core/xmp_writer.py).

## 1. RAW + JPG pairing

When the camera records RAW+JPG, every frame has two same-named files — a negative (`IMG_1234.CR2` on Canon,
`IMG_1234.NEF` on Nikon, `DSC00432.ARW` on Sony) and its embedded preview `IMG_1234.JPG`.

- **Pairing rule**: the JPG drives scoring and hashing — it decodes in milliseconds, the RAW does not.
- **Golden rule**: on any decision (select / duplicate / discard), **both members move together**. A JPG
  without its RAW is a print you can never re-process.
- Scanning covers the session folder plus `JPG/`, `RAW/` and `JPEG/` sub-folders, and falls back to a
  recursive walk when the top level holds only sub-folders.
- **Extension whitelist lives in [`src/core/formats.py`](../../../src/core/formats.py)**: previews
  `PREVIEW_EXTENSIONS` = `.JPG`, `.JPEG`, `.PNG`; RAW `RAW_EXTENSIONS` = `.CR2`, `.CR3`, `.NEF`, `.ARW`.
  `.DNG`, `.ORF`, `.RW2`, `.RAF` are listed in `UNVERIFIED_RAW_EXTENSIONS` and stay ignored until they get the
  same pairing, thumbnail and sidecar coverage — keep the camera-generated JPEG in the same folder so the frame
  is still curated, and expect to copy a disabled RAW manually. A negative with no JPEG beside it previews and
  exports fine but scores as `exposureStatus: "ERROR"`, because OpenCV cannot decode the container.

---

## 2. Output structure

```
<library_root>/
├── ImageSelected/              # Stage 1 technical survivors
│   ├── RAW/                    #   the negative
│   └── JPG/                    #   matching preview
├── AISelect/<session>/         # Stage 2 curated keepers
│   ├── RAW/
│   ├── JPG/
│   └── AI_Selection_Notes.md
└── TrashQuarantine/<session>/  # rejected pairs, still recoverable
```

Each export also writes a Markdown report listing every selected frame with TQI, focal sharpness, bokeh and
noise status, EXIF and the XMP rating.

> The older `[session]_Curated/01_Top_Selected … 04_Low_Quality` layout is obsolete; `.gitignore` still lists
> `*_Curated/` so historic output stays out of the repository.

---

## 3. Metadata handoff to Lightroom

For each exported file, a sidecar carries the curation decision so it survives the round trip:

| Field | Source |
| --- | --- |
| `xmp:Rating` | star rating, clamped to 1–5 |
| `xmp:Label` | colour label (defaults to `Purple`) |
| `dc:subject` | tags — `AI_Selected`, `VisionCurator`, category |
| `dc:description` | TQI summary |

The category tag is the display label of a [`src/core/categories.py`](../../../src/core/categories.py) id:
`portrait`, `floral`, `pet`, `still_life`, `vehicle`, `other`. `export_filtered_photos(category_filter=...)`
takes any of those ids — or the Vietnamese wording an older cache carries, which `categories.LEGACY_KEYWORDS`
still resolves. Renaming a label therefore cannot break a filter.

Writing the sidecar for a preview also mirrors it onto `<name>.<RAW>.xmp` when the sibling named by
`formats.RAW_EXTENSIONS` exists, which is what Lightroom Classic reads for a negative. When the path handed to
the writer is itself a RAW, the sidecar is `<name>.<RAW>.xmp` — not the bare `<name>.xmp` the JPEG owns.

---

## 4. Data safety

1. Never modify the contents of a RAW original — metadata travels in sidecars only.
2. Run `--dry-run` before any move-mode export.
3. `copy` is the default; `move` is opt-in and applies to both members of the pair.
4. Every report records the timestamp, mode, thresholds and destination so a run can be reconstructed later.
5. Keep `.curation_db.json` with the session folder so a re-run reuses the analysis instead of re-decoding.
