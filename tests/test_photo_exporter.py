"""RAW+JPG pairing and export filtering of src/core/photo_exporter.py."""

import os

from src.core.photo_exporter import scan_photo_pairs, export_filtered_photos


def _touch(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")
    return path


def test_scan_matches_pairs_across_root_and_media_subfolders(tmp_path):
    _touch(tmp_path / "IMG_1.JPG")
    _touch(tmp_path / "IMG_1.CR2")
    _touch(tmp_path / "JPG" / "IMG_2.JPG")
    _touch(tmp_path / "RAW" / "IMG_3.CR2")
    _touch(tmp_path / "IMG_1.xmp")

    pairs = {pair["baseName"]: pair for pair in scan_photo_pairs(str(tmp_path))}

    assert set(pairs) == {"IMG_1", "IMG_2", "IMG_3"}
    assert pairs["IMG_1"]["jpgPath"] and pairs["IMG_1"]["cr2Path"]
    assert pairs["IMG_2"]["cr2Path"] is None
    assert pairs["IMG_2"]["jpgPath"].endswith(os.path.join("JPG", "IMG_2.JPG"))
    assert pairs["IMG_3"]["jpgPath"] is None
    assert pairs["IMG_3"]["cr2Path"].endswith(os.path.join("RAW", "IMG_3.CR2"))


def test_scan_of_missing_folder_returns_empty_list(tmp_path):
    assert scan_photo_pairs(str(tmp_path / "nope")) == []


def _photo(base_name, stars, tqi):
    return {
        "analysis": {"fileName": f"{base_name}.JPG", "stars": stars, "tqi": tqi, "exif": {}},
        "pair": {"baseName": base_name},
    }


def test_export_keeps_only_frames_above_star_and_tqi_thresholds(tmp_path):
    photos = [_photo("IMG_KEEP", 5, 90), _photo("IMG_SOFT", 2, 40)]

    result = export_filtered_photos(str(tmp_path / "out"), photos, min_stars=4, min_tqi=65, is_dry_run=True)

    assert [entry["pair"]["baseName"] for entry in result["selectedPhotos"]] == ["IMG_KEEP"]
    assert not (tmp_path / "out").exists()


def test_export_skips_photos_without_analysis(tmp_path):
    photos = [{"pair": {"baseName": "IMG_NOCACHE"}}, _photo("IMG_KEEP", 4, 70)]

    result = export_filtered_photos(str(tmp_path / "out"), photos, min_stars=4, min_tqi=65, is_dry_run=True)

    assert len(result["selectedPhotos"]) == 1
