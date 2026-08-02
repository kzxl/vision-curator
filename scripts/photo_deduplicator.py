"""
photo_deduplicator.py - Phát hiện ảnh trùng lặp & Phân nhóm Burst Shot bằng dHash (Difference Hash)
Sử dụng Pillow và imagehash để tính dHash chuẩn 9x8 Grayscale và Hamming distance.
"""

import os
from PIL import Image
import imagehash

def compute_dhash(file_path):
    """
    Tính dHash (Difference Hash) chuẩn cho file ảnh
    @param file_path: Đường dẫn ảnh JPG
    @returns: Đối tượng ImageHash hoặc None nếu lỗi
    """
    try:
        with Image.open(file_path) as img:
            return imagehash.dhash(img)
    except Exception as e:
        print(f"⚠️ Lỗi tính dHash cho {os.path.basename(file_path)}: {e}")
        return None

def hamming_distance(hash1, hash2):
    """
    Tính khoảng cách Hamming giữa 2 dHash
    @returns: Số lượng bit khác nhau (0 = trùng tuyệt đối)
    """
    if hash1 is None or hash2 is None:
        return 999
    return hash1 - hash2

def deduplicate_photos(photos_list, threshold_distance=6):
    """
    Gom nhóm danh sách ảnh dựa trên dHash chuẩn và điểm số chất lượng (Laplacian sharpness).
    @param photos_list: Danh sách dict thông số ảnh từ photo_analyzer
    @param threshold_distance: Ngưỡng Hamming Distance (mặc định <= 6 tương ứng trùng >= 90%)
    @returns: Dict { clusters, duplicates, bestShots }
    """
    # 1. Tính dHash cho tất cả ảnh
    photo_hashes = []
    for photo in photos_list:
        dh = compute_dhash(photo["filePath"])
        photo_hashes.append({
            **photo,
            "dHash": dh
        })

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

            dist = hamming_distance(photo["dHash"], candidate["dHash"])
            if dist <= threshold_distance:
                current_cluster.append(candidate)
                visited.add(candidate["fileName"])

        # Sắp xếp ảnh trong cụm theo điểm độ nét (Sharpness Score) giảm dần
        current_cluster.sort(key=lambda x: (x.get("sharpnessScore", 0), x.get("overallScore", 0)), reverse=True)

        best_shot = current_cluster[0]
        best_shots.append(best_shot)

        # Các ảnh còn lại trong cụm là ảnh trùng lặp (Duplicate)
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
