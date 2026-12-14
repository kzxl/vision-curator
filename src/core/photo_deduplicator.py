"""
src/core/photo_deduplicator.py - Lõi phát hiện ảnh trùng lặp & Phân nhóm Burst Shot bằng dHash
"""

import os
from PIL import Image
import imagehash
import numpy as np

from src.core import thresholds

def compute_dhash(file_path):
    """Tính dHash chuẩn cho file ảnh JPG"""
    try:
        with Image.open(file_path) as img:
            return imagehash.dhash(img)
    except Exception as e:
        print(f"⚠️ Lỗi tính dHash cho {os.path.basename(file_path)}: {e}")
        return None

def hamming_distance(hash1, hash2):
    """Tính khoảng cách Hamming giữa 2 dHash"""
    if hash1 is None or hash2 is None:
        return 999
    return hash1 - hash2

def _resolve_dhash(photo):
    """
    Reuse the dHash the analysis worker stored on the record instead of decoding the file again.

    `.curation_db.json` holds `imagehash`'s hex string; a record without one (a serial caller,
    or a cache written before the hash was cached) still gets the file decoded here.
    """
    value = photo.get("dHash")
    if isinstance(value, imagehash.ImageHash):
        return value
    if isinstance(value, str):
        return imagehash.hex_to_hash(value)
    return compute_dhash(photo.get("filePath"))

def _pack_hashes(photo_hashes):
    """
    Pack every dHash into one uint64 and list the photos that actually have one.

    Bit order is free here: Hamming distance counts differing bits, so any fixed
    packing gives the same result as subtracting two ImageHash objects. Tests pin the
    two against each other.
    """
    packed = np.zeros(len(photo_hashes), dtype=np.uint64)
    valid = []
    for i, photo in enumerate(photo_hashes):
        dh = photo["dHash"]
        if dh is None:
            continue
        bits = np.asarray(dh.hash, dtype=np.bool_).ravel()
        packed[i] = np.packbits(bits, bitorder="little").view("<u8")[0]
        valid.append(i)
    return packed, np.array(valid, dtype=np.int64)

def _close_ahead(packed, valid, seed_offset, index, threshold_distance):
    """Indices after `index` whose dHash is within `threshold_distance` bits of it."""
    tail = valid[seed_offset[index]:]
    return tail[np.bitwise_count(packed[tail] ^ packed[index]) <= threshold_distance]

def deduplicate_photos(photos_list, threshold_distance=thresholds.DUPLICATE_DISTANCE_MAX):
    """Gom nhóm danh sách ảnh dựa trên dHash chuẩn và điểm số chất lượng"""
    photo_hashes = [{**photo, "dHash": _resolve_dhash(photo)} for photo in photos_list]

    packed, valid = _pack_hashes(photo_hashes)
    seed_offset = np.searchsorted(valid, np.arange(len(photo_hashes)), side="right")

    visited = set()
    clusters = []
    duplicates = []
    best_shots = []

    for i, photo in enumerate(photo_hashes):
        if photo["fileName"] in visited:
            continue

        current_cluster = [photo]
        visited.add(photo["fileName"])

        # A frame without a dHash matches nothing, so it only ever seeds a singleton cluster.
        if photo["dHash"] is not None:
            for j in _close_ahead(packed, valid, seed_offset, i, threshold_distance):
                candidate = photo_hashes[j]
                if candidate["fileName"] in visited:
                    continue
                current_cluster.append(candidate)
                visited.add(candidate["fileName"])

        current_cluster.sort(key=lambda x: (x.get("sharpnessScore", 0), x.get("overallScore", 0)), reverse=True)

        best_shot = current_cluster[0]
        best_shots.append(best_shot)

        for k in range(1, len(current_cluster)):
            duplicates.append({
                **current_cluster[k],
                "duplicateOf": best_shot["fileName"],
                "clusterSize": len(current_cluster)
            })

        clusters.append({
            "bestShot": best_shot,
            "members": current_cluster,
            "count": len(current_cluster)
        })

    return {
        "clusters": clusters,
        "duplicates": duplicates,
        "bestShots": best_shots
    }
