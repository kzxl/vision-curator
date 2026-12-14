"""Subject categories are ids; the Vietnamese wording is display text."""

import pathlib

from src.core import categories


def test_detection_classes_map_onto_the_sop_buckets():
    assert categories.category_of("person") == categories.PORTRAIT
    assert categories.category_of("flower") == categories.FLORAL
    assert categories.category_of("Potted Plant") == categories.FLORAL
    assert categories.category_of("dog") == categories.PET
    assert categories.category_of("couch") == categories.STILL_LIFE
    assert categories.category_of("car") == categories.VEHICLE


def test_an_unlisted_class_stays_a_category_instead_of_disappearing():
    assert categories.category_of("toaster") == categories.OTHER
    assert categories.category_of(None) == categories.OTHER


def test_every_id_has_a_label():
    for category_id in categories.ALL_CATEGORY_IDS:
        assert categories.label_of(category_id)


def test_filter_words_normalise_to_one_id():
    assert categories.normalize("all") is None
    assert categories.normalize("Tất cả") is None
    assert categories.normalize(None) is None
    assert categories.normalize(categories.PORTRAIT) == categories.PORTRAIT
    assert categories.normalize("Only portraits") == categories.PORTRAIT


def test_legacy_vietnamese_labels_still_match():
    assert categories.normalize("Chân dung người mẫu") == categories.PORTRAIT
    assert categories.normalize("Thú cưng Mèo (Pet Cat)") == categories.PET
    # the old filter compared "Tĩnh vật" against a label written "Tĩnh Vật" and silently matched nothing
    assert categories.normalize("Nhiếp ảnh Chi Tiết & Tĩnh Vật Nghệ Thuật") == categories.STILL_LIFE


def test_matches_keeps_a_record_whose_stored_label_predates_ids():
    assert categories.matches(categories.FLORAL, "floral")
    assert categories.matches("Hoa & Cận cảnh Thực vật (Floral & Botanical)", categories.FLORAL)
    assert not categories.matches(categories.PORTRAIT, categories.FLORAL)
    assert categories.matches(categories.PORTRAIT, "all")


def test_export_filters_on_category_id(tmp_path):
    from src.core.photo_exporter import export_filtered_photos

    def photo(base_name, category):
        return {
            "analysis": {"fileName": base_name, "stars": 5, "tqi": 90, "exif": {}},
            "pair": {"baseName": base_name},
            "category": category,
        }

    photos = [photo("IMG_1", categories.FLORAL), photo("IMG_2", categories.PORTRAIT)]

    floral = export_filtered_photos(str(tmp_path / "out"), photos, category_filter=categories.FLORAL, is_dry_run=True)
    everything = export_filtered_photos(str(tmp_path / "out"), photos, is_dry_run=True)

    assert [p["pair"]["baseName"] for p in floral["selectedPhotos"]] == ["IMG_1"]
    assert len(everything["selectedPhotos"]) == 2


def test_exporter_holds_no_localized_category_literals():
    source = (pathlib.Path(__file__).parents[1] / "src" / "core" / "photo_exporter.py").read_text(encoding="utf-8")

    for literal in ('"Hoa"', '"Chân dung"', '"Thú cưng"', '"Tĩnh vật"', '"Nội thất"'):
        assert literal not in source
