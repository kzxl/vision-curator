"""Embedded-preview extraction and the two-tier cache of src/core/thumbnail_manager.py.

The fixtures are stand-ins for TIFF-based negatives: a header followed by the JPEG segments a body embeds.
They reproduce the layout the reader depends on, not the exact file any particular camera writes.
"""

import io
import os

import pytest
from PIL import Image

from src.core.thumbnail_manager import (
    clear_thumbnail_cache,
    extract_embedded_jpeg,
    get_or_create_thumbnail,
    load_image_auto,
)

# Little-endian TIFF magic plus the first IFD offset, which is how CR2, NEF and ARW all begin.
TIFF_HEADER = b"II\x2a\x00\x08\x00\x00\x00"

SUPPORTED_RAWS = [".CR2", ".CR3", ".NEF", ".ARW"]


def _encode(image):
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=60)
    return buffer.getvalue()


def _jpeg(size, noisy):
    width, height = size
    pixels = os.urandom(width * height * 3) if noisy else b"\x20" * (width * height * 3)
    return _encode(Image.frombytes("RGB", (width, height), pixels))


THUMBNAIL_JPEG = _jpeg((32, 24), noisy=False)
PREVIEW_JPEG = _jpeg((480, 320), noisy=True)


@pytest.fixture(autouse=True)
def clean_cache():
    clear_thumbnail_cache()
    yield
    clear_thumbnail_cache()


def _write_raw(path, segments):
    path.write_bytes(TIFF_HEADER + b"".join(segments))
    return path


def test_the_preview_segment_is_larger_than_the_thumbnail_it_must_be_distinguished_from():
    assert len(PREVIEW_JPEG) > len(THUMBNAIL_JPEG)


@pytest.mark.parametrize("extension", SUPPORTED_RAWS)
def test_the_largest_embedded_jpeg_is_the_preview_whatever_order_the_body_writes_them_in(tmp_path, extension):
    """The old rule was "the second JPEG is the preview", which a body that writes them the other way
    round answers with a 32 px thumbnail."""
    for segments in ([THUMBNAIL_JPEG, PREVIEW_JPEG], [PREVIEW_JPEG, THUMBNAIL_JPEG]):
        raw = _write_raw(tmp_path / f"IMG_1{extension}", segments)

        assert extract_embedded_jpeg(str(raw)) == PREVIEW_JPEG


@pytest.mark.parametrize("extension", SUPPORTED_RAWS)
def test_a_preview_reaching_past_the_scan_window_is_skipped_instead_of_half_decoded(tmp_path, extension):
    raw = _write_raw(tmp_path / f"IMG_2{extension}", [THUMBNAIL_JPEG, PREVIEW_JPEG])
    window = len(TIFF_HEADER) + len(THUMBNAIL_JPEG) + 16  # the preview starts inside it but does not finish

    assert extract_embedded_jpeg(str(raw), limit=window) == THUMBNAIL_JPEG


def test_a_negative_with_no_embedded_jpeg_reports_no_preview(tmp_path):
    raw = _write_raw(tmp_path / "IMG_3.NEF", [])

    assert extract_embedded_jpeg(str(raw)) is None
    assert load_image_auto(str(raw)) is None


@pytest.mark.parametrize("extension", SUPPORTED_RAWS)
def test_a_supported_negative_opens_through_its_embedded_preview(tmp_path, extension):
    raw = _write_raw(tmp_path / f"IMG_4{extension}", [THUMBNAIL_JPEG, PREVIEW_JPEG])

    image = load_image_auto(str(raw))

    assert image is not None
    assert image.size == (480, 320)


@pytest.mark.parametrize("extension", SUPPORTED_RAWS)
def test_thumbnail_of_a_supported_negative_is_built_and_cached_on_disk(tmp_path, extension):
    raw = _write_raw(tmp_path / f"IMG_5{extension}", [THUMBNAIL_JPEG, PREVIEW_JPEG])

    thumb = get_or_create_thumbnail(str(raw))

    assert thumb.mode == "RGB"
    assert thumb.size[0] <= 240 and thumb.size[1] <= 160
    assert (tmp_path / ".curation_thumbnails" / "thumb_IMG_5.jpg").exists()


def test_a_plain_preview_still_opens_without_the_raw_path(tmp_path):
    preview = tmp_path / "IMG_6.JPG"
    preview.write_bytes(PREVIEW_JPEG)

    image = load_image_auto(str(preview))

    assert image is not None
    assert image.size == (480, 320)
