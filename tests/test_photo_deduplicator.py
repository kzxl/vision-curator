"""Burst-shot clustering of src/core/photo_deduplicator.py."""

import numpy as np
import cv2
import imagehash
import pytest

from src.core import photo_deduplicator
from src.core.photo_deduplicator import (
    deduplicate_photos,
    hamming_distance,
    _close_ahead,
    _pack_hashes,
)


def _gradient(axis):
    """Ramp along the column axis (vertical) or the row axis (horizontal)."""
    if axis == "vertical":
        return np.tile(np.linspace(0, 255, 960).astype(np.uint8)[None, :], (640, 1))
    return np.tile(np.linspace(0, 255, 640).astype(np.uint8)[:, None], (1, 960))


def _photo(tmp_path, name, gray, sharpness):
    path = tmp_path / f"{name}.JPG"
    cv2.imwrite(str(path), cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR))
    return {"fileName": path.name, "filePath": str(path), "sharpnessScore": sharpness, "overallScore": sharpness}


def test_burst_sequence_collapses_into_one_cluster(tmp_path):
    vertical = _gradient("vertical")
    photos = [
        _photo(tmp_path, "IMG_1", vertical, 120),
        _photo(tmp_path, "IMG_2", np.clip(vertical + 4, 0, 255).astype(np.uint8), 40),
        _photo(tmp_path, "IMG_3", _gradient("horizontal"), 90),
    ]

    result = deduplicate_photos(photos)

    best = sorted(entry["fileName"] for entry in result["bestShots"])
    assert best == ["IMG_1.JPG", "IMG_3.JPG"]
    assert [len(cluster["members"]) for cluster in result["clusters"]] == [2, 1]
    assert result["duplicates"][0]["duplicateOf"] == "IMG_1.JPG"
    assert result["duplicates"][0]["clusterSize"] == 2


def test_unreadable_file_never_clusters_with_valid_frames(tmp_path):
    missing = {"fileName": "IMG_X.JPG", "filePath": str(tmp_path / "IMG_X.JPG"), "sharpnessScore": 999, "overallScore": 999}
    photos = [missing, _photo(tmp_path, "IMG_1", _gradient("vertical"), 10)]

    result = deduplicate_photos(photos)

    assert len(result["bestShots"]) == 2
    assert result["duplicates"] == []


# --- packed uint64 distance vs the pairwise imagehash loop -------------------------------

def _dhash(bits):
    """The 8x8 bool grid that _pack_hashes turns into the uint64 `bits`."""
    raw = np.array([bits], dtype=np.uint64).view(np.uint8)
    return imagehash.ImageHash(np.unpackbits(raw, bitorder="little").astype(bool).reshape(8, 8))


def _reference_pairwise_loop(photo_hashes, threshold_distance):
    """The clustering the module did before vectorising: compare every later frame in Python."""
    visited = set()
    clusters = []
    duplicates = []
    best_shots = []

    for i in range(len(photo_hashes)):
        photo = photo_hashes[i]
        if photo["fileName"] in visited:
            continue

        current_cluster = [photo]
        visited.add(photo["fileName"])

        for j in range(i + 1, len(photo_hashes)):
            candidate = photo_hashes[j]
            if candidate["fileName"] in visited:
                continue
            if hamming_distance(photo["dHash"], candidate["dHash"]) <= threshold_distance:
                current_cluster.append(candidate)
                visited.add(candidate["fileName"])

        current_cluster.sort(key=lambda x: (x.get("sharpnessScore", 0), x.get("overallScore", 0)), reverse=True)
        best_shot = current_cluster[0]
        best_shots.append(best_shot)
        for k in range(1, len(current_cluster)):
            duplicates.append({
                **current_cluster[k],
                "duplicateOf": best_shot["fileName"],
                "clusterSize": len(current_cluster),
            })
        clusters.append({"bestShot": best_shot, "members": current_cluster, "count": len(current_cluster)})

    return {"clusters": clusters, "duplicates": duplicates, "bestShots": best_shots}


