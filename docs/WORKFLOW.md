# Curation SOP — Two-Stage Workflow

The standard operating procedure for turning a shoot folder into a keepers set. Stage 1 is a machine pass
over thousands of frames; Stage 2 is a smaller, judgement-driven pass. The two stages are deliberately
separate so that technical rejects never reach an aesthetic decision, and aesthetic rejects stay available
for a second look.

```mermaid
flowchart TD
    A[Session folder<br/>RAW + JPG] -->|Stage 1: automated technical filter| B[ImageSelected/]
    B -->|Stage 2: visual curation| C[AISelect/&lt;session&gt;/]
    C -->|written critique| D[AI_Selection_Notes.md]
    B -.rejected.-> E[TrashQuarantine/&lt;session&gt;/]
```

---

## Stage 1 — automated technical filtering

**Goal**: discard the ~80% of a burst-heavy shoot that is unusable for technical reasons — out-of-focus,
camera shake, blown highlights, crushed shadows, duplicates.

```bash
# dry run first: prints what would happen, touches nothing
python scripts/photo_pipeline.py --dir "D:\Photos\2026_08_02" --dry-run

# real run
python scripts/run_pipeline.py --dir "D:\Photos\2026_08_02"
```

| Check | Reject when |
| --- | --- |
| Focus | `effectiveSharpness < 50` |
| Exposure | mean luma `< 60` or `> 200` |
| Clipping | `> 1.5%` highlights clipped **and** `> 2.0%` shadows clipped |
| Noise | ISO grain residual `> 7.5` |
| Duplicates | 64-bit dHash Hamming distance `<= 6` (tune with `--threshold`) |

Every cut-off above is a named constant in `src/core/thresholds.py`, pinned by `tests/test_thresholds.py`.
Retuning for another body means editing that file — the numbers are not written into the analyzer.

**Output**: surviving RAW+JPG pairs in `ImageSelected/{RAW,JPG}/`, a Markdown report of scores, and `.xmp`
sidecars carrying the star rating.

---

## Stage 2 — visual curation

**Goal**: from the Stage 1 survivors, pick the frames worth keeping as work — subject, light, expression,
composition.

```bash
python scripts/run_ai_stage2.py --dir "2026_08_02"
```

A frame is recommended when `TQI >= 65` **or** `stars >= 4` **or** the aesthetic score `>= 8.0`, provided
`effectiveSharpness >= 50`. A blink warning, a TQI below 60, or a non-neutral exposure status is recorded as
a rejection reason in the notes file.

**Output**: `AISelect/<session>/`

| Path | Contents |
| --- | --- |
| `RAW/` | the negative of each selected frame (`.CR2`, `.CR3`, `.NEF`, `.ARW`) |
| `JPG/` | matching preview |
| `AI_Selection_Notes.md` | per-image critique: subject, lighting, composition, TQI, verdict |

---

## In the desktop app

1. Point **Source Image Directory** at the session folder (or use **Browse Folder**).
2. **Start Full AI Analysis** runs Stage 1 + Stage 2 over the folder and streams progress into the preview.
3. Review the list. Filters narrow to `All Photos`, `ImageSelected`, `AISelect` or `Unselected`.
4. Open the 1:1 inspector with `Space` to judge critical focus before deciding.
5. Promote a frame to `AISelect` with the button in the preview panel, or quarantine the pair with `Delete`.
6. **Export Filtered** writes the current selection to any destination folder.

### Keyboard shortcuts

| Key | Action |
| --- | --- |
| `↑` `↓` `←` `→` | Previous / next photo in the filtered list |
| `Space` | Open the 1:1 pixel zoom viewer |
| `Delete` | Move the selected pair to `TrashQuarantine/<session>/` |
| `Enter` (path field) | Load the typed directory |

---

## Data safety rules

1. **Stage 1 is a copy.** Originals stay in the session folder; only Stage 2 promotion and the export
   destination are written to.
2. **Nothing is deleted.** `TrashQuarantine/` is a move, and it is reversible by moving the pair back.
3. **Pairs travel together.** A `.CR2` and its `.JPG` are always handled as one unit — separating them is how
   a keeper loses its negative.
4. **Dry run before a bulk move**, especially with `export_mode="move"`.
5. **Keep the caches with the shoot.** `.curation_db.json` and `.curation_thumbnails/` live inside the session
   folder, so the next pass over the same folder is instant.

---

## Result folders

| Folder | Meaning |
| --- | --- |
| `ImageSelected/` | Stage 1 technical survivors |
| `AISelect/<session>/` | Stage 2 curated keepers plus the written critique |
| `TrashQuarantine/<session>/` | Frames the photographer rejected, recoverable |
