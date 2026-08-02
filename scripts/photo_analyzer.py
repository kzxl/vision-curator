"""
photo_analyzer.py - Phân tích chất lượng kỹ thuật ảnh thực tế (Độ nét Laplacian, Nét điểm nhấn Focal Points, Phơi sáng, Bố cục 3x3 & EXIF RAW)
Sử dụng OpenCV, NumPy và ExifRead để giải mã điểm ảnh và trích xuất metadata nhiếp ảnh Canon 5D Mark II.
"""

import os
import cv2
import numpy as np
import exifread

def get_exif_info(file_path):
    """
    Trích xuất thông số EXIF thực tế từ file CR2 hoặc JPG (ISO, Khẩu độ, Tốc độ, Tiêu cự)
    """
    exif_data = {
        "camera": "Canon EOS 5D Mark II",
        "iso": "N/A",
        "aperture": "N/A",
        "shutterSpeed": "N/A",
        "focalLength": "N/A"
    }

    try:
        with open(file_path, 'rb') as f:
            tags = exifread.process_file(f, details=False, stop_tag='EXIF FocalLength')

            if 'Image Model' in tags:
                exif_data["camera"] = str(tags['Image Model'])

            if 'EXIF ISOSpeedRatings' in tags:
                exif_data["iso"] = str(tags['EXIF ISOSpeedRatings'])

            if 'EXIF FNumber' in tags:
                f_num = tags['EXIF FNumber'].values[0]
                exif_data["aperture"] = f"f/{float(f_num.num) / float(f_num.den):.1f}" if f_num.den != 0 else str(f_num)

            if 'EXIF ExposureTime' in tags:
                exp = tags['EXIF ExposureTime'].values[0]
                exif_data["shutterSpeed"] = f"{exp.num}/{exp.den}s" if exp.num != 1 else f"1/{exp.den}s"

            if 'EXIF FocalLength' in tags:
                fl = tags['EXIF FocalLength'].values[0]
                focal_val = float(fl.num) / float(fl.den) if fl.den != 0 else float(fl)
                exif_data["focalLength"] = f"{int(focal_val)}mm"

    except Exception:
        pass

    return exif_data

def detect_subject_focal_sharpness(gray_img):
    """
    Phát hiện các điểm nhấn lấy nét quan trọng (Focal Feature Points - Shi Tomasi Corners / High Contrast Subject Points)
    Đo độ nét tại chính các vùng tập trung chi tiết của chủ thể.
    """
    if gray_img is None or gray_img.size == 0:
        return {"hasSubjectPoints": False, "pointCount": 0, "focalSharpness": 0.0}

    height, width = gray_img.shape
    # Tìm 25 điểm góc chi tiết cao nhất (Shi-Tomasi corner detection)
    corners = cv2.goodFeaturesToTrack(gray_img, maxCorners=25, qualityLevel=0.05, minDistance=30)

    if corners is None or len(corners) == 0:
        return {"hasSubjectPoints": False, "pointCount": 0, "focalSharpness": 0.0}

    crop_vars = []
    patch_size = 40

    for pt in corners:
        x, y = int(pt[0][0]), int(pt[0][1])
        y1, y2 = max(0, y - patch_size), min(height, y + patch_size)
        x1, x2 = max(0, x - patch_size), min(width, x + patch_size)
        patch = gray_img[y1:y2, x1:x2]
        if patch.size > 100:
            crop_vars.append(cv2.Laplacian(patch, cv2.CV_64F).var())

    avg_focal_sharpness = float(np.mean(crop_vars)) if crop_vars else 0.0

    return {
        "hasSubjectPoints": True,
        "pointCount": len(corners),
        "focalSharpness": round(avg_focal_sharpness, 1)
    }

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
    Phân tích chi tiết chuyên sâu chất lượng ảnh JPG/CR2:
    - Độ nét Laplacian toàn bộ ảnh & độ nét vùng điểm nhấn Focal Points của chủ thể
    - Phơi sáng, Dải tương phản (Dynamic Range)
    - Bố cục 3x3
    - Thông số nhiếp ảnh EXIF thực tế (ISO, Khẩu độ, Tốc độ, Tiêu cự)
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
            "focalAnalysis": {"hasSubjectPoints": False, "pointCount": 0, "focalSharpness": 0},
            "exif": {"camera": "Canon EOS 5D Mark II", "iso": "N/A", "aperture": "N/A", "shutterSpeed": "N/A", "focalLength": "N/A"},
            "composition": {"style": "UNKNOWN", "description": "Không thể đọc file ảnh", "compositionScore": 0}
        }

    # Chuyển sang ảnh xám (Grayscale)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 1. Tính độ nét dùng Laplacian Variance toàn bức ảnh
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    sharpness_score = round(laplacian_var, 1)

    # 2. Phân tích độ nét điểm nhấn lấy nét (Focal Points)
    focal_analysis = detect_subject_focal_sharpness(gray)

    # 3. Phân tích độ sáng & phơi sáng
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

    # Kết hợp độ nét tổng thể và độ nét điểm nhấn
    effective_sharpness = max(sharpness_score, focal_analysis["focalSharpness"])

    sharpness_status = "SHARP"
    if effective_sharpness < 50:
        sharpness_status = "BLURRY"
    elif effective_sharpness < 150:
        sharpness_status = "MODERATE"

    # 4. Phân tích Bố cục 3x3
    composition = analyze_composition(gray)

    # 5. Trích xuất thông số EXIF thực tế từ file ảnh
    exif_info = get_exif_info(file_path)

    # 6. Tính điểm tổng hợp (Overall Score)
    normalized_sharpness = min(200.0, effective_sharpness)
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
        "effectiveSharpness": round(effective_sharpness, 1),
        "dynamicRange": dynamic_range,
        "exposureStatus": exposure_status,
        "sharpnessStatus": sharpness_status,
        "focalAnalysis": focal_analysis,
        "exif": exif_info,
        "composition": composition,
        "overallScore": overall_score,
        "stars": stars,
        "isQualityPass": stars >= 3
    }
