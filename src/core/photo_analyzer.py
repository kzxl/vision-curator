"""
src/core/photo_analyzer.py - Lõi phân tích chất lượng kỹ thuật & Tích hợp 5 Mô Hình Mini-AI Nhiếp Ảnh Chuyên Biệt
"""

import os
import json
import cv2
import numpy as np
import exifread
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from src.core import thresholds
from src.core import image_stats
from src.core.photo_exporter import scan_photo_pairs
from src.core.photo_deduplicator import compute_dhash
from src.core.nima_aesthetic_engine import evaluate_nima_aesthetic_score
from src.core.smart_crop_engine import calculate_golden_ratio_smart_crop
from src.core.emotion_detector import detect_portrait_emotion_and_smile

FACE_CASCADE = None
EYE_CASCADE = None
try:
    if hasattr(cv2, 'CascadeClassifier') and hasattr(cv2, 'data'):
        FACE_CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        EYE_CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
except Exception:
    pass

DB_FILE_NAME = ".curation_db.json"

def get_folder_db_path(folder_path):
    return os.path.join(folder_path, DB_FILE_NAME)

def load_folder_db(folder_path):
    db_path = get_folder_db_path(folder_path)
    old_cache_path = os.path.join(folder_path, ".cache_analysis.json")

    target_path = db_path if os.path.exists(db_path) else (old_cache_path if os.path.exists(old_cache_path) else None)

    if target_path and os.path.exists(target_path):
        try:
            with open(target_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if "records" in data:
                    return data
                else:
                    return {
                        "folderInfo": {"lastUpdated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
                        "records": data
                    }
        except Exception:
            return {"folderInfo": {}, "records": {}}

    return {"folderInfo": {}, "records": {}}

class NumpyEncoder(json.JSONEncoder):
    """Bộ mã hóa JSON tùy chỉnh chuyển đổi các kiểu dữ liệu NumPy (float32, float64, int64, ndarray) về kiểu chuẩn Python"""
    def default(self, obj):
        if isinstance(obj, (np.integer, np.int64, np.int32, np.int16, np.int8)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float64, np.float32, np.float16)):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, np.bool_):
            return bool(obj)
        return super(NumpyEncoder, self).default(obj)

def save_folder_db(folder_path, db_data):
    db_path = get_folder_db_path(folder_path)
    try:
        db_data["folderInfo"] = {
            "lastUpdated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "totalRecords": len(db_data.get("records", {}))
        }
        with open(db_path, "w", encoding="utf-8") as f:
            json.dump(db_data, f, ensure_ascii=False, indent=2, cls=NumpyEncoder)
    except Exception as e:
        print(f"⚠️ Không thể lưu DB nội bộ cho folder: {e}")

def load_cached_analysis(folder_path):
    db = load_folder_db(folder_path)
    return db.get("records", {})

def save_cached_analysis(folder_path, records_data):
    db = load_folder_db(folder_path)
    db["records"] = records_data
    save_folder_db(folder_path, db)

