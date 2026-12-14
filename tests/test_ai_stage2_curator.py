"""Stage 2 promotion copies the pair it actually finds, not the extension it assumes."""

import os

import pytest


@pytest.fixture
def library(tmp_path, monkeypatch):
    monkeypatch.setenv("VISIONCURATOR_ROOT", str(tmp_path))
    return tmp_path


def _critique(base_name, recommended=True):
    return {
        "baseName": base_name,
        "title": "Test frame",
        "category": "floral",
        "categoryLabel": "Floral & Botanical",
        "detectedObjects": [],
        "composition": "Rule of thirds",
        "lighting": "Soft light",
        "reason": "Kept for the test",
        "isRecommended": recommended,
        "analysis": {"tqi": 82, "nimaAnalysis": {"aestheticScore": 8.4, "ratingLabel": "Strong"}},
    }


def test_promotion_finds_the_pair_whatever_its_spelling(library):
    from src.core.ai_stage2_curator import process_ai_selection

    session = library / "2026_08_02"
    selected = library / "ImageSelected"
    os.makedirs(session)
    os.makedirs(selected / "JPG")
    os.makedirs(selected / "RAW")
    (selected / "JPG" / "IMG_1.JPG").write_bytes(b"a")
    (selected / "RAW" / "IMG_1.CR3").write_bytes(b"b")
    (session / "IMG_2.jpeg").write_bytes(b"c")
    (session / "IMG_2.cr2").write_bytes(b"d")

    result = process_ai_selection("2026_08_02", ai_selections=[_critique("IMG_1"), _critique("IMG_2")])

    promote_dir = library / "AISelect" / "2026_08_02"
    assert (promote_dir / "JPG" / "IMG_1.JPG").exists()
    assert (promote_dir / "RAW" / "IMG_1.CR3").exists()
    assert (promote_dir / "JPG" / "IMG_2.jpeg").exists()
    assert (promote_dir / "RAW" / "IMG_2.cr2").exists()
    assert result["count"] == 2


def test_notes_name_the_real_files_of_the_pair(library):
    from src.core.ai_stage2_curator import process_ai_selection

    selected = library / "ImageSelected"
    os.makedirs(selected / "JPG")
    os.makedirs(selected / "RAW")
    (selected / "JPG" / "IMG_3.JPG").write_bytes(b"a")
    (selected / "RAW" / "IMG_3.CR2").write_bytes(b"b")

    result = process_ai_selection("2026_08_02", ai_selections=[_critique("IMG_3")])
    notes = open(result["reportPath"], encoding="utf-8").read()

    assert "IMG_3.CR2" in notes
    assert "IMG_3.JPG" in notes


def test_rejected_frame_is_not_copied(library):
    from src.core.ai_stage2_curator import process_ai_selection

    selected = library / "ImageSelected"
    os.makedirs(selected / "JPG")
    (selected / "JPG" / "IMG_4.JPG").write_bytes(b"a")

    process_ai_selection("2026_08_02", ai_selections=[_critique("IMG_4", recommended=False)])

    assert not (library / "AISelect" / "2026_08_02" / "JPG" / "IMG_4.JPG").exists()
