"""
src/core/formats.py - The single registry of image formats the studio recognises.

Every module that has to ask "is this file a preview, a RAW, or neither?" imports from here, so widening
support means editing one tuple instead of hunting literals through the scanner, the thumbnail cache, the
XMP writer and the exporter.

`RAW_EXTENSIONS` lists the formats whose pairing, embedded-preview and sidecar behaviour is covered by
tests. Canon is checked against files from the author's library; Nikon (`.NEF`) and Sony (`.ARW`) are enabled
on fixtures that reproduce the TIFF container layout, so a real-file spot check is still worth doing before
trusting an export of someone else's shoot.
`UNVERIFIED_RAW_EXTENSIONS` names formats the decoding path should handle in principle but that remain out of
`RAW_EXTENSIONS`, so an unverified file is ignored instead of silently half-exported.
"""

import os

PREVIEW_EXTENSIONS = (".jpg", ".jpeg", ".png")
RAW_EXTENSIONS = (".cr2", ".cr3", ".nef", ".arw")
UNVERIFIED_RAW_EXTENSIONS = (".dng", ".orf", ".rw2", ".raf")

# Sub-folders a camera or a previous export may split a session into (IMG_1234.JPG vs IMG_1234.CR2).
MEDIA_SUBFOLDERS = ("jpg", "jpeg", "raw")


def extension_of(path):
    """Lower-case extension including the dot; '' when the file has none."""
    return os.path.splitext(path)[1].lower()


def is_preview(path):
    return extension_of(path) in PREVIEW_EXTENSIONS


def is_raw(path):
    return extension_of(path) in RAW_EXTENSIONS


def is_supported(path):
    return is_preview(path) or is_raw(path)


def is_media_subfolder(name):
    return name.lower() in MEDIA_SUBFOLDERS


def display_name(base_name, actual_path=None):
    """
    File name to show for a frame: the real preview file when it is known, otherwise the bare base name.
    Used instead of assuming a `.JPG` suffix, which mislabels `.CR3`-only or `.jpeg` frames.
    """
    if actual_path:
        return os.path.basename(actual_path)
    return base_name


def _siblings(image_path, extensions):
    """
    Candidate paths for a frame, one per extension in registry order.

    Cameras and this app's own output write uppercase (`IMG_1234.JPG`), so the casing of the path we were
    given decides which spelling to try first — a name without an extension is treated as camera-style.
    Trying the other casing afterwards keeps a lower-cased library findable on a case-sensitive filesystem.
    """
    base, ext = os.path.splitext(image_path)
    upper_first = ext == "" or ext[1:] == ext[1:].upper()
    spelled = [e.upper() for e in extensions] if upper_first else list(extensions)
    spelled += list(extensions) if upper_first else [e.upper() for e in extensions]

    candidates = []
    seen = set()
    for suffix in spelled:
        if suffix not in seen:
            seen.add(suffix)
            candidates.append(f"{base}{suffix}")
    return candidates


def raw_siblings(image_path):
    return _siblings(image_path, RAW_EXTENSIONS)


def preview_siblings(image_path):
    return _siblings(image_path, PREVIEW_EXTENSIONS)


def first_existing(paths):
    for path in paths:
        if os.path.exists(path):
            return path
    return None


def locate_raw(image_path):
    """The RAW member of the frame named by `image_path`, or None."""
    return first_existing(raw_siblings(image_path))


def locate_preview(image_path):
    """The analyzable preview of the frame named by `image_path`, or None."""
    return first_existing(preview_siblings(image_path))
