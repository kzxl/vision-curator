"""
photo_analyzer.py - Phân tích chất lượng kỹ thuật ảnh thực tế (Độ nét Laplacian, Phơi sáng & Bố cục 3x3)
Sử dụng OpenCV và NumPy để giải mã điểm ảnh thật.
"""

import os
import cv2
import numpy as np

def analyze_composition(gray_img):
    """
    Phân tích bố cục dựa trên lưới 3x3 ma trận pixel thực sự.
    """
    height, width = gray_img.shape
    h_chunk = height // 3
    w_chunk = width // 3

    grid_luminance = []
    for r in range(3):
        row_lum = []
        for c in range(3):
            sub_region = gray_img[r * h_chunk : (r + 1) * h_chunk, c * w_chunk : (c + 1) * w_chunk]
            avg_lum = float(np.mean(sub_region)) if sub_region.size > 0 else 128.0
            row_lum.append(avg_lum)
        grid_luminance.append(row_lum)

    center_weight = grid_luminance[1][1]
    thirds_weight = (grid_luminance[0][0] + grid_luminance[0][2] + grid_luminance[2][0] + grid_luminance[2][2]) / 4.0
    left_weight = (grid_luminance[0][0] + grid_luminance[1][0] + grid_luminance[2][0]) / 3.0
    right_weight = (grid_luminance[0][2] + grid_luminance[1][2] + grid_luminance[2][2]) / 3.0

    symmetry_diff = abs(left_weight - right_weight)

    style = "NATURAL"
    description = "Bố cục tự nhiên, ánh sáng phân bổ đều"
    composition_score = 75

    if symmetry_diff < 15.0:
        style = "SYMMETRIC"
        description = "Bố cục đối xứng cân bằng (Left-Right Symmetry)"
        composition_score = 90
    elif thirds_weight > center_weight * 1.1:
        style = "RULE_OF_THIRDS"
        description = "Bố cục 1/3 điểm nhấn (Rule of Thirds)"
        composition_score = 95
    elif center_weight > thirds_weight * 1.15:
        style = "CENTERED"
        description = "Bố cục trung tâm nổi bật chủ thể (Center Framing)"
        composition_score = 88

    return {
        "style": style,
        "description": description,
        "compositionScore": composition_score,
        "symmetryDiff": round(symmetry_diff, 1)
    }

def analyze_photo(file_path):
    """
    Phân tích chi tiết chất lượng ảnh JPG (Độ nét Laplacian, Phơi sáng, Dải động, Bố cục)
    """
    file_name = os.path.basename(file_path)
    file_size = os.path.getsize(file_path)

    # Đọc ảnh bằng OpenCV
    img = cv2.imread(file_path)
    if img is None:
        return {
            "fileName": file_name,
            "filePath": file_path,
            "fileSize": file_size,
            "avgBrightness": 0,
            "sharpnessScore": 0,
            "exposureStatus": "ERROR",
            "sharpnessStatus": "BLURRY",
            "stars": 1,
            "isQualityPass": False,
            "overallScore": 0,
            "composition": {"style": "UNKNOWN", "description": "Không thể đọc file ảnh", "compositionScore": 0}
        }

    # Chuyển sang ảnh xám (Grayscale)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 1. Tính độ nét dùng Laplacian Variance
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    sharpness_score = round(laplacian_var, 1)

    # 2. Phân tích độ sáng & phơi sáng
    avg_brightness = float(np.mean(gray))
    std_dev = float(np.std(gray))

    # Dải tương phản (Dynamic Range)
    p5 = np.percentile(gray, 5)
    p95 = np.percentile(gray, 95)
    dynamic_range = round(float(p95 - p5), 1)

    exposure_status = "NORMAL"
    if avg_brightness < 60:
        exposure_status = "UNDEREXPOSED"
    elif avg_brightness > 200:
        exposure_status = "OVEREXPOSED"

    sharpness_status = "SHARP"
    if sharpness_score < 50:
        sharpness_status = "BLURRY"
    elif sharpness_score < 150:
        sharpness_status = "MODERATE"

    # 3. Phân tích Bố cục 3x3
    composition = analyze_composition(gray)

    # 4. Tính điểm tổng hợp (Overall Score)
    normalized_sharpness = min(200.0, sharpness_score)
    overall_score = round(normalized_sharpness * 0.6 + composition["compositionScore"] * 0.4, 1)

    # Đánh giá Sao
    stars = 3
    if sharpness_status == "SHARP" and exposure_status == "NORMAL":
        stars = 5 if overall_score >= 130 else 4
    elif sharpness_status == "BLURRY":
        stars = 1
    elif exposure_status != "NORMAL":
        stars = 2

    return {
        "fileName": file_name,
        "filePath": file_path,
        "fileSize": file_size,
        "avgBrightness": round(avg_brightness, 1),
        "stdDev": round(std_dev, 1),
        "sharpnessScore": sharpness_score,
        "dynamicRange": dynamic_range,
        "exposureStatus": exposure_status,
        "sharpnessStatus": sharpness_status,
        "composition": composition,
        "overallScore": overall_score,
        "stars": stars,
        "isQualityPass": stars >= 3
    }
