"""Adobe XMP sidecar output of src/core/xmp_writer.py."""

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


def test_empty_path_writes_nothing():
    assert write_adobe_xmp_sidecar(None) is None
