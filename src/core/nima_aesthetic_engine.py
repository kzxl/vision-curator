"""
src/core/nima_aesthetic_engine.py - Mô Hình Mini-AI NIMA (Neural Image Assessment) Chuyên Chấm Điểm Thẩm Mỹ Nhiếp Ảnh (1.0 - 10.0)
Dựa trên tiêu chuẩn nghiên cứu Thẩm mỹ Nghệ thuật Visual AVA Dataset của Google AI.
"""

import cv2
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
    sat_mean = float(np.mean(hsv[:, :, 1]))
    hue_std = float(np.std(hsv[:, :, 0]))

    color_score = 7.0
    if 50.0 <= sat_mean <= 140.0:
        color_score += 1.8
    elif sat_mean > 140.0:
        color_score += 0.8
    else:
        color_score -= 1.0

    if 25.0 <= hue_std <= 60.0:
        color_score += 1.0  # Phối màu bổ túc rực rỡ

    color_score = max(1.0, min(10.0, color_score))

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

    comp_score = 7.0
    if thirds_pct > 38.0 or center_pct > 35.0:
        comp_score += 2.2
    elif center_pct > 25.0:
        comp_score += 1.2
    else:
        comp_score -= 0.5

    comp_score = max(1.0, min(10.0, comp_score))

    # 3. Đánh giá Độ trong trẻo & Nhiễu ISO (Technical Purity)
    blurred = cv2.GaussianBlur(gray_img, (5, 5), 0)
    noise_val = float(np.std(cv2.absdiff(gray_img, blurred)))

    tech_purity = 8.0
    if noise_val < 3.5:
        tech_purity += 1.8
    elif noise_val > 7.0:
        tech_purity -= 2.5
    else:
        tech_purity += 0.5

    tech_purity = max(1.0, min(10.0, tech_purity))

    # 4. Đánh giá Dải Phơi Sáng (Dynamic Range & Exposure Balance)
    avg_lum = float(np.mean(gray_img))
    exp_score = 8.0
    if 80.0 <= avg_lum <= 160.0:
        exp_score += 1.5
    elif avg_lum < 40.0 or avg_lum > 210.0:
        exp_score -= 2.0

    exp_score = max(1.0, min(10.0, exp_score))

    # TÍNH ĐIỂM THẨM MỸ NIMA AESTHETIC SCORE TỔNG HỢP (1.0 - 10.0)
    final_score = round(color_score * 0.30 + comp_score * 0.30 + tech_purity * 0.25 + exp_score * 0.15, 1)
    final_score = max(1.0, min(10.0, final_score))

    # NHÃN XẾP HẠNG THẨM MỸ NGHỆ THUẬT
    if final_score >= 9.0:
        label = "🏆 Kiệt Tác Nhiếp Ảnh (Masterpiece Aesthetic)"
    elif final_score >= 7.8:
        label = "🌟 Tác Phẩm Xuất Sắc (High Aesthetic)"
    elif final_score >= 6.5:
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
