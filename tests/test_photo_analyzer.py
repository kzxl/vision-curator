"""Technical analysis invariants of src/core/photo_analyzer.py."""

import numpy as np
import cv2
import imagehash
import pytest
from PIL import Image

from src.core import photo_analyzer
from src.core.photo_analyzer import (
    NumpyEncoder,
    analyze_photo,
    analyze_photos_batch_parallel,
    calculate_tqi_score,
    get_exif_info,
    load_folder_db,
    save_folder_db,
)


def _checkerboard():
    xs = np.arange(960) // 16
    ys = np.arange(640) // 16
    return (((xs[None, :] ^ ys[:, None]) & 1) * 255).astype(np.uint8)


def _write_gray(path, gray):
    cv2.imwrite(str(path), cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR))
    return str(path)


def test_blurred_frame_scores_below_sharp_frame(tmp_path):
    sharp = _write_gray(tmp_path / "sharp.JPG", _checkerboard())
    soft = _write_gray(tmp_path / "soft.JPG", cv2.GaussianBlur(_checkerboard(), (41, 41), 0))

    sharp_res = analyze_photo(sharp)
    soft_res = analyze_photo(soft)

    for res in (sharp_res, soft_res):
        assert 0 <= res["tqi"] <= 100
        assert 1 <= res["stars"] <= 5
        assert res["isQualityPass"] in (True, False)

    assert soft_res["tqi"] < sharp_res["tqi"]
    assert soft_res["effectiveSharpness"] < sharp_res["effectiveSharpness"]


def test_frame_without_exif_does_not_invent_a_camera(tmp_path):
    """Regression: the fallback used to report "Canon EOS 5D Mark II" for every body."""
    path = _write_gray(tmp_path / "no_exif.JPG", _checkerboard())

    assert get_exif_info(path)["camera"] == "Unknown"


def test_unreadable_file_degrades_to_error_report(tmp_path):
    broken = tmp_path / "broken.JPG"
    broken.write_bytes(b"this is not a jpeg")

    res = analyze_photo(str(broken))

    assert res["exposureStatus"] == "ERROR"
    assert res["tqi"] == 0
    assert res["stars"] == 1
    assert res["isQualityPass"] is False
    assert res["exif"]["camera"] == "Unknown"


@pytest.mark.parametrize("extension", [".NEF", ".ARW"])
def test_a_negative_alone_is_reported_instead_of_guessed_at(tmp_path, extension):
    """Enabling a RAW body puts its files in the grid. OpenCV cannot decode the container, and scoring the
    small embedded preview against bands tuned on full-size camera JPEGs would invent a verdict."""
    negative = tmp_path / f"IMG_7{extension}"
    negative.write_bytes(b"II\x2a\x00\x08\x00\x00\x00" + b"not decodable")

    res = analyze_photo(str(negative))

    assert res["exposureStatus"] == "ERROR"
    assert res["isQualityPass"] is False


def test_tqi_score_stays_inside_percentage_bounds():
    best = calculate_tqi_score(
        500, 500, "NORMAL",
        {"noiseStatus": "CLEAN"}, {"dofStyle": "CREAMY_BOKEH"}, {"clipStatus": "BALANCED_RANGE"},
        {"hasFace": True, "eyeStatus": "EYES_OPEN"}, {"colorHarmonyScore": 95}, {"aestheticScore": 9.5},
    )
    worst = calculate_tqi_score(
        0, 0, "UNDEREXPOSED",
        {"noiseStatus": "HIGH_NOISE"}, {"dofStyle": "DEEP_DOF"}, {"clipStatus": "EXTREME_CLIPPING"},
        {"hasFace": True, "eyeStatus": "POSSIBLE_BLINK"}, {"colorHarmonyScore": 10}, {"aestheticScore": 1.5},
    )

    assert 0 <= worst < best <= 100


def test_folder_db_round_trip_preserves_numpy_types(tmp_path):
    assert load_folder_db(str(tmp_path))["records"] == {}

    db = load_folder_db(str(tmp_path))
    db["records"]["IMG_1"] = {"tqi": np.float32(88), "crops": np.array([1, 2]), "pass": np.bool_(True)}
    save_folder_db(str(tmp_path), db)

    reloaded = load_folder_db(str(tmp_path))
    record = reloaded["records"]["IMG_1"]

    assert record["tqi"] == 88
    assert record["crops"] == [1, 2]
    assert record["pass"] is True
    assert reloaded["folderInfo"]["totalRecords"] == 1


def test_numpy_encoder_rejects_unknown_types_like_standard_json():
    with pytest.raises(TypeError):
        NumpyEncoder().default(object())


# --- dHash folded into the parallel worker ------------------------------------------------

def test_batch_parallel_caches_dhash_with_the_analysis(tmp_path):
    sharp = _write_gray(tmp_path / "sharp.JPG", _checkerboard())
    soft = _write_gray(tmp_path / "soft.JPG", cv2.GaussianBlur(_checkerboard(), (41, 41), 0))

    results = analyze_photos_batch_parallel(str(tmp_path))

    assert len(results) == 2
    for res, path in zip(sorted(results, key=lambda r: r["fileName"]), sorted([sharp, soft])):
        assert res["dHash"] == str(imagehash.dhash(Image.open(path)))

    stored = load_folder_db(str(tmp_path))["records"]
    assert sorted(stored) == ["sharp", "soft"]
    assert all(isinstance(record["dHash"], str) for record in stored.values())


def test_warm_cache_needs_neither_analysis_nor_decode(tmp_path, monkeypatch):
    _write_gray(tmp_path / "sharp.JPG", _checkerboard())
    first = analyze_photos_batch_parallel(str(tmp_path))

    def forbidden(*args, **kwargs):
        raise AssertionError("a warm cache must not decode the frame again")

    monkeypatch.setattr(photo_analyzer, "analyze_photo", forbidden)
    monkeypatch.setattr(photo_analyzer, "compute_dhash", forbidden)

    second = analyze_photos_batch_parallel(str(tmp_path))

    assert [(r["dHash"], r["filePath"]) for r in second] == [(r["dHash"], r["filePath"]) for r in first]


def test_cached_record_without_a_hash_backfills_it_without_reanalysing(tmp_path, monkeypatch):
    """A .curation_db.json written before the hash was cached still gets one, once."""
    path = _write_gray(tmp_path / "sharp.JPG", _checkerboard())
    analysed = []
    monkeypatch.setattr(photo_analyzer, "analyze_photo", lambda p: analysed.append(p) or {"filePath": p, "tqi": 55})
    save_folder_db(str(tmp_path), {"records": {"sharp": {"filePath": path, "tqi": 55}}})

    results = analyze_photos_batch_parallel(str(tmp_path))

    assert analysed == []
    assert results[0]["tqi"] == 55
    assert results[0]["dHash"] == str(imagehash.dhash(Image.open(path)))
    assert load_folder_db(str(tmp_path))["records"]["sharp"]["dHash"] == results[0]["dHash"]


def test_undecodable_frame_is_left_without_a_hash(tmp_path, monkeypatch):
    """compute_dhash returns None for a broken file; the record must not claim "None" as a hash."""
    (tmp_path / "broken.JPG").write_bytes(b"this is not a jpeg")
    monkeypatch.setattr(photo_analyzer, "analyze_photo", lambda p: {"filePath": p, "tqi": 0})

    results = analyze_photos_batch_parallel(str(tmp_path))

    assert "dHash" not in results[0]
    assert "dHash" not in load_folder_db(str(tmp_path))["records"]["broken"]
