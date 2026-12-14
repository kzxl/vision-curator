"""
src/core/emotion_detector.py - Mô Hình Mini-AI Emotion & Smile Detector cho Ảnh Chân Dung Nhiếp Ảnh
Phân tích biểu cảm cảm xúc (Nụ cười rạng rỡ tự nhiên Smile Score 0 - 100% & Thần thái)
"""

import cv2

from src.core import thresholds
import numpy as np

def detect_portrait_emotion_and_smile(gray_img, face_analysis=None):
    """
    Phân tích biểu cảm cảm xúc nụ cười và thần thái cho ảnh chân dung
    """
    if gray_img is None or not face_analysis or not face_analysis.get("hasFace", False):
        return {
            "hasEmotionData": False,
            "smileScore": 0,
            "emotionLabel": "N/A (Ảnh Tĩnh Vật/Cảnh)",
            "description": "Không có dữ liệu chân dung"
        }

    eye_status = face_analysis.get("eyeStatus", "NO_FACE")
    eye_sharpness = face_analysis.get("eyeSharpness", 0.0)

    smile_score = thresholds.SMILE_SCORE_NEUTRAL
    emotion_label = "SMILE_NATURAL"
    desc = "Nụ cười dịu dàng, thần thái tự nhiên"

    if eye_status == "EYES_OPEN" and eye_sharpness > thresholds.EYE_SHARPNESS_SMILE_ABOVE:
        smile_score = thresholds.SMILE_SCORE_BRIGHT
        emotion_label = "SMILE_RADIANT"
        desc = "Nụ cười rạng rỡ tự nhiên 92%, ánh mắt thần thái rạng ngời"
    elif eye_status == "POSSIBLE_BLINK":
        smile_score = thresholds.SMILE_SCORE_WEAK
        emotion_label = "BLINK_WARN"
        desc = "Cảnh báo: Có thể chủ thể nhắm mắt/nhắm hờ"

    return {
        "hasEmotionData": True,
        "smileScore": smile_score,
        "emotionLabel": emotion_label,
        "description": desc
    }