def get_exif_info(file_path):
    exif_data = {
        "camera": "Unknown",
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

def _laplacian_variance(gray_patch):
    """
    Focus metric: variance of the 3x3 Laplacian response.

    The kernel is float32 because its output over uint8 pixels is integral and fits exactly,
    which halves the buffer a 24 MP frame needs; the reduction then streams that buffer instead
    of copying it to float64 first.
    """
    return image_stats.stddev(cv2.Laplacian(gray_patch, cv2.CV_32F)) ** 2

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
            crop_vars.append(_laplacian_variance(patch))

    avg_focal_sharpness = float(np.mean(crop_vars)) if crop_vars else 0.0

    return {
        "hasSubjectPoints": True,
        "pointCount": len(corners),
        "focalSharpness": round(avg_focal_sharpness, 1)
    }

def detect_face_and_eye_quality(gray_img):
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
                        eye_sharpness_list.append(_laplacian_variance(eye_patch))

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

def analyze_color_harmony_palette(img):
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

def analyze_horizon_and_lighting_style(gray_img, img):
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

        mean_b, _mean_g, mean_r = image_stats.means(img)[:3]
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
    noise_val = image_stats.stddev(noise_diff)

    status = "CLEAN"
    desc = "Ảnh mịn màng, noise rất thấp"
    if noise_val > thresholds.NOISE_HIGH_ABOVE:
        status = "HIGH_NOISE"
        desc = "Nhiễu ISO hạt nặng (High Grain Noise)"
    elif noise_val > thresholds.NOISE_MODERATE_ABOVE:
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
    border_var = (_laplacian_variance(top_edge) + _laplacian_variance(bottom_edge)) / 2.0

    dof_style = "BALANCED_DOF"
    dof_desc = "Độ sâu trường ảnh vừa phải"

    if focal_sharpness > thresholds.FOCAL_SHARPNESS_BOKEH_GATE and border_var < (focal_sharpness * thresholds.BOKEH_BORDER_RATIO_BELOW):
        dof_style = "CREAMY_BOKEH"
        dof_desc = "Xóa phông ảo diệu 3D (Creamy Bokeh), nổi bật chủ thể"
    elif border_var > (focal_sharpness * thresholds.DEEP_DOF_BORDER_RATIO_ABOVE):
        dof_style = "DEEP_DOF"
        dof_desc = "Độ sâu trường ảnh rộng, nét toàn dải phông nền (Deep DOF)"

    return {
        "borderSharpness": round(border_var, 1),
        "dofStyle": dof_style,
        "description": dof_desc
    }

def analyze_clipping_and_range(gray_img):
    total_pixels = float(gray_img.size)
    highlight_clipped = (np.count_nonzero(gray_img >= thresholds.PIXEL_SATURATED_MIN) / total_pixels) * 100.0
    shadow_clipped = (np.count_nonzero(gray_img <= thresholds.PIXEL_CRUSHED_MAX) / total_pixels) * 100.0

    p5, p95 = image_stats.percentiles(gray_img, (5, 95))
    dynamic_range = round(float(p95 - p5), 1)

    clip_status = "BALANCED_RANGE"
    desc = "Dải sáng hài hòa, giữ trọn chi tiết"

    if highlight_clipped > thresholds.HIGHLIGHT_CLIPPED_PCT_ABOVE and shadow_clipped > thresholds.SHADOW_CLIPPED_PCT_ABOVE:
        clip_status = "EXTREME_CLIPPING"
        desc = "Tương phản quá gắt, cháy sáng & mất chi tiết vùng tối"
    elif highlight_clipped > thresholds.HIGHLIGHT_CLIPPED_PCT_ABOVE:
        clip_status = "HIGHLIGHT_CLIPPED"
        desc = "Cháy sáng vùng Highlight (>1.5%)"
    elif shadow_clipped > thresholds.SHADOW_CLIPPED_PCT_ABOVE:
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
    sat_mean = image_stats.means(hsv)[1]

    mean_b, _mean_g, mean_r = image_stats.means(img)[:3]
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

def calculate_tqi_score(sharpness, focal_sharpness, exposure_status, noise_info, bokeh_info, clipping_info, face_info=None, color_harmony=None, nima_info=None):
    tqi = thresholds.TQI_BASE

    eff_sharp = max(sharpness, focal_sharpness)
    if eff_sharp > thresholds.TQI_SHARPNESS_STRONG_ABOVE:
        tqi += thresholds.TQI_SHARPNESS_STRONG_BONUS
    elif eff_sharp > thresholds.TQI_SHARPNESS_OK_ABOVE:
        tqi += thresholds.TQI_SHARPNESS_OK_BONUS
    elif eff_sharp < thresholds.TQI_SHARPNESS_POOR_BELOW:
        tqi -= thresholds.TQI_SHARPNESS_PENALTY

    if exposure_status == "NORMAL":
        tqi += thresholds.TQI_EXPOSURE_OK_BONUS
    else:
        tqi -= thresholds.TQI_EXPOSURE_PENALTY

    if clipping_info["clipStatus"] == "BALANCED_RANGE":
        tqi += thresholds.TQI_CLIPPING_OK_BONUS
    else:
        tqi -= thresholds.TQI_CLIPPING_PENALTY

    if noise_info["noiseStatus"] == "CLEAN":
        tqi += thresholds.TQI_NOISE_CLEAN_BONUS
    elif noise_info["noiseStatus"] == "HIGH_NOISE":
        tqi -= thresholds.TQI_NOISE_HIGH_PENALTY

    if bokeh_info["dofStyle"] == "CREAMY_BOKEH":
        tqi += thresholds.TQI_BOKEH_BONUS

    if face_info and face_info.get("hasFace"):
        if face_info.get("eyeStatus") == "EYES_OPEN":
            tqi += thresholds.TQI_EYES_OPEN_BONUS
        elif face_info.get("eyeStatus") == "POSSIBLE_BLINK":
            tqi -= thresholds.TQI_BLINK_PENALTY

    if color_harmony and color_harmony.get("colorHarmonyScore", 0) >= thresholds.TQI_COLOR_HARMONY_MIN:
        tqi += thresholds.TQI_COLOR_HARMONY_BONUS

    if nima_info and nima_info.get("aestheticScore"):
        n_score = nima_info.get("aestheticScore", 7.0)
        if n_score >= thresholds.TQI_AESTHETIC_STRONG_MIN:
            tqi += thresholds.TQI_AESTHETIC_STRONG_BONUS
        elif n_score < thresholds.TQI_AESTHETIC_WEAK_BELOW:
            tqi -= thresholds.TQI_AESTHETIC_WEAK_PENALTY

    return max(thresholds.TQI_MIN, min(thresholds.TQI_MAX, int(round(tqi))))

def analyze_composition(gray_img):
    if gray_img is None or gray_img.size == 0:
        return {"style": "UNKNOWN", "description": "Không có dữ liệu ảnh", "compositionScore": 70}

    small_gray = cv2.resize(gray_img, (300, 300))
    edges = cv2.Canny(small_gray, 50, 150)

    grid_edges = np.zeros((3, 3), dtype=np.float32)
    for r in range(3):
        for c in range(3):
            cell = edges[r * 100 : (r + 1) * 100, c * 100 : (c + 1) * 100]
            grid_edges[r, c] = float(np.sum(cell > 0))

    total_edges = float(np.sum(grid_edges))
    if total_edges == 0:
        total_edges = 1.0

    center_pct = (grid_edges[1, 1] / total_edges) * 100.0
    thirds_pct = ((grid_edges[0, 1] + grid_edges[1, 0] + grid_edges[1, 2] + grid_edges[2, 1]) / total_edges) * 100.0

    left_half = edges[:, :150]
    right_half_flipped = cv2.flip(edges[:, 150:], 1)
    diff = cv2.absdiff(left_half, right_half_flipped)
    symmetry_error = (float(np.sum(diff > 0)) / total_edges) * 100.0

    style = "NATURAL"
    description = "Bố cục tự nhiên, đường nét phân bổ tự do"
    score = thresholds.COMPOSITION_SCORE_DEFAULT

    if symmetry_error < thresholds.COMPOSITION_SYMMETRY_ERROR_BELOW and center_pct < thresholds.COMPOSITION_SYMMETRIC_CENTER_PCT_BELOW:
        style = "SYMMETRIC"
        description = "Bố cục đối xứng cấu trúc cân bằng (Structural Symmetry)"
        score = thresholds.COMPOSITION_SCORE_SYMMETRIC
    elif thirds_pct > thresholds.COMPOSITION_THIRDS_PCT_ABOVE:
        style = "RULE_OF_THIRDS"
        description = "Bố cục 1/3 chuẩn nhiếp ảnh (Rule of Thirds)"
        score = thresholds.COMPOSITION_SCORE_THIRDS
    elif center_pct > thresholds.COMPOSITION_CENTERED_PCT_ABOVE:
        style = "CENTERED"
        description = "Bố cục trung tâm nổi bật chủ thể (Center Framing)"
        score = thresholds.COMPOSITION_SCORE_CENTERED

    return {
        "style": style,
        "description": description,
        "compositionScore": score,
        "centerPct": round(center_pct, 1),
        "thirdsPct": round(thirds_pct, 1),
        "symmetryError": round(symmetry_error, 1)
    }

def analyze_photo(file_path):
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
            "nimaAnalysis": {"aestheticScore": 5.0, "ratingLabel": "⚠️ Không đọc được ảnh"},
            "smartCrop": {"crop_1x1": "0,0,100,100", "description": "Không có dữ liệu crop"},
            "emotionAnalysis": {"hasEmotionData": False, "description": "Không có dữ liệu cảm xúc"},
            "focalAnalysis": {"hasSubjectPoints": False, "pointCount": 0, "focalSharpness": 0},
            "faceAnalysis": {"hasFace": False, "faceCount": 0, "eyeStatus": "NO_FACE"},
            "colorPalette": {"dominantHex": ["#808080"], "colorHarmonyScore": 75},
            "horizonAnalysis": {"horizonTilt": 0.0, "isStraight": True},
            "noiseAnalysis": {"noiseVal": 0, "noiseStatus": "UNKNOWN"},
            "bokehAnalysis": {"borderSharpness": 0, "dofStyle": "UNKNOWN"},
            "clippingAnalysis": {"dynamicRange": 0, "clipStatus": "UNKNOWN"},
            "colorAnalysis": {"saturationVal": 0, "satStatus": "UNKNOWN", "toneStatus": "UNKNOWN"},
            "exif": {"camera": "Unknown", "iso": "N/A", "aperture": "N/A", "shutterSpeed": "N/A", "focalLength": "N/A"},
            "composition": {"style": "UNKNOWN", "description": "Không thể đọc file ảnh", "compositionScore": 0}
        }

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    laplacian_var = _laplacian_variance(gray)
    sharpness_score = round(laplacian_var, 1)

    focal_analysis = detect_subject_focal_sharpness(gray)
    face_analysis = detect_face_and_eye_quality(gray)
    color_palette = analyze_color_harmony_palette(img)
    horizon_analysis = analyze_horizon_and_lighting_style(gray, img)
    noise_analysis = estimate_noise_level(gray)
    bokeh_analysis = estimate_bokeh_and_dof(gray, max(sharpness_score, focal_analysis["focalSharpness"]))
    clipping_analysis = analyze_clipping_and_range(gray)
    color_analysis = analyze_color_saturation_and_tone(img)

    # 1. Mini-AI NIMA Aesthetic Score Engine
    nima_analysis = evaluate_nima_aesthetic_score(img, gray)

    # 2. Mini-AI Smart Crop Tỷ Lệ Vàng Engine
    smart_crop = calculate_golden_ratio_smart_crop(img)

    # 3. Mini-AI Emotion & Smile Detector Engine
    emotion_analysis = detect_portrait_emotion_and_smile(gray, face_analysis)

    avg_brightness = float(image_stats.means(gray)[0])

    exposure_status = "NORMAL"
    if avg_brightness < thresholds.UNDEREXPOSED_BELOW:
        exposure_status = "UNDEREXPOSED"
    elif avg_brightness > thresholds.OVEREXPOSED_ABOVE:
        exposure_status = "OVEREXPOSED"

    effective_sharpness = max(sharpness_score, focal_analysis["focalSharpness"])

    sharpness_status = "SHARP"
    if effective_sharpness < thresholds.SHARPNESS_BLURRY_BELOW:
        sharpness_status = "BLURRY"
    elif effective_sharpness < thresholds.SHARPNESS_MODERATE_BELOW:
        sharpness_status = "MODERATE"

    composition = analyze_composition(gray)
    exif_info = get_exif_info(file_path)

    tqi = calculate_tqi_score(sharpness_score, focal_analysis["focalSharpness"], exposure_status, noise_analysis, bokeh_analysis, clipping_analysis, face_analysis, color_palette, nima_analysis)

    normalized_sharpness = min(thresholds.SHARPNESS_NORMALIZE_CAP, effective_sharpness)
    overall_score = round(normalized_sharpness * thresholds.OVERALL_WEIGHT_SHARPNESS
                          + composition["compositionScore"] * thresholds.OVERALL_WEIGHT_COMPOSITION, 1)

    stars = 3
    if tqi >= thresholds.STARS_FIVE_TQI_MIN:
        stars = 5
    elif tqi >= thresholds.STARS_FOUR_TQI_MIN:
        stars = 4
    elif tqi >= thresholds.STARS_THREE_TQI_MIN:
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
        "nimaAnalysis": nima_analysis,
        "smartCrop": smart_crop,
        "emotionAnalysis": emotion_analysis,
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
    if isinstance(pairs, str):
        folder_path = pairs
        pairs = scan_photo_pairs(pairs)

    total = len(pairs)
    if total == 0:
        return []

    results = [None] * total

    db_data = load_folder_db(folder_path) if folder_path else {"records": {}}
    records_cache = db_data.get("records", {})
    pairs_to_process = []

    for idx, pair in enumerate(pairs):
        base_name = pair["baseName"]
        cached_res = records_cache.get(base_name)
        if cached_res is not None and cached_res.get("dHash"):
            results[idx] = {**cached_res, "pair": pair}
            if progress_callback:
                progress_callback(idx + 1, total, pair["previewPath"], results[idx])
        else:
            pairs_to_process.append((idx, pair))

    if pairs_to_process:
        def _worker(idx, pair):
            res = records_cache.get(pair["baseName"])
            if res is None:
                try:
                    res = analyze_photo(pair["previewPath"])
                except Exception as e:
                    print(f"⚠️ Lỗi phân tích ảnh {pair.get('previewPath')}: {e}")
                    res = {"fileName": os.path.basename(pair["previewPath"]), "tqi": thresholds.FALLBACK_TQI_ON_ERROR,
                           "stars": thresholds.FALLBACK_STARS_ON_ERROR, "sharpnessScore": 0, "effectiveSharpness": 0}
            if not res.get("dHash"):
                dh = compute_dhash(pair["previewPath"])
                if dh is not None:
                    res = {**res, "dHash": str(dh)}
            res_pair = {**res, "pair": pair}
            if progress_callback:
                progress_callback(idx + 1, total, pair["previewPath"], res_pair)
            return idx, res_pair

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(_worker, idx, pair) for idx, pair in pairs_to_process]
            for future in as_completed(futures):
                idx, res_pair = future.result()
                results[idx] = res_pair
                if folder_path:
                    res_copy = {k: v for k, v in res_pair.items() if k != "pair"}
                    records_cache[res_pair["pair"]["baseName"]] = res_copy

        if folder_path:
            save_folder_db(folder_path, {"records": records_cache})

    return [r for r in results if r is not None]
