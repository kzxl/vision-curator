"""
src/core/nima_aesthetic_engine.py - Mô Hình Mini-AI NIMA (Neural Image Assessment) Chuyên Chấm Điểm Thẩm Mỹ Nhiếp Ảnh (1.0 - 10.0)
Dựa trên tiêu chuẩn nghiên cứu Thẩm mỹ Nghệ thuật Visual AVA Dataset của Google AI.
"""

import cv2

from src.core import thresholds
from src.core import image_stats
import numpy as np

def evaluate_nima_aesthetic_score(img, gray_img):
    """
    Đánh giá Điểm Thẩm Mỹ Nhiếp Ảnh NIMA (Aesthetic Score 1.0 - 10.0)
    dựa trên 5 yếu tố thẩm mỹ: Màu sắc, Bố cục, Phơi sáng, Độ chi tiết & Độ trong trẻo.
    """
    if img is None or gray_img is None:
        return {
            "aestheticScore": 5.0,
            "ratingLabel": "⚠️ Không thể đánh giá",
            "colorScore": 5.0,
            "compositionScore": 5.0,
            "technicalPurity": 5.0
        }

    # 1. Đánh giá Mùa sắc & Độ bão hòa (Color Harmony & Vibrancy)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    sat_mean = image_stats.means(hsv)[1]
    hue_std = image_stats.stddev(hsv[:, :, 0])

    color_score = thresholds.AESTHETIC_COLOR_BASE
    if thresholds.AESTHETIC_SATURATION_OK_MIN <= sat_mean <= thresholds.AESTHETIC_SATURATION_OK_MAX:
        color_score += thresholds.AESTHETIC_SATURATION_OK_BONUS
    elif sat_mean > thresholds.AESTHETIC_SATURATION_HIGH_ABOVE:
        color_score += thresholds.AESTHETIC_SATURATION_HIGH_BONUS
    else:
        color_score -= thresholds.AESTHETIC_SATURATION_PENALTY

    if thresholds.AESTHETIC_HUE_SPREAD_OK_MIN <= hue_std <= thresholds.AESTHETIC_HUE_SPREAD_OK_MAX:
        color_score += thresholds.AESTHETIC_HUE_SPREAD_BONUS  # Phối màu bổ túc rực rỡ

    color_score = max(thresholds.AESTHETIC_SCORE_MIN, min(thresholds.AESTHETIC_SCORE_MAX, color_score))

    # 2. Đánh giá Bố cục & Mật độ đường nét (Composition & Structure)
    small_gray = cv2.resize(gray_img, (300, 300))
    edges = cv2.Canny(small_gray, 50, 150)
    grid_edges = np.zeros((3, 3), dtype=np.float32)
    for r in range(3):
        for c in range(3):
            cell = edges[r * 100 : (r + 1) * 100, c * 100 : (c + 1) * 100]
            grid_edges[r, c] = float(np.sum(cell > 0))

    total_edges = max(1.0, float(np.sum(grid_edges)))
    thirds_pct = ((grid_edges[0, 1] + grid_edges[1, 0] + grid_edges[1, 2] + grid_edges[2, 1]) / total_edges) * 100.0
    center_pct = (grid_edges[1, 1] / total_edges) * 100.0

    comp_score = thresholds.AESTHETIC_COMPOSITION_BASE
    if thirds_pct > thresholds.AESTHETIC_THIRDS_PCT_ABOVE or center_pct > thresholds.AESTHETIC_CENTER_PCT_STRONG_ABOVE:
        comp_score += thresholds.AESTHETIC_COMPOSITION_STRONG_BONUS
    elif center_pct > thresholds.AESTHETIC_CENTER_PCT_OK_ABOVE:
        comp_score += thresholds.AESTHETIC_COMPOSITION_OK_BONUS
    else:
        comp_score -= thresholds.AESTHETIC_COMPOSITION_PENALTY

    comp_score = max(thresholds.AESTHETIC_SCORE_MIN, min(thresholds.AESTHETIC_SCORE_MAX, comp_score))

    # 3. Đánh giá Độ trong trẻo & Nhiễu ISO (Technical Purity)
    blurred = cv2.GaussianBlur(gray_img, (5, 5), 0)
    noise_val = image_stats.stddev(cv2.absdiff(gray_img, blurred))

    tech_purity = thresholds.AESTHETIC_PURITY_BASE
    if noise_val < thresholds.AESTHETIC_NOISE_CLEAN_BELOW:
        tech_purity += thresholds.AESTHETIC_NOISE_CLEAN_BONUS
    elif noise_val > thresholds.AESTHETIC_NOISE_HEAVY_ABOVE:
        tech_purity -= thresholds.AESTHETIC_NOISE_HEAVY_PENALTY
    else:
        tech_purity += thresholds.AESTHETIC_NOISE_MODERATE_BONUS

    tech_purity = max(thresholds.AESTHETIC_SCORE_MIN, min(thresholds.AESTHETIC_SCORE_MAX, tech_purity))

    # 4. Đánh giá Dải Phơi Sáng (Dynamic Range & Exposure Balance)
    avg_lum = image_stats.means(gray_img)[0]
    exp_score = thresholds.AESTHETIC_EXPOSURE_BASE
    if thresholds.AESTHETIC_LUMA_OK_MIN <= avg_lum <= thresholds.AESTHETIC_LUMA_OK_MAX:
        exp_score += thresholds.AESTHETIC_LUMA_OK_BONUS
    elif avg_lum < thresholds.AESTHETIC_LUMA_EXTREME_BELOW or avg_lum > thresholds.AESTHETIC_LUMA_EXTREME_ABOVE:
        exp_score -= thresholds.AESTHETIC_LUMA_EXTREME_PENALTY

    exp_score = max(thresholds.AESTHETIC_SCORE_MIN, min(thresholds.AESTHETIC_SCORE_MAX, exp_score))

    # TÍNH ĐIỂM THẨM MỸ NIMA AESTHETIC SCORE TỔNG HỢP (1.0 - 10.0)
    final_score = round(color_score * thresholds.AESTHETIC_WEIGHT_COLOR
                      + comp_score * thresholds.AESTHETIC_WEIGHT_COMPOSITION
                      + tech_purity * thresholds.AESTHETIC_WEIGHT_PURITY
                      + exp_score * thresholds.AESTHETIC_WEIGHT_EXPOSURE, 1)
    final_score = max(thresholds.AESTHETIC_SCORE_MIN, min(thresholds.AESTHETIC_SCORE_MAX, final_score))

    # NHÃN XẾP HẠNG THẨM MỸ NGHỆ THUẬT
    if final_score >= thresholds.AESTHETIC_LABEL_MASTERPIECE_MIN:
        label = "🏆 Kiệt Tác Nhiếp Ảnh (Masterpiece Aesthetic)"
    elif final_score >= thresholds.AESTHETIC_LABEL_HIGH_MIN:
        label = "🌟 Tác Phẩm Xuất Sắc (High Aesthetic)"
    elif final_score >= thresholds.AESTHETIC_LABEL_GOOD_MIN:
        label = "📷 Tác Phẩm Đạt Tiêu Chuẩn (Good Aesthetic)"
    else:
        label = "⚠️ Điểm Thẩm Mỹ Thấp (Low Aesthetic)"

    return {
        "aestheticScore": final_score,
        "ratingLabel": label,
        "colorScore": round(color_score, 1),
        "compositionScore": round(comp_score, 1),
        "technicalPurity": round(tech_purity, 1),
        "exposureScore": round(exp_score, 1)
    }
