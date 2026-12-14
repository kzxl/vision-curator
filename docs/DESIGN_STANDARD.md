# Design Standard

The conventions every change in this repository is expected to follow. They exist because the code curates
irreplaceable photographs: a wrong default, a swallowed exception or a hard-coded drive letter costs real
images.

New code that violates a rule below needs an inline justification. Existing violations are listed in
[ARCHITECTURE.md — known debt](ARCHITECTURE.md#known-debt) and are fixed when touched.

---

## 1. Principles

| Priority | Rule of thumb |
| --- | --- |
| 1. Data safety | Never delete or overwrite a RAW original. Quarantine by move; a rejected frame must stay recoverable. |
| 2. Correctness | A score must be explainable from the record that produced it. |
| 3. Responsiveness | The Tk main loop never waits on disk, decoding or a model. |
| 4. Simplicity | One implementation per rule. No second copy "just for the CLI". |

---

## 2. Layering

```
app_desktop.py / scripts/*        ->  src/gui  or  src/core
src.gui                           ->  src.core
src.core                          ->  third-party only
```

- `src/core` must not import `src.gui`, tkinter, or read widget state.
- `src/gui` must not implement image mathematics; call the engine.
- `src/core/config.py` is the only module that knows the library layout. Peer-module imports go at the top of
  the file; a function-level import needs a stated cycle, and there is currently none between the core modules.
- A `scripts/` entry point parses arguments, calls one engine function, prints a summary. If it contains a
  threshold or a file decision, move that logic into `src/core`.

**Widgets.** Leaf widgets take callbacks at construction and expose public verbs:

```python
# good
self.photo_list_view.select_photo(base_name)

# bad - MainWindow reaching into a child's internals
self.photo_list_view._select_photo_card(base_name)
```

---

## 3. Paths and configuration

- Every path is derived from `config.get_library_root()`. Drive letters in source are a defect.
- Resolution order is fixed: environment variable → `.visioncurator.json` → built-in fallback. Do not add a
  fourth source of truth such as a module-level global or a CLI-only constant.
- Per-session artifacts live **inside** the session folder (`.curation_db.json`, `.curation_thumbnails/`) so
  that moving a shoot moves its cache with it.
- Anything machine-specific stays untracked. `.visioncurator.json` is gitignored on purpose.
- Always join with `os.path.join`, never with `f"{dir}\\{name}"`.

### Formats

- The extension whitelist exists once, in `src/core/formats.py`. A module that must know whether a file is a
  preview or a negative calls `formats.is_preview` / `formats.is_raw`, and a module that must find a frame's
  other half calls `formats.locate_raw` / `formats.locate_preview`. Literals such as `f"{base}.CR2"` in a
  scanner, exporter or sidecar writer are defects.
- A format enters `RAW_EXTENSIONS` with tests covering pairing, embedded-preview extraction and sidecar naming.
  Opening one real file from that body in the studio and in Lightroom is what turns "enabled" into "supported"
  in user-facing text; until that happens the gap is written into *Known debt*, not implied by the whitelist.
- Everything unverified sits in `UNVERIFIED_RAW_EXTENSIONS` as documentation of intent and is ignored at
  runtime — an unverified file must not be half-exported.
- The keys of a pair record are format-neutral (`previewPath` / `rawPath`), so a `.NEF` is not stored under a
  `.CR2`-shaped name.
- The embedded-preview scan reads the largest *complete* JPEG in the window, never a fixed segment index:
  bodies differ in which preview they write first. The window itself is `thumbnail_manager.EMBEDDED_JPEG_SCAN_BYTES`,
  a bound on I/O rather than a scoring band, so it lives beside the reader instead of in `thresholds.py`.
- A string shown to the photographer is built with `formats.display_name(base_name, actual_path)`. Writing
  `f"{base_name}.JPG"` in a title, status line or details panel is a defect: it mislabels a `.PNG` or a
  RAW-only frame, and the studio has no test layer to catch that.

### Scoring thresholds

- A number that decides a frame's fate is a named constant in `src/core/thresholds.py` and is pinned by
  `tests/test_thresholds.py`. Bare literals in `photo_analyzer.py`, `nima_aesthetic_engine.py` or
  `ai_stage2_curator.py` are defects.
- Suffixes carry the operator: `_ABOVE` (`x > C`), `_BELOW` (`x < C`), `_MIN` / `_MAX` (inclusive bounds).
- Retuning is a values-only change: a commit that renames a constant and one that moves a number are not the
  same review. If a band moves, say in the commit message which shoots were re-scored.

### Subject categories

- `src/core/categories.py` owns the ids (`"portrait"`, `"floral"`, `"pet"`, `"still_life"`, `"vehicle"`,
  `"other"`), their display labels and the detector-class mapping. Code branches on the id; only labels,
  reports and Lightroom tags show text.
- `export_filtered_photos(..., category_filter=...)` calls `categories.matches`. Comparing a record's category
  against a display string is a defect — the previous `"Hoa"` / `"Tĩnh vật"` substring checks matched
  case-sensitively, so `"Tĩnh Vật"` in the same repository filtered to nothing.
- `LEGACY_KEYWORDS` exists so records written before ids still filter correctly. It is read-only: new code
  writes ids, and the map loses an entry only once no cache in the library still needs it.

---

## 4. Naming

| Thing | Convention | Example |
| --- | --- | --- |
| Module | `snake_case`, names the capability | `photo_analyzer.py`, not `utils.py` |
| Function | verb + object, returns a value rather than printing | `scan_photo_pairs` |
| Private helper | leading underscore, same module only | `_worker`, `_build_statusbar` |
| Constant | `UPPER_SNAKE` at module top | `THRESHOLD_DUPLICATE_DISTANCE` |
| Dict / JSON key | `camelCase` — matches the records already in `.curation_db.json` | `"baseName"`, `"rawPath"` |
| GUI event handler | `_on_<event>` | `_on_photo_selected` |
| Callback passed to a widget | `on_<event>` | `on_promote_ai_select` |

English identifiers, always. `stt` and other Vietnamese abbreviations do not survive into new code.

Do not invent a second name for an existing concept: a frame is a **photo**, a folder is a **session**,
a score is **TQI**, a keeper is a **best shot**, a rejection is a **quarantine**.

---

## 5. Comments and docstrings

- One-line module docstring: file path plus what it owns.
- Docstrings on public functions state the contract — units, range, and what `None` means. Not a restatement
  of the signature.
- Comments explain **why**: a hidden constraint, an invariant, a workaround. `# 1. Quét thư mục chính` is
  noise; `# Nikon and Sony write the preview before the thumbnail, so pick by size, not by position` is worth
  keeping.
- No commented-out code, no task-local narration (`# added for the zoom ticket`).
- Comments and docstrings are English.

---

## 6. Error handling

Boundaries (filesystem, decoders, external tools) fail loudly; internal invariants do not get defensive checks.

```python
# bad - a corrupt file now looks like a mediocre photograph
try:
    tags = exifread.process_file(f)
except Exception:
    pass

# good - the caller can tell "no EXIF" from "unreadable"
except exifread.InvalidThumbnailError as exc:
    logger.warning("EXIF unreadable for %s: %s", file_path, exc)
    return {**EMPTY_EXIF, "error": str(exc)}
```

- Catch the narrowest exception that can actually occur. `except Exception` needs a log line and an explicit
  fallback documented in the return contract.
- Never substitute a plausible score for a failed analysis. Record the failure; let the filter reject it.
- Background threads report through the same channel as the main thread (`after(0, ...)` in Tk) and must
  surface errors to the status bar — a silent thread death during a 4000-image run is the worst outcome here.
- `print()` is for CLI scripts. Library code uses the `logging` module with a module-level logger.

---

## 7. Language policy

English is the default for identifiers, comments, docstrings, UI text, generated reports and documentation.

The remaining Vietnamese is deliberate legacy coupling and is being retired:

- Vietnamese `description` strings inside analysis records; `categories.LEGACY_KEYWORDS` keeps the records
  already written into `.curation_db.json` filterable while they are retired
- The Vietnamese module docstrings in `src/core/*.py`
- The Vietnamese report templates in `ai_stage2_curator.py` and `photo_exporter.py`

When touching these, switch to stable English enum-like values (`"portrait"`, `"floral"`, `"still_life"`) and
keep any localised label in the display layer only.

---

## 8. Data contracts

- The shapes documented in [ARCHITECTURE.md — data contracts](ARCHITECTURE.md#data-contracts) are the
  interface between stages. Changing a key means updating the writer, every reader, and the tests in one commit.
- Cache records stay JSON-serialisable. NumPy scalars and arrays must go through `NumpyEncoder`; a new
  numeric type means extending that encoder, not hand-converting at the call site.
- Add a `schemaVersion` field when a change makes old `.curation_db.json` files misleading, and have the
  loader upgrade or discard them explicitly.
- Distances are Hamming on 64-bit dHash, ratings are 1–5 stars, `tqi` is an integer 0–100. Units belong in the
  key name (`highlightClippedPct`), never in a comment.

---

## 9. Performance

These are product requirements, not optimisations:

- **Never block the UI thread** on I/O or inference. Use a daemon thread plus `after(0, ...)`; publish stale
  results only if the selection still matches.
- **Lazy-load heavy models.** A model is constructed on first use and cached module-side (see
  `ai_stage2_curator.get_yolo_model`), never at import time.
- **Cache at two layers** for thumbnails: RAM keyed by path, disk keyed by base name.
- **Bound the work.** Batch analysis uses a fixed pool; caches have an explicit size ceiling.
- Prefer the camera JPEG preview for scoring; a negative is touched for embedded-preview extraction (grid
  thumbnail, zoom viewer) and for the final copy, never to invent a technical score it cannot support.

---

## 10. Testing

- Engine changes need a test. Tests build their own images with NumPy/OpenCV — the suite must pass on a
  machine with no photo library, no network and no YOLO weights.
- Keep tests fast (< 5 s total) and deterministic: no wall-clock assertions, no drive letters, everything
  through `tmp_path` and `monkeypatch`.
- Test the invariants the photographer depends on: score bounds, cluster collapse, pair matching, sidecar
  content, config precedence.
- Name the test after the behaviour: `test_burst_sequence_collapses_into_one_cluster`, not `test_dedup`.
- A bug fix gets a regression test that fails without the fix — say so in the commit message.
- GUI behaviour is manually smoke-tested; state which paths you exercised in the PR description.

Run:

```bash
python -m pip install -e ".[dev]"
pytest
```

---

## 11. Documentation standard

Every document in this repository is English and follows the structure it is assigned here.

**`README.md`** must contain, in this order:

1. Title and a one-paragraph value statement — what it does and for whom, no marketing adjectives.
2. Links to the deeper documents.
3. Table of contents.
4. Features / behaviour, using tables when there are several parallel items.
5. Requirements (runtime, OS, hardware).
6. Install and Quick start — copy-pasteable, tested commands.
7. Configuration — every setting and its precedence.
8. CLI reference.
9. Project layout — the tree as it actually exists.
10. Development (test, lint) instructions.
11. Known limitations — honest, specific.
12. License.

Rules for all documents:

- Never reference a file that is not in the repository. Broken screenshot links are worse than no screenshots.
- Commands are absolute truth: if the launcher changes, README and `docs/WORKFLOW.md` change in the same commit.
- Prefer tables for parallel facts and fenced blocks for commands. One `#` H1 per file.
- Time-dependent claims (file counts, freed space, dates) belong in `docs/reports/`, not in living docs.
- Screenshots go in `docs/screenshots/`, referenced with repository-relative paths, and are deleted when the
  UI they show no longer exists.
- Keep each document to one concern: README = onboarding, ARCHITECTURE = structure and debt,
  DESIGN_STANDARD = rules, WORKFLOW = the photographer's SOP.

---

## 12. Git conventions

- Branch: `main` for stable work; short-lived `fix/…`, `feat/…` branches for anything larger than a commit.
- Commit message: `type(scope): imperative summary` in English, ≤ 72 characters, then a body
  explaining the *why*. Types: `feat`, `fix`, `refactor`, `chore`, `docs`, `test`, `perf`.
- One logical change per commit. Do not mix a formatting sweep with a behaviour change — reviewers cannot see
  the diff that matters.
- Commit verified work: the tests pass before the commit, not after.
- Never commit photo libraries, model weights, caches or machine-local config; `.gitignore` already covers them.

---

## 13. Definition of done

- [ ] `pytest` passes; new invariants have tests
- [ ] No new drive-letter literals, no new `except Exception: pass`
- [ ] Names, comments and user-visible strings are English
- [ ] Layering respected — engine stays GUI-free
- [ ] README / `docs/` updated in the same commit if behaviour or commands changed
- [ ] `git status` shows nothing unintended, and the diff contains no secret or local path