def _shape(result):
    """Cluster membership as names, in the order produced: ties are order-sensitive."""
    return {
        "clusters": [[p["fileName"] for p in cluster["members"]] for cluster in result["clusters"]],
        "counts": [cluster["count"] for cluster in result["clusters"]],
        "best_shots": [p["fileName"] for p in result["bestShots"]],
        "duplicates": [(p["fileName"], p["duplicateOf"], p["clusterSize"]) for p in result["duplicates"]],
    }


@pytest.fixture
def hashed_frames(monkeypatch):
    """Feed deduplicate_photos preset dHashes instead of decoding files from disk."""
    def install(hashes):
        table = {f"frame{i}": dh for i, dh in enumerate(hashes)}
        monkeypatch.setattr(photo_deduplicator, "compute_dhash", lambda path: table[path])
        return [
            {"fileName": f"frame{i}", "filePath": f"frame{i}", "dHash": dh, "sharpnessScore": i, "overallScore": i}
            for i, dh in enumerate(hashes)
        ]

    return install


def _random_bits(rng):
    return int(rng.integers(0, np.uint64(2**63), dtype=np.uint64))


def _mutations(rng, base, count):
    """A burst: every frame differs from the previous one by 0-10 of the 64 hash bits."""
    hashes = [_dhash(base)]
    for _ in range(count - 1):
        base ^= sum(1 << int(bit) for bit in rng.choice(64, size=int(rng.integers(0, 11)), replace=False))
        hashes.append(_dhash(base))
    return hashes


@pytest.mark.parametrize("seed", range(8))
@pytest.mark.parametrize("threshold", [0, 3, 6, 12])
def test_vectorised_clustering_matches_the_pairwise_loop(hashed_frames, seed, threshold):
    rng = np.random.default_rng(seed)
    hashes = []
    for _ in range(int(rng.integers(2, 25))):
        roll = rng.random()
        if roll < 0.15:
            hashes.append(None)
        elif roll < 0.75:
            hashes.extend(_mutations(rng, _random_bits(rng), int(rng.integers(2, 5))))
        else:
            hashes.append(_dhash(_random_bits(rng)))
    frames = hashed_frames(hashes)

    produced = _shape(deduplicate_photos([{k: v for k, v in frame.items() if k != "dHash"} for frame in frames], threshold))
    expected = _shape(_reference_pairwise_loop(frames, threshold))

    assert produced == expected


def test_packed_popcount_equals_imagehash_subtraction():
    rng = np.random.default_rng(11)
    values = [int(rng.integers(0, np.uint64(2**63), dtype=np.uint64)) for _ in range(12)]
    frames = [{"fileName": f"f{i}", "filePath": f"f{i}", "dHash": _dhash(v)} for i, v in enumerate(values)]
    packed, valid = _pack_hashes(frames)

    assert list(valid) == list(range(len(frames)))
    for i in range(len(values)):
        for j in range(len(values)):
            assert int(np.bitwise_count(packed[i] ^ packed[j])) == hamming_distance(frames[i]["dHash"], frames[j]["dHash"])


def test_near_chain_keeps_the_first_seed_as_owner(hashed_frames):
    # frame0~frame1 and frame1~frame2 but frame0!~frame2 (3 bits apart, threshold 2):
    # a seed only claims what it can reach itself, so frame2 opens the next cluster.
    # Members come back best-shot first, and the fixture scores a later frame higher.
    frames = hashed_frames([_dhash(0b0000), _dhash(0b0011), _dhash(0b0111)])

    result = deduplicate_photos([{k: v for k, v in frame.items() if k != "dHash"} for frame in frames], 2)

    assert _shape(result)["clusters"] == [["frame1", "frame0"], ["frame2"]]
    assert _shape(result)["duplicates"] == [("frame0", "frame1", 2)]


