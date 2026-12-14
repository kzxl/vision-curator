"""RAW+JPG pairing and export filtering of src/core/photo_exporter.py."""

import os

import pytest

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
    assert pairs["IMG_1"]["previewPath"] and pairs["IMG_1"]["rawPath"]
    assert pairs["IMG_2"]["rawPath"] is None
    assert pairs["IMG_2"]["previewPath"].endswith(os.path.join("JPG", "IMG_2.JPG"))
    assert pairs["IMG_3"]["previewPath"] is None
    assert pairs["IMG_3"]["rawPath"].endswith(os.path.join("RAW", "IMG_3.CR2"))


def test_scan_of_missing_folder_returns_empty_list(tmp_path):
    assert scan_photo_pairs(str(tmp_path / "nope")) == []


def test_pair_record_is_named_by_role_not_by_vendor_extension(tmp_path):
    """Callers read these keys as dict lookups, so the shape is a contract and has to stay pinned."""
    _touch(tmp_path / "IMG_1.JPG")
    _touch(tmp_path / "IMG_1.CR2")

    pair = scan_photo_pairs(str(tmp_path))[0]

    assert set(pair) == {"baseName", "previewPath", "rawPath"}


def test_export_transfers_both_members_of_the_pair_and_writes_sidecars(tmp_path):
    raw = _touch(tmp_path / "session" / "IMG_1.CR2")
    preview = _touch(tmp_path / "session" / "IMG_1.JPG")
    photos = [{
        "analysis": {"fileName": "IMG_1.JPG", "stars": 5, "tqi": 88, "exif": {}},
        "pair": {"baseName": "IMG_1", "previewPath": str(preview), "rawPath": str(raw)},
    }]

    out = tmp_path / "out"
    result = export_filtered_photos(str(out), photos, min_stars=4, min_tqi=65)

    assert (out / "JPG" / "IMG_1.JPG").exists()
    assert (out / "RAW" / "IMG_1.CR2").exists()
    assert (out / "JPG" / "IMG_1.xmp").exists()
    assert (out / "RAW" / "IMG_1.CR2.xmp").exists()
    assert result["selectedPhotos"] == photos


@pytest.mark.parametrize("raw_ext", [".NEF", ".ARW"])
def test_export_keeps_a_nikon_or_sony_negative_with_its_preview(tmp_path, raw_ext):
    """The pair is one unit: a rating the JPEG carries but the negative does not is a lost decision."""
    raw = _touch(tmp_path / "session" / f"IMG_9{raw_ext}")
    preview = _touch(tmp_path / "session" / "IMG_9.JPG")
    photos = [{
        "analysis": {"fileName": f"IMG_9.JPG", "stars": 5, "tqi": 90, "exif": {}},
        "pair": {"baseName": "IMG_9", "previewPath": str(preview), "rawPath": str(raw)},
    }]

    out = tmp_path / "out"
    export_filtered_photos(str(out), photos, min_stars=4, min_tqi=65)

    assert (out / "RAW" / f"IMG_9{raw_ext}").exists()
    assert (out / "RAW" / f"IMG_9{raw_ext}.xmp").exists()
    assert (out / "JPG" / "IMG_9.JPG").exists()
    assert (out / "JPG" / "IMG_9.xmp").exists()


@pytest.mark.parametrize("raw_name", ["IMG_10.NEF", "DSC00010.ARW"])
def test_scan_pairs_a_vendor_negative_in_raw_with_its_jpg_in_jpg(tmp_path, raw_name):
    base, ext = os.path.splitext(raw_name)

    _touch(tmp_path / "JPG" / f"{base}.JPG")
    _touch(tmp_path / "RAW" / raw_name)

    pairs = {pair["baseName"]: pair for pair in scan_photo_pairs(str(tmp_path))}

    assert set(pairs) == {base}
    assert pairs[base]["previewPath"].endswith(os.path.join("JPG", f"{base}.JPG"))
    assert pairs[base]["rawPath"].endswith(os.path.join("RAW", raw_name))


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
