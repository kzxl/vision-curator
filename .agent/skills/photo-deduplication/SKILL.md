---
name: photo-deduplication
description: Detect duplicate frames, cluster burst shots and automatically pick the strongest image in each cluster.
---

# Photo Deduplication Skill

Rules for collapsing near-identical frames into one keeper. Implementation:
[`src/core/photo_deduplicator.py`](../../../src/core/photo_deduplicator.py).

## 1. Detection algorithm

### A. Perceptual hashing (dHash)

- Downscale the preview to a 9x8 grayscale strip.
- Compare each adjacent pixel pair to emit a 64-bit signature.
- **Hamming distance** between two signatures:
  - `<= 6` — duplicate or same burst (roughly 90%+ similarity).
  - `7 – 12` — same angle or same composition, different moment.
  - `> 12` — different photograph.

The default clustering threshold is `6`; pass `--threshold` to widen or tighten it.

### B. Burst grouping

- Transitively merge frames whose distance is at or below the threshold into one **cluster**.
- A frame whose hash cannot be computed gets distance `999` against everything, so a corrupt file can never
  absorb good frames into its cluster.

---

## 2. Choosing the best shot

Within each cluster, rank members by `sharpnessScore` then `overallScore` (descending):

1. Highest focal sharpness wins — the frame where the subject landed in focus.
2. Ties fall to overall score, which folds in composition.
3. The winner is tagged **Best Shot** and kept as the representative.
4. Remaining members are tagged **Duplicate**, annotated with `duplicateOf` and `clusterSize`.

Duplicates are reported, not deleted. Quarantining stays a human decision (`Delete` in the studio), which is
what keeps a mis-scored keeper recoverable.

---

## 3. Commands

```bash
python scripts/run_pipeline.py --dir <session-folder>
python scripts/photo_pipeline.py --dir <session-folder> --threshold 8   # merge looser
```
