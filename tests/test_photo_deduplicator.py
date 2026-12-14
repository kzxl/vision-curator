"""Burst-shot clustering of src/core/photo_deduplicator.py."""

import numpy as np
import cv2

from src.core.photo_deduplicator import deduplicate_photos


def _gradient(axis):
    """Ramp along the column axis (vertical) or the row axis (horizontal)."""
    if axis == "vertical":
        return np.tile(np.linspace(0, 255, 960).astype(np.uint8)[None, :], (640, 1))
    return np.tile(np.linspace(0, 255, 640).astype(np.uint8)[:, None], (1, 960))


def _photo(tmp_path, name, gray, sharpness):
    path = tmp_path / f"{name}.JPG"
    cv2.imwrite(str(path), cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR))
    return {"fileName": path.name, "filePath": str(path), "sharpnessScore": sharpness, "overallScore": sharpness}


def test_burst_sequence_collapses_into_one_cluster(tmp_path):
    vertical = _gradient("vertical")
    photos = [
        _photo(tmp_path, "IMG_1", vertical, 120),
        _photo(tmp_path, "IMG_2", np.clip(vertical + 4, 0, 255).astype(np.uint8), 40),
        _photo(tmp_path, "IMG_3", _gradient("horizontal"), 90),
    ]

    result = deduplicate_photos(photos)

    best = sorted(entry["fileName"] for entry in result["bestShots"])
    assert best == ["IMG_1.JPG", "IMG_3.JPG"]
    assert [len(cluster["members"]) for cluster in result["clusters"]] == [2, 1]
    assert result["duplicates"][0]["duplicateOf"] == "IMG_1.JPG"
    assert result["duplicates"][0]["clusterSize"] == 2


def test_unreadable_file_never_clusters_with_valid_frames(tmp_path):
    missing = {"fileName": "IMG_X.JPG", "filePath": str(tmp_path / "IMG_X.JPG"), "sharpnessScore": 999, "overallScore": 999}
    photos = [missing, _photo(tmp_path, "IMG_1", _gradient("vertical"), 10)]

    result = deduplicate_photos(photos)

    assert len(result["bestShots"]) == 2
    assert result["duplicates"] == []
