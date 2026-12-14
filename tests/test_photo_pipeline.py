"""Stage 1 CLI: scripts/photo_pipeline.py runs on the pooled, folder-cached path."""

import sys

import cv2
import numpy as np

from scripts.photo_pipeline import main
from src.core import photo_analyzer


def _write_frames(folder, count):
    xs = (np.arange(960) // 16)[None, :]
    ys = (np.arange(640) // 16)[:, None]
    grid = (((xs ^ ys) & 1) * 255).astype(np.uint8)
    folder.mkdir(parents=True, exist_ok=True)
    for i in range(count):
        frame = cv2.cvtColor(np.roll(grid, i * 5, axis=1), cv2.COLOR_GRAY2BGR)
        cv2.imwrite(str(folder / f"IMG_{i}.JPG"), frame)


def test_stage1_cli_caches_analysis_and_hash_in_the_source_folder(tmp_path, monkeypatch):
    source = tmp_path / "session"
    _write_frames(source, 4)
    monkeypatch.setattr(sys, "argv", ["photo_pipeline.py", "--dir", str(source), "--out", str(tmp_path / "out")])

    main()

    records = photo_analyzer.load_folder_db(str(source))["records"]
    assert len(records) == 4
    assert all(len(record["dHash"]) == 16 for record in records.values())
    assert (tmp_path / "out" / "BaoCao_BoCuc_Va_ChatLuong.md").exists()


def test_stage1_cli_rerun_decodes_nothing(tmp_path, monkeypatch):
    """The serial loop used to re-analyse every frame on every run; the pooled cache must not."""
    source = tmp_path / "session"
    _write_frames(source, 3)
    monkeypatch.setattr(sys, "argv", ["photo_pipeline.py", "--dir", str(source), "--out", str(tmp_path / "out")])
    main()

    def forbidden(*args, **kwargs):
        raise AssertionError("a warm folder cache must not decode the frames again")

    monkeypatch.setattr(photo_analyzer, "analyze_photo", forbidden)
    monkeypatch.setattr(photo_analyzer, "compute_dhash", forbidden)

    main()
