"""
src/core/photo_analyzer.py - Lõi phân tích chất lượng kỹ thuật & 3 Module Mini-AI Chuyên Sâu (Deep Engine - OpenCV 5.0 Safe)
Tích hợp:
1. Mini-AI Nhận diện Chân dung & Mắt (Face & Eye Quality)
2. Thuật toán Bảng Màu Thẩm Mỹ Palette (5 Dominant Hex Colors & Color Harmony 0-100)
3. Thuật toán Đường Chân Trời Nghiêng (Horizon Tilt Angle) & Ánh Sáng Giờ Vàng
"""

import os
import json
import cv2
import numpy as np
import exifread
from concurrent.futures import ThreadPoolExecutor, as_completed

# Khởi tạo an toàn cho OpenCV 5.0 Alpha
FACE_CASCADE = None
EYE_CASCADE = None
try:
    if hasattr(cv2, 'CascadeClassifier') and hasattr(cv2, 'data'):
        FACE_CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        EYE_CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
except Exception:
    pass

def get_cache_file_path(folder_path):
    return os.path.join(folder_path, ".cache_analysis.json")

def load_cached_analysis(folder_path):
    cache_path = get_cache_file_path(folder_path)
    if os.path.exists(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_cached_analysis(folder_path, cache_data):
    cache_path = get_cache_file_path(folder_path)
    try:
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(cache_data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"⚠️ Không thể lưu cache: {e}")

def get_exif_info(file_path):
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
    if gray_img is None or gray_img.size == 0:
        return {"hasSubjectPoints": False, "pointCount": 0, "focalSharpness": 0.0}

    height, width = gray_img.shape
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

# ---------------- MODULE 1: MINI-AI PHÁT HIỆN CHÂN DỤNG & MẮT ----------------
def detect_face_and_eye_quality(gray_img):
    """Mini-AI phát hiện số lượng khuôn mặt, đo độ nét mắt & kiểm tra nhắm mắt/mở mắt"""
    if gray_img is None or FACE_CASCADE is None or FACE_CASCADE.empty():
        return {"hasFace": False, "faceCount": 0, "eyeStatus": "NO_FACE", "description": "Không có dữ liệu khuôn mặt"}

    try:
        h, w = gray_img.shape
        scale = 1.0
        if h > 800:
            scale = 800.0 / h
            small_gray = cv2.resize(gray_img, (int(w * scale), 800))
        else:
            small_gray = gray_img

        faces = FACE_CASCADE.detectMultiScale(small_gray, scaleFactor=1.1, minNeighbors=4, minSize=(40, 40))

        if len(faces) == 0:
            return {"hasFace": False, "faceCount": 0, "eyeStatus": "NO_FACE", "description": "Không phát hiện khuôn mặt"}

        eye_count = 0
        eye_sharpness_list = []

        for (x, y, fw, fh) in faces:
            face_roi = small_gray[y:y+fh, x:x+fw]
            if EYE_CASCADE and not EYE_CASCADE.empty():
                eyes = EYE_CASCADE.detectMultiScale(face_roi, scaleFactor=1.1, minNeighbors=3, minSize=(15, 15))
                eye_count += len(eyes)
                for (ex, ey, ew, eh) in eyes:
                    eye_patch = face_roi[ey:ey+eh, ex:ex+ew]
                    if eye_patch.size > 50:
                        eye_sharpness_list.append(cv2.Laplacian(eye_patch, cv2.CV_64F).var())

        avg_eye_sharpness = float(np.mean(eye_sharpness_list)) if eye_sharpness_list else 0.0

        eye_status = "EYES_OPEN"
        desc = f"Phát hiện {len(faces)} khuôn mặt nét căng, mắt mở tự nhiên"

        if eye_count == 0 and len(faces) > 0:
            eye_status = "POSSIBLE_BLINK"
            desc = f"Phát hiện {len(faces)} khuôn mặt (Cảnh báo: Có thể chủ thể nhắm mắt/nhắm hờ)"

        return {
            "hasFace": True,
            "faceCount": len(faces),
            "eyeCount": eye_count,
            "eyeSharpness": round(avg_eye_sharpness, 1),
            "eyeStatus": eye_status,
            "description": desc
        }
    except Exception:
        return {"hasFace": False, "faceCount": 0, "eyeStatus": "NO_FACE", "description": "Không phát hiện khuôn mặt"}

# ---------------- MODULE 2: THUẬT TOÁN BẢNG MÀU THẨM MỸ & COLOR HARMONY ----------------
def analyze_color_harmony_palette(img):
    """Trích xuất 5 màu chủ đạo Hex Palette & Chấm điểm Phối Màu Thẩm Mỹ Color Harmony (0-100)"""
    if img is None:
        return {"dominantHex": ["#808080"], "colorHarmonyScore": 75, "style": "NATURAL"}

    try:
        small = cv2.resize(img, (100, 100))
        pixels = small.reshape(-1, 3).astype(np.float32)

        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
        _, labels, centers = cv2.kmeans(pixels, 5, None, criteria, 3, cv2.KMEANS_RANDOM_CENTERS)

        counts = np.bincount(labels.flatten())
        sorted_indices = np.argsort(counts)[::-1]
        sorted_centers = centers[sorted_indices]

        hex_colors = []
        for center in sorted_centers:
            b, g, r = int(center[0]), int(center[1]), int(center[2])
            hex_colors.append(f"#{r:02x}{g:02x}{b:02x}".upper())

        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        hues = hsv[:, :, 0]
        hue_std = float(np.std(hues))

        harmony_score = 80
        style = "HARMONIOUS"

        if hue_std < 15.0:
            harmony_score = 92
            style = "ANALOGOUS_MONO"
        elif 30.0 <= hue_std <= 60.0:
            harmony_score = 95
            style = "COMPLEMENTARY"
        elif hue_std > 70.0:
            harmony_score = 70
            style = "HIGH_VARIANCE"

        return {
            "dominantHex": hex_colors[:5],
            "colorHarmonyScore": harmony_score,
            "style": style
        }
    except Exception:
        return {"dominantHex": ["#808080"], "colorHarmonyScore": 75, "style": "NATURAL"}

# ---------------- MODULE 3: ĐƯỜNG CHÂN TRỜI NGHIÊNG & ÁNH SÁNG GIỜ VÀNG ----------------
def analyze_horizon_and_lighting_style(gray_img, img):
    """Phát hiện độ nghiêng đường chân trời (Horizon Tilt Angle) & nhận diện Giờ Vàng (Golden Hour)"""
    if gray_img is None:
        return {"horizonTilt": 0.0, "isStraight": True, "lightingStyle": "NATURAL"}

    try:
        small_gray = cv2.resize(gray_img, (300, 300))
        edges = cv2.Canny(small_gray, 50, 150)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=40, minLineLength=50, maxLineGap=10)

        tilt_angles = []
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
                if -35.0 <= angle <= 35.0:
                    tilt_angles.append(angle)

        avg_tilt = float(np.mean(tilt_angles)) if tilt_angles else 0.0
        is_straight = abs(avg_tilt) <= 1.5

        b, g, r = cv2.split(img)
        mean_r, mean_b = float(np.mean(r)), float(np.mean(b))
        lighting_style = "NATURAL"

        if mean_r > mean_b * 1.35:
            lighting_style = "GOLDEN_HOUR"
        elif mean_b > mean_r * 1.2:
            lighting_style = "COOL_BLUE_HOUR"

        return {
            "horizonTilt": round(avg_tilt, 1),
            "isStraight": is_straight,
            "lightingStyle": lighting_style
        }
    except Exception:
        return {"horizonTilt": 0.0, "isStraight": True, "lightingStyle": "NATURAL"}

