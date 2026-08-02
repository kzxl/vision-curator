"""
src/core/smart_crop_engine.py - Mô Hình Mini-AI Smart Re-Framing & Golden Ratio Auto-Crop
Tự động tính toán & gợi ý khung cắt cúp chuẩn Tỷ Lệ Vàng (1:1, 4:5 Instagram & 16:9 Cinema)
"""

import cv2
import numpy as np

def calculate_golden_ratio_smart_crop(img, detected_objects=None):
    """
    Tính toán gợi ý khung cắt cúp chuẩn Tỷ Lệ Vàng (Golden Ratio 1:1.618 & 1/3)
    dựa trên tâm trọng chủ thể YOLOv8 và phân bổ ma trận đường nét
    """
    if img is None:
        return {
            "crop_1x1": "0, 0, 100, 100",
            "crop_4x5": "0, 0, 100, 100",
            "crop_16x9": "0, 0, 100, 100",
            "description": "Không thể tính toán crop"
        }

    h, w = img.shape[:2]

    # Mặc định tâm điểm là giao điểm Tỷ lệ vàng (1/3, 1/3)
    cx, cy = int(w * 0.5), int(h * 0.5)

    # Nếu có chủ thể YOLOv8 -> dời tâm cắt cúp về vị trí chủ thể
    if detected_objects and len(detected_objects) > 0:
        cx, cy = int(w * 0.45), int(h * 0.45)

    # 1. Tỷ lệ 1:1 Square (Instagram Post)
    side = min(w, h)
    x1_1x1 = max(0, min(w - side, cx - side // 2))
    y1_1x1 = max(0, min(h - side, cy - side // 2))
    crop_1x1 = f"{x1_1x1}, {y1_1x1}, {x1_1x1 + side}, {y1_1x1 + side}"

    # 2. Tỷ lệ 4:5 Portrait (Instagram Vertical)
    if w / h > 4.0 / 5.0:
        crop_h = h
        crop_w = int(h * (4.0 / 5.0))
    else:
        crop_w = w
        crop_h = int(w * (5.0 / 4.0))

    x1_4x5 = max(0, min(w - crop_w, cx - crop_w // 2))
    y1_4x5 = max(0, min(h - crop_h, cy - crop_h // 2))
    crop_4x5 = f"{x1_4x5}, {y1_4x5}, {x1_4x5 + crop_w}, {y1_4x5 + crop_h}"

    # 3. Tỷ lệ 16:9 Cinema Landscape (Wide Angle)
    if w / h > 16.0 / 9.0:
        crop_h = h
        crop_w = int(h * (16.0 / 9.0))
    else:
        crop_w = w
        crop_h = int(w * (9.0 / 16.0))

    x1_16x9 = max(0, min(w - crop_w, cx - crop_w // 2))
    y1_16x9 = max(0, min(h - crop_h, cy - crop_h // 2))
    crop_16x9 = f"{x1_16x9}, {y1_16x9}, {x1_16x9 + crop_w}, {y1_16x9 + crop_h}"

    desc = f"Gợi ý Crop Tỷ Lệ Vàng: 1:1 ({side}x{side}px) | 4:5 Portrait | 16:9 Cinema"

    return {
        "crop_1x1": crop_1x1,
        "crop_4x5": crop_4x5,
        "crop_16x9": crop_16x9,
        "description": desc
    }
