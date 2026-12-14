"""
src/core/categories.py — subject categories as stable identifiers.

`export_filtered_photos` used to match on Vietnamese display substrings ("Hoa", "Chân dung", "Tĩnh vật"), so
rewording a label silently disabled the filter and any category the report could not spell was dropped. An id
does not drift: the label is presentation, the id is the decision.

The ids are chosen to mirror the four buckets the curation SOP already works in, plus the leftovers YOLO
reports. Detection classes map onto them here and nowhere else.
"""

PORTRAIT = "portrait"
FLORAL = "floral"
PET = "pet"
STILL_LIFE = "still_life"
VEHICLE = "vehicle"
OTHER = "other"

ALL_CATEGORY_IDS = (PORTRAIT, FLORAL, PET, STILL_LIFE, VEHICLE, OTHER)

# Display text for reports, the grid and Lightroom tags. English, like every other user-visible string.
CATEGORY_LABELS = {
    PORTRAIT: "Portrait",
    FLORAL: "Floral & Botanical",
    PET: "Pet & Animals",
    STILL_LIFE: "Still Life & Interior",
    VEHICLE: "Vehicle",
    OTHER: "Fine Art Detail",
}

# COCO class names the Stage 2 detector can return.
YOLO_CLASS_TO_CATEGORY = {
    "person": PORTRAIT,
    "flower": FLORAL,
    "potted plant": FLORAL,
    "vase": STILL_LIFE,
    "dog": PET,
    "cat": PET,
    "bird": PET,
    "horse": PET,
    "car": VEHICLE,
    "motorbike": VEHICLE,
    "bottle": STILL_LIFE,
    "cup": STILL_LIFE,
    "chair": STILL_LIFE,
    "couch": STILL_LIFE,
    "laptop": OTHER,
}

# Words the Vietnamese labels used before ids existed. A `.curation_db.json` written by an older build stores
# those inside the critique text, so a filter has to keep recognising them.
LEGACY_KEYWORDS = {
    PORTRAIT: ("chân dung", "con người", "portrait"),
    FLORAL: ("hoa", "thực vật", "cây cảnh", "floral", "botanical"),
    PET: ("thú cưng", "động vật", "pet", "animal"),
    STILL_LIFE: ("tĩnh vật", "nội thất", "still life", "interior", "vase"),
    VEHICLE: ("phương tiện", "xe máy", "ô tô", "vehicle", "automobile"),
}

ALL_FILTERS = ("all", "tất cả", "")


def category_of(yolo_class):
    """Map a detected class onto a category id; unknown classes stay `other` instead of vanishing."""
    return YOLO_CLASS_TO_CATEGORY.get((yolo_class or "").strip().lower(), OTHER)


def label_of(category_id):
    return CATEGORY_LABELS.get(category_id, category_id or CATEGORY_LABELS[OTHER])


def normalize(filter_value):
    """Accept a dropdown value from the GUI or a CLI flag and return a category id, or None for 'all'."""
    value = (filter_value or "").strip().lower()
    if value in ALL_FILTERS:
        return None
    if value in ALL_CATEGORY_IDS:
        return value
    # "Only portraits", "Chân dung", the English label — anything that names exactly one bucket
    for category_id, keywords in LEGACY_KEYWORDS.items():
        if any(keyword in value for keyword in keywords):
            return category_id
    return None


def matches(photo_category, filter_value):
    """
    True when a record's `category` survives the requested filter. `photo_category` may be a modern id or a
    legacy Vietnamese label, so both sides are normalised.
    """
    wanted = normalize(filter_value)
    if wanted is None:
        return True
    return _category_of_record_value(photo_category) == wanted


def _category_of_record_value(value):
    value = (value or "").strip().lower()
    if value in ALL_CATEGORY_IDS:
        return value
    for category_id, keywords in LEGACY_KEYWORDS.items():
        if any(keyword in value for keyword in keywords):
            return category_id
    return OTHER