def estimate_noise_level(gray_img):
    if gray_img is None or gray_img.size == 0:
        return {"noiseVal": 0.0, "noiseStatus": "CLEAN", "description": "Ảnh mịn màng"}

    blurred = cv2.GaussianBlur(gray_img, (5, 5), 0)
    noise_diff = cv2.absdiff(gray_img, blurred)
    noise_val = float(np.std(noise_diff))

    status = "CLEAN"
    desc = "Ảnh mịn màng, noise rất thấp"
    if noise_val > 7.5:
        status = "HIGH_NOISE"
        desc = "Nhiễu ISO hạt nặng (High Grain Noise)"
    elif noise_val > 4.5:
        status = "MODERATE_NOISE"
        desc = "Nhiễu hạt vừa phải (Moderate Noise)"

    return {
        "noiseVal": round(noise_val, 2),
        "noiseStatus": status,
        "description": desc
    }

def estimate_bokeh_and_dof(gray_img, focal_sharpness):
    height, width = gray_img.shape
    b_h = max(20, height // 6)
    b_w = max(20, width // 6)

    top_edge = gray_img[0:b_h, :]
    bottom_edge = gray_img[height - b_h:height, :]
    border_var = float((cv2.Laplacian(top_edge, cv2.CV_64F).var() + cv2.Laplacian(bottom_edge, cv2.CV_64F).var()) / 2.0)

    dof_style = "BALANCED_DOF"
    dof_desc = "Độ sâu trường ảnh vừa phải"

    if focal_sharpness > 50 and border_var < (focal_sharpness * 0.45):
        dof_style = "CREAMY_BOKEH"
        dof_desc = "Xóa phông ảo diệu 3D (Creamy Bokeh), nổi bật chủ thể"
    elif border_var > (focal_sharpness * 0.75):
        dof_style = "DEEP_DOF"
        dof_desc = "Độ sâu trường ảnh rộng, nét toàn dải phông nền (Deep DOF)"

    return {
        "borderSharpness": round(border_var, 1),
        "dofStyle": dof_style,
        "description": dof_desc
    }

def analyze_clipping_and_range(gray_img):
    total_pixels = float(gray_img.size)
    highlight_clipped = (np.count_nonzero(gray_img >= 250) / total_pixels) * 100.0
    shadow_clipped = (np.count_nonzero(gray_img <= 5) / total_pixels) * 100.0

    p5 = np.percentile(gray_img, 5)
    p95 = np.percentile(gray_img, 95)
    dynamic_range = round(float(p95 - p5), 1)

    clip_status = "BALANCED_RANGE"
    desc = "Dải sáng hài hòa, giữ trọn chi tiết"

    if highlight_clipped > 1.5 and shadow_clipped > 2.0:
        clip_status = "EXTREME_CLIPPING"
        desc = "Tương phản quá gắt, cháy sáng & mất chi tiết vùng tối"
    elif highlight_clipped > 1.5:
        clip_status = "HIGHLIGHT_CLIPPED"
        desc = "Cháy sáng vùng Highlight (>1.5%)"
    elif shadow_clipped > 2.0:
        clip_status = "SHADOW_CLIPPED"
        desc = "Mất chi tiết vùng Shadow đen (>2.0%)"

    return {
        "dynamicRange": dynamic_range,
        "highlightClippedPct": round(highlight_clipped, 1),
        "shadowClippedPct": round(shadow_clipped, 1),
        "clipStatus": clip_status,
        "description": desc
    }

def analyze_color_saturation_and_tone(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    sat_mean = float(np.mean(hsv[:, :, 1]))

    b, g, r = cv2.split(img)
    mean_r = float(np.mean(r))
    mean_b = float(np.mean(b))
    tone_diff = mean_r - mean_b

    sat_status = "BALANCED_SAT"
    if sat_mean > 120:
        sat_status = "VIBRANT"
    elif sat_mean < 45:
        sat_status = "MUTED"

    tone_status = "NEUTRAL_TONE"
    if tone_diff > 12:
        tone_status = "WARM_TONE"
    elif tone_diff < -12:
        tone_status = "COOL_TONE"

    return {
        "saturationVal": round(sat_mean, 1),
        "satStatus": sat_status,
        "toneStatus": tone_status,
        "toneDiff": round(tone_diff, 1)
    }

def calculate_tqi_score(sharpness, focal_sharpness, exposure_status, noise_info, bokeh_info, clipping_info, face_info=None, color_harmony=None):
    tqi = 70.0

    eff_sharp = max(sharpness, focal_sharpness)
    if eff_sharp > 120:
        tqi += 15.0
    elif eff_sharp > 60:
        tqi += 8.0
    elif eff_sharp < 40:
        tqi -= 25.0

    if exposure_status == "NORMAL":
        tqi += 10.0
    else:
        tqi -= 15.0

    if clipping_info["clipStatus"] == "BALANCED_RANGE":
        tqi += 5.0
    else:
        tqi -= 10.0

    if noise_info["noiseStatus"] == "CLEAN":
        tqi += 5.0
    elif noise_info["noiseStatus"] == "HIGH_NOISE":
        tqi -= 10.0

    if bokeh_info["dofStyle"] == "CREAMY_BOKEH":
        tqi += 5.0

    if face_info and face_info.get("hasFace"):
        if face_info.get("eyeStatus") == "EYES_OPEN":
            tqi += 5.0
        elif face_info.get("eyeStatus") == "POSSIBLE_BLINK":
            tqi -= 15.0

    if color_harmony and color_harmony.get("colorHarmonyScore", 0) >= 90:
        tqi += 5.0

    return max(0, min(100, int(round(tqi))))

def analyze_composition(gray_img):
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
    """Phân tích chi tiết chuyên sâu đa tiêu chí kết hợp 3 Module Mini-AI mới (OpenCV 5.0 Safe)"""
    file_name = os.path.basename(file_path)
    file_size = os.path.getsize(file_path)

    img = cv2.imread(file_path)
    if img is None:
        return {
            "fileName": file_name,
            "filePath": file_path,
            "fileSize": file_size,
            "tqi": 0,
            "avgBrightness": 0,
            "sharpnessScore": 0,
            "exposureStatus": "ERROR",
            "sharpnessStatus": "BLURRY",
            "stars": 1,
            "isQualityPass": False,
            "overallScore": 0,
            "focalAnalysis": {"hasSubjectPoints": False, "pointCount": 0, "focalSharpness": 0},
            "faceAnalysis": {"hasFace": False, "faceCount": 0, "eyeStatus": "NO_FACE"},
            "colorPalette": {"dominantHex": ["#808080"], "colorHarmonyScore": 75},
            "horizonAnalysis": {"horizonTilt": 0.0, "isStraight": True},
            "noiseAnalysis": {"noiseVal": 0, "noiseStatus": "UNKNOWN"},
            "bokehAnalysis": {"borderSharpness": 0, "dofStyle": "UNKNOWN"},
            "clippingAnalysis": {"dynamicRange": 0, "clipStatus": "UNKNOWN"},
            "colorAnalysis": {"saturationVal": 0, "satStatus": "UNKNOWN", "toneStatus": "UNKNOWN"},
            "exif": {"camera": "Canon EOS 5D Mark II", "iso": "N/A", "aperture": "N/A", "shutterSpeed": "N/A", "focalLength": "N/A"},
            "composition": {"style": "UNKNOWN", "description": "Không thể đọc file ảnh", "compositionScore": 0}
        }

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    sharpness_score = round(laplacian_var, 1)

    focal_analysis = detect_subject_focal_sharpness(gray)
    face_analysis = detect_face_and_eye_quality(gray)
    color_palette = analyze_color_harmony_palette(img)
    horizon_analysis = analyze_horizon_and_lighting_style(gray, img)
    noise_analysis = estimate_noise_level(gray)
    bokeh_analysis = estimate_bokeh_and_dof(gray, max(sharpness_score, focal_analysis["focalSharpness"]))
    clipping_analysis = analyze_clipping_and_range(gray)
    color_analysis = analyze_color_saturation_and_tone(img)

    avg_brightness = float(np.mean(gray))

    exposure_status = "NORMAL"
    if avg_brightness < 60:
        exposure_status = "UNDEREXPOSED"
    elif avg_brightness > 200:
        exposure_status = "OVEREXPOSED"

    effective_sharpness = max(sharpness_score, focal_analysis["focalSharpness"])

    sharpness_status = "SHARP"
    if effective_sharpness < 50:
        sharpness_status = "BLURRY"
    elif effective_sharpness < 150:
        sharpness_status = "MODERATE"

    composition = analyze_composition(gray)
    exif_info = get_exif_info(file_path)

    tqi = calculate_tqi_score(sharpness_score, focal_analysis["focalSharpness"], exposure_status, noise_analysis, bokeh_analysis, clipping_analysis, face_analysis, color_palette)

    normalized_sharpness = min(200.0, effective_sharpness)
    overall_score = round(normalized_sharpness * 0.6 + composition["compositionScore"] * 0.4, 1)

    stars = 3
    if tqi >= 80:
        stars = 5
    elif tqi >= 65:
        stars = 4
    elif tqi >= 50:
        stars = 3
    elif sharpness_status == "BLURRY":
        stars = 1
    else:
        stars = 2

    return {
        "fileName": file_name,
        "filePath": file_path,
        "fileSize": file_size,
        "tqi": tqi,
        "avgBrightness": round(avg_brightness, 1),
        "sharpnessScore": sharpness_score,
        "effectiveSharpness": round(effective_sharpness, 1),
        "exposureStatus": exposure_status,
        "sharpnessStatus": sharpness_status,
        "focalAnalysis": focal_analysis,
        "faceAnalysis": face_analysis,
        "colorPalette": color_palette,
        "horizonAnalysis": horizon_analysis,
        "noiseAnalysis": noise_analysis,
        "bokehAnalysis": bokeh_analysis,
        "clippingAnalysis": clipping_analysis,
        "colorAnalysis": color_analysis,
        "exif": exif_info,
        "composition": composition,
        "overallScore": overall_score,
        "stars": stars,
        "isQualityPass": stars >= 3
    }

def analyze_photos_batch_parallel(pairs, max_workers=8, progress_callback=None, folder_path=None):
    total = len(pairs)
    results = [None] * total

    cache_data = load_cached_analysis(folder_path) if folder_path else {}
    pairs_to_process = []

    for idx, pair in enumerate(pairs):
        base_name = pair["baseName"]
        if base_name in cache_data:
            cached_res = cache_data[base_name]
            cached_res_pair = {**cached_res, "pair": pair}
            results[idx] = cached_res_pair
            if progress_callback:
                progress_callback(idx + 1, total, pair["jpgPath"], cached_res_pair)
        else:
            pairs_to_process.append((idx, pair))

    if pairs_to_process:
        def _worker(idx, pair):
            res = analyze_photo(pair["jpgPath"])
            res_pair = {**res, "pair": pair}
            if progress_callback:
                progress_callback(idx + 1, total, pair["jpgPath"], res_pair)
            return idx, res_pair

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(_worker, idx, pair) for idx, pair in pairs_to_process]
            for future in as_completed(futures):
                idx, res_pair = future.result()
                results[idx] = res_pair
                if folder_path:
                    res_copy = {k: v for k, v in res_pair.items() if k != "pair"}
                    cache_data[res_pair["pair"]["baseName"]] = res_copy

        if folder_path:
            save_cached_analysis(folder_path, cache_data)

    return results