def test_threshold_zero_only_groups_identical_hashes(hashed_frames):
    frames = hashed_frames([_dhash(0), _dhash(0), _dhash(1), _dhash(1 << 63)])
    photos = [{k: v for k, v in frame.items() if k != "dHash"} for frame in frames]

    assert _shape(deduplicate_photos(photos, 0))["clusters"] == [["frame1", "frame0"], ["frame2"], ["frame3"]]


def test_repeated_file_name_is_claimed_by_the_first_cluster(hashed_frames):
    # The grouping key is fileName, so a same-named frame too far away to match still drops out.
    frames = hashed_frames([_dhash(0), _dhash(2**64 - 1)])
    photos = [{**frame, "fileName": "same"} for frame in frames]

    assert _shape(deduplicate_photos(photos, 6))["clusters"] == [["same"]]


def test_unreadable_seed_does_not_claim_a_sparse_hash(hashed_frames):
    # packed[missing] is 0, which sits within the threshold of any low-popcount hash; the guard skips it.
    frames = hashed_frames([None, _dhash(0b11)])
    photos = [{k: v for k, v in frame.items() if k != "dHash"} for frame in frames]

    result = deduplicate_photos(photos)

    assert _shape(result)["clusters"] == [["frame0"], ["frame1"]]
    assert result["duplicates"] == []


def test_close_ahead_only_walks_forward(hashed_frames):
    frames = hashed_frames([_dhash(0), _dhash(0), _dhash(0)])
    packed, valid = _pack_hashes(frames)
    seed_offset = np.searchsorted(valid, np.arange(len(frames)), side="right")

    assert list(_close_ahead(packed, valid, seed_offset, 0, 6)) == [1, 2]
    assert list(_close_ahead(packed, valid, seed_offset, 2, 6)) == []
    assert list(_close_ahead(packed, valid, seed_offset, 1, 6)) == [2]


def test_hex_record_hash_round_trips_to_the_same_object():
    dh = _dhash(0x0123456789abcdef)

    assert photo_deduplicator._resolve_dhash({"dHash": str(dh)}) == dh


def test_hex_record_hash_is_reused_instead_of_decoding_the_file(monkeypatch):
    def never_decodes(path):
        raise AssertionError("a record that already carries a dHash must not re-decode its file")

    monkeypatch.setattr(photo_deduplicator, "compute_dhash", never_decodes)
    photos = [
        {"fileName": "f0", "filePath": "p0", "dHash": str(_dhash(0b0011)), "sharpnessScore": 0, "overallScore": 0},
        {"fileName": "f1", "filePath": "p1", "dHash": str(_dhash(0b0000)), "sharpnessScore": 1, "overallScore": 1},
        {"fileName": "f2", "filePath": "p2", "dHash": str(_dhash(0b1111)), "sharpnessScore": 2, "overallScore": 2},
    ]

    result = deduplicate_photos(photos, 2)

    assert _shape(result)["clusters"] == [["f2", "f1", "f0"]]


def test_hex_record_hash_matches_the_file_decoded_result(tmp_path):
    """A hash carried on the record must cluster exactly like decoding the same frame."""
    vertical = _gradient("vertical")
    photos = [
        _photo(tmp_path, "IMG_1", vertical, 120),
        _photo(tmp_path, "IMG_2", np.clip(vertical + 4, 0, 255).astype(np.uint8), 40),
        _photo(tmp_path, "IMG_3", _gradient("horizontal"), 90),
    ]

    cached = [{**p, "dHash": str(photo_deduplicator.compute_dhash(p["filePath"]))} for p in photos]

    assert _shape(deduplicate_photos(cached)) == _shape(deduplicate_photos(photos))


def test_null_record_hash_falls_back_to_decoding_the_file(hashed_frames):
    frames = hashed_frames([_dhash(0), _dhash(2**64 - 1)])
    photos = [{**frame, "dHash": None} for frame in frames]

    result = deduplicate_photos(photos)

    assert _shape(result)["clusters"] == [["frame0"], ["frame1"]]
    assert result["duplicates"] == []
