"""Adobe XMP sidecar output of src/core/xmp_writer.py."""

import pytest

from src.core.xmp_writer import write_adobe_xmp_sidecar


def test_rating_is_clamped_and_description_escaped(tmp_path):
    image = tmp_path / "IMG_9.JPG"
    image.write_bytes(b"")

    written = write_adobe_xmp_sidecar(str(image), stars=9, tags=["AI_Selected"], description="Peak <highlight> detail")

    assert written == [str(tmp_path / "IMG_9.xmp")]
    body = (tmp_path / "IMG_9.xmp").read_text(encoding="utf-8")
    assert 'xmp:Rating="5"' in body
    assert "Peak &lt;highlight&gt; detail" in body
    assert "<rdf:li>AI_Selected</rdf:li>" in body


def test_sidecar_is_mirrored_onto_the_raw_member_of_a_pair(tmp_path):
    (tmp_path / "IMG_8.JPG").write_bytes(b"")
    (tmp_path / "IMG_8.CR2").write_bytes(b"")

    written = write_adobe_xmp_sidecar(str(tmp_path / "IMG_8.JPG"), stars=4)

    assert written[-1].endswith("IMG_8.CR2.xmp")
    assert (tmp_path / "IMG_8.CR2.xmp").exists()


def test_mirror_follows_the_extension_of_the_actual_raw(tmp_path):
    (tmp_path / "IMG_7.JPG").write_bytes(b"")
    (tmp_path / "IMG_7.CR3").write_bytes(b"")

    written = write_adobe_xmp_sidecar(str(tmp_path / "IMG_7.JPG"), stars=5)

    assert written == [str(tmp_path / "IMG_7.xmp"), str(tmp_path / "IMG_7.CR3.xmp")]


def test_a_raw_path_gets_one_sidecar(tmp_path):
    """Writing for the negative must not append the same sidecar twice."""
    raw = tmp_path / "IMG_6.CR2"
    raw.write_bytes(b"")

    written = write_adobe_xmp_sidecar(str(raw), stars=4)

    assert written == [str(tmp_path / "IMG_6.CR2.xmp")]


@pytest.mark.parametrize("raw_ext", [".NEF", ".ARW"])
def test_a_negative_names_its_sidecar_after_itself(tmp_path, raw_ext):
    """Lightroom reads IMG.NEF.xmp; a bare IMG.xmp would leave a Nikon or Sony negative unrated."""
    negative = tmp_path / f"IMG_5{raw_ext}"
    negative.write_bytes(b"")

    written = write_adobe_xmp_sidecar(str(negative), stars=4)

    assert written == [str(tmp_path / f"IMG_5{raw_ext}.xmp")]
    assert not (tmp_path / "IMG_5.xmp").exists()


@pytest.mark.parametrize("raw_ext", [".NEF", ".ARW"])
def test_sidecar_of_a_preview_mirrors_onto_the_newly_enabled_negative(tmp_path, raw_ext):
    (tmp_path / "IMG_4.JPG").write_bytes(b"")
    (tmp_path / f"IMG_4{raw_ext}").write_bytes(b"")

    written = write_adobe_xmp_sidecar(str(tmp_path / "IMG_4.JPG"), stars=5)

    assert written == [str(tmp_path / "IMG_4.xmp"), str(tmp_path / f"IMG_4{raw_ext}.xmp")]


def test_empty_path_writes_nothing():
    assert write_adobe_xmp_sidecar(None) is None
