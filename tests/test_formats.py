"""The format registry is the only place that decides which extensions count as preview or RAW."""

import os

from src.core import formats


def test_support_is_limited_to_enabled_formats():
    assert formats.is_preview("IMG_1.JPG")
    assert formats.is_preview("IMG_1.jpeg")
    assert formats.is_preview("IMG_1.PNG")
    assert formats.is_raw("IMG_1.CR2")
    assert formats.is_raw("IMG_1.cr3")
    assert formats.is_raw("IMG_1.NEF")
    assert formats.is_raw("IMG_1.arw")

    assert not formats.is_supported("IMG_1.DNG")
    assert not formats.is_supported("IMG_1.tiff")
    assert not formats.is_supported("notes.txt")


def test_registry_pins_which_bodies_are_enabled_and_which_are_declared_only():
    """Promoting a format is a reviewed decision, so the two tuples are asserted rather than derived."""
    assert set(formats.RAW_EXTENSIONS) == {".cr2", ".cr3", ".nef", ".arw"}
    assert set(formats.UNVERIFIED_RAW_EXTENSIONS) == {".dng", ".orf", ".rw2", ".raf"}


def test_unverified_formats_are_declared_but_not_enabled():
    for ext in formats.UNVERIFIED_RAW_EXTENSIONS:
        assert formats.extension_of(f"IMG_1{ext.upper()}") == ext
        assert ext not in formats.RAW_EXTENSIONS


def test_extension_of_handles_missing_extension():
    assert formats.extension_of("/library/2026_08_02/IMG_1") == ""


def test_media_subfolders_are_matched_case_insensitively():
    assert formats.is_media_subfolder("JPG")
    assert formats.is_media_subfolder("raw")
    assert not formats.is_media_subfolder("AISelect")


def test_sibling_lookup_finds_the_uppercase_name_a_camera_writes(tmp_path):
    raw = tmp_path / "IMG_1234.CR2"
    raw.write_bytes(b"")

    assert formats.locate_raw(str(tmp_path / "IMG_1234")) == str(raw)
    assert formats.locate_raw(str(tmp_path / "IMG_1234.CR2")) == str(raw)
    assert formats.locate_preview(str(tmp_path / "IMG_1234")) is None


def test_sibling_lookup_finds_the_nikon_and_sony_names_a_camera_writes(tmp_path):
    nikon = tmp_path / "IMG_5678.NEF"
    nikon.write_bytes(b"")
    sony = tmp_path / "DSC00432.ARW"
    sony.write_bytes(b"")

    assert formats.locate_raw(str(tmp_path / "IMG_5678")) == str(nikon)
    assert formats.locate_raw(str(tmp_path / "DSC00432")) == str(sony)


def test_preview_siblings_follow_registry_order(tmp_path):
    (tmp_path / "IMG_1.JPEG").write_bytes(b"")

    assert formats.locate_preview(str(tmp_path / "IMG_1")) == str(tmp_path / "IMG_1.JPEG")


def test_display_name_prefers_the_real_file(tmp_path):
    assert formats.display_name("IMG_1", str(tmp_path / "IMG_1.CR3")) == "IMG_1.CR3"
    assert formats.display_name("IMG_1", None) == "IMG_1"


def test_scanner_pairs_files_from_the_registry(tmp_path):
    from src.core.photo_exporter import scan_photo_pairs

    for name in ("IMG_1.JPG", "IMG_1.NEF", "IMG_2.arw", "IMG_3.DNG", "IMG_3.JPG", "notes.txt"):
        (tmp_path / name).write_bytes(b"")
    os.makedirs(tmp_path / "RAW")
    (tmp_path / "RAW" / "IMG_4.CR2").write_bytes(b"")

    pairs = {p["baseName"]: p for p in scan_photo_pairs(str(tmp_path))}

    assert set(pairs) == {"IMG_1", "IMG_2", "IMG_3", "IMG_4"}
    assert pairs["IMG_1"]["rawPath"].endswith("IMG_1.NEF")
    assert pairs["IMG_2"]["rawPath"].endswith("IMG_2.arw")
    assert pairs["IMG_3"]["previewPath"].endswith("IMG_3.JPG")
    assert pairs["IMG_3"]["rawPath"] is None  # .DNG stays unpaired until it is enabled
    assert pairs["IMG_4"]["rawPath"].endswith(os.path.join("RAW", "IMG_4.CR2"))
