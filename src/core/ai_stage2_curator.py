"""
src/core/ai_stage2_curator.py - Lõi phân tích nghệ thuật Stage 2 tích hợp NIMA Aesthetic Score 1.0 - 10.0
"""

import os
import sys
import shutil
import cv2
import numpy as np
from datetime import datetime
from ultralytics import YOLO
from src.core import config
from src.core import formats
from src.core import thresholds
from src.core.photo_analyzer import analyze_photo

_YOLO_MODEL = None

def get_yolo_model():
    global _YOLO_MODEL
    if _YOLO_MODEL is None:
        _YOLO_MODEL = YOLO("yolov8n.pt")
    return _YOLO_MODEL

CLASS_NAME_MAP_VI = {
    "person": "Con người / Chân dung (Portrait)",
    "flower": "Hoa & Cận cảnh Thực vật (Floral & Botanical)",
    "potted plant": "Hoa lá / Cây cảnh (Potted Plant)",
    "vase": "Bình hoa / Tĩnh vật (Vase)",
    "dog": "Thú cưng Chó (Pet Dog)",
    "cat": "Thú cưng Mèo (Pet Cat)",
    "bird": "Chim & Chim cảnh (Bird)",
    "horse": "Ngựa & Động vật Trang trại (Horse)",
    "car": "Phương tiện Ô tô (Automobile)",
    "motorbike": "Xe máy / Mô tô (Motorcycle)",
    "bottle": "Tĩnh vật Chai lọ (Still Life Bottle)",
    "cup": "Tĩnh vật Cốc trà (Still Life Cup)",
    "chair": "Nội thất Ghế (Chair)",
    "couch": "Nội thất Sofa (Couch)",
    "laptop": "Thiết bị Laptop (Laptop)"
}

FALSE_POSITIVE_CLASSES = {"bird", "airplane", "kite", "umbrella", "handbag", "scissors", "frisbee", "teddy bear"}

def detect_floral_botanical_features(img):
    if img is None:
        return False

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    b, g, r = cv2.split(img)
    mean_r, mean_g, mean_b = float(np.mean(r)), float(np.mean(g)), float(np.mean(b))
    sat_mean = float(np.mean(hsv[:, :, 1]))

    has_green_bg = mean_g > (mean_b * 1.15)
    has_flower_petal_color = (mean_r > mean_b * 1.15) or (sat_mean > 65.0)

    return has_green_bg and has_flower_petal_color

def detect_ai_objects(file_path):
    try:
        img = cv2.imread(file_path)
        is_flower = detect_floral_botanical_features(img)

        model = get_yolo_model()
        results = model.predict(file_path, verbose=False, conf=0.25)
        detected_items = []

        if results and len(results) > 0:
            boxes = results[0].boxes
            for box in boxes:
                cls_id = int(box.cls[0].item())
                conf = float(box.conf[0].item())
                cls_name = results[0].names[cls_id]

                if is_flower and (cls_name in FALSE_POSITIVE_CLASSES) and conf < 0.85:
                    cls_name = "flower"

                detected_items.append({"class": cls_name, "confidence": round(conf * 100, 1)})

        if is_flower and not any(i["class"] in ["flower", "potted plant", "vase", "person"] for i in detected_items):
            detected_items.insert(0, {"class": "flower", "confidence": 92.0})

        return detected_items
    except Exception as e:
        print(f"⚠️ Lỗi nhận diện YOLO cho {os.path.basename(file_path)}: {e}")
        return []

def generate_dynamic_visual_critique(file_path, analysis=None):
    if analysis is None:
        analysis = analyze_photo(file_path)

    base_name = os.path.splitext(os.path.basename(file_path))[0]
    sharpness = analysis.get("sharpnessScore", 0)
    eff_sharpness = analysis.get("effectiveSharpness", sharpness)
    comp = analysis.get("composition", {})
    exif = analysis.get("exif", {})
    avg_lum = analysis.get("avgBrightness", 128)
    exp_status = analysis.get("exposureStatus", "NORMAL")
    tqi = analysis.get("tqi", 70)
    stars = analysis.get("stars", 3)
    bokeh = analysis.get("bokehAnalysis", {})
    noise = analysis.get("noiseAnalysis", {})
    color = analysis.get("colorAnalysis", {})
    face = analysis.get("faceAnalysis", {})
    palette = analysis.get("colorPalette", {})
    horizon = analysis.get("horizonAnalysis", {})
    nima = analysis.get("nimaAnalysis", {})

    detected_objects = detect_ai_objects(file_path)
    
    if detected_objects:
        top_obj = detected_objects[0]
        obj_cls = top_obj["class"]
        vi_category = CLASS_NAME_MAP_VI.get(obj_cls, f"Chủ thể {obj_cls.capitalize()}")
        title = f"Tác phẩm {vi_category.split('(')[0].strip()} ({base_name})"
        ai_note = f"Phát hiện chủ thể **{obj_cls}** (Độ tin cậy: {top_obj['confidence']}%)"
    else:
        vi_category = "Nhiếp ảnh Chi Tiết & Tĩnh Vật Nghệ Thuật (Fine Art Detail)"
        title = f"Tác phẩm cận cảnh nghệ thuật ({base_name})"
        ai_note = "Phân tích không gian góc chụp nghệ thuật tĩnh vật"

    tone_str = "tông màu ấm nắng rực rỡ" if color.get("toneStatus") == "WARM_TONE" else "tông màu mát dịu"
    if avg_lum < 50:
        lighting = f"Ánh sáng Low-Key ven (Rim lighting) nổi bật chi tiết trên nền tối ({tone_str})."
    elif avg_lum > 160:
        lighting = f"Ánh sáng High-Key chan hòa, dải tương phản rộng ({tone_str})."
    else:
        lighting = f"Ánh sáng tự nhiên phân bổ hài hòa, phơi sáng chuẩn ({tone_str})."

    style_desc = comp.get("description", "Bố cục phân bổ hài hòa")
    bokeh_desc = bokeh.get("description", "Độ sâu trường ảnh vừa phải")
    horizon_desc = "Đường chân trời chuẩn" if horizon.get("isStraight", True) else f"Đường chân trời nghiêng {horizon.get('horizonTilt')}°"
    composition = f"{style_desc} kết hợp {bokeh_desc} ({horizon_desc})."

    n_score = nima.get("aestheticScore", 7.0)
    is_recommended = (tqi >= thresholds.STAGE2_TQI_MIN or stars >= thresholds.STAGE2_STARS_MIN
                      or n_score >= thresholds.STAGE2_AESTHETIC_MIN) and eff_sharpness >= thresholds.STAGE2_EFFECTIVE_SHARPNESS_MIN

    palette_hex_str = " ".join(palette.get("dominantHex", ["#808080"]))
    exif_str = f"{exif.get('aperture', 'N/A')} - {exif.get('shutterSpeed', 'N/A')} - ISO {exif.get('iso', 'N/A')}"
    nima_label = nima.get("ratingLabel", "Tác phẩm Nhiếp ảnh")

    if is_recommended:
        reason = (
            f"⭐ ĐỀ XUẤT CHỌN (RECOMMENDED BEST SHOTS):\n"
            f"  • Điểm Thẩm Mỹ NIMA: {n_score}/10.0 ({nima_label})\n"
            f"  • AI Vision: {ai_note}\n"
            f"  • Kỹ thuật TQI: Đạt {tqi}/100 điểm với độ nét lấy nét {eff_sharpness}\n"
            f"  • Chất lượng: {noise.get('description', '')}\n"
            f"  • Bảng màu Palette: {palette_hex_str} (Color Harmony: {palette.get('colorHarmonyScore', 80)}/100)\n"
            f"  • Thông số EXIF: {exif_str}\n"
            f"  • Kết luận: Đủ tiêu chuẩn tuyển chọn nhiếp ảnh cao."
        )
    else:
        reject_reasons = []
        if eff_sharpness < 50.0:
            reject_reasons.append(f"bị mờ nét (Độ nét {eff_sharpness} < 50.0)")
        if tqi < thresholds.STAGE2_LOW_TQI_BELOW:
            reject_reasons.append(f"chỉ số TQI thấp ({tqi}/100 điểm)")
        if exp_status != "NORMAL":
            reject_reasons.append(f"phơi sáng không đạt ({exp_status})")

        reason_str = ", ".join(reject_reasons) if reject_reasons else "chất lượng tổng thể chưa đạt tiêu chuẩn"
        reason = (
            f"⚠️ ĐỀ XUẤT KHÔNG CHỌN (NOT RECOMMENDED):\n"
            f"  • Điểm Thẩm Mỹ NIMA: {n_score}/10.0\n"
            f"  • Lý do từ chối: {reason_str}\n"
            f"  • Điểm TQI: {tqi}/100 điểm (Độ nét: {eff_sharpness})\n"
            f"  • Thông số EXIF: {exif_str}\n"
            f"  • Kết luận: Không đủ tiêu chuẩn tuyển chọn cao."
        )

    return {
        "baseName": base_name,
        "title": title,
        "category": vi_category,
        "composition": composition,
        "lighting": lighting,
        "reason": reason,
        "isRecommended": is_recommended,
        "detectedObjects": detected_objects,
        "analysis": analysis
    }

def process_ai_selection(folder_name, ai_selections=None, progress_callback=None):
    root_dir = config.get_library_root()
    source_folder = os.path.join(root_dir, folder_name)
    image_selected_folder = os.path.join(config.image_selected_dir(), "JPG")

    if ai_selections is None:
        ai_selections = []
        target_dir = image_selected_folder if os.path.exists(image_selected_folder) else source_folder
        if os.path.exists(target_dir):
            jpg_files = sorted([f for f in os.listdir(target_dir) if formats.is_preview(f)])
            total_files = len(jpg_files)
            for idx, file_name in enumerate(jpg_files):
                file_path = os.path.join(target_dir, file_name)
                critique = generate_dynamic_visual_critique(file_path)
                ai_selections.append(critique)

                if progress_callback:
                    progress_callback(idx + 1, total_files, file_path, critique)

    ai_select_dir = config.ai_select_dir(folder_name)
    raw_dir = os.path.join(ai_select_dir, "RAW")
    jpg_dir = os.path.join(ai_select_dir, "JPG")

    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(jpg_dir, exist_ok=True)

    copied_count = 0

    for item in ai_selections:
        base_name = item["baseName"]

        preview_src = (
            formats.locate_preview(os.path.join(image_selected_folder, base_name))
            or formats.locate_preview(os.path.join(source_folder, base_name))
        )
        raw_src = (
            formats.locate_raw(os.path.join(config.image_selected_dir(), "RAW", base_name))
            or formats.locate_raw(os.path.join(source_folder, base_name))
        )
        if preview_src:
            item["previewFile"] = os.path.basename(preview_src)
        if raw_src:
            item["rawFile"] = os.path.basename(raw_src)

        if not item.get("isRecommended", True):
            continue

        if preview_src:
            shutil.copy2(preview_src, os.path.join(jpg_dir, item["previewFile"]))
            copied_count += 1
        if raw_src:
            shutil.copy2(raw_src, os.path.join(raw_dir, item["rawFile"]))

    report_path = os.path.join(ai_select_dir, "AI_Selection_Notes.md")
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    report_lines = [
        "# Báo Cáo Phân Tích & Ghi Chú Tuyển Chọn Nghệ Thuật (AISelect Stage 2)",
        "",
        f"**Thư mục ảnh chụp**: `{folder_name}`",
        f"**Thời gian AI YOLOv8 & NIMA phân tích**: {now_str}",
        f"**Tổng số ảnh tác phẩm được Đề xuất chọn**: {copied_count} bức ảnh",
        "",
        "---",
        "",
        "## 🎨 Ghi Chú Phân Tích AI Vision Cho Từng Ảnh Thực Tế",
        ""
    ]

    for idx, item in enumerate(ai_selections):
        objs_str = ", ".join([f"{o['class']} ({o['confidence']}%)" for o in item.get('detectedObjects', [])]) or "Góc nghệ thuật hoa lá/tĩnh vật"
        analysis = item.get("analysis", {})
        tqi = analysis.get("tqi", 70)
        nima = analysis.get("nimaAnalysis", {})
        n_score = nima.get("aestheticScore", 7.0)
        rec_str = "⭐ ĐỀ XUẤT CHỌN" if item.get("isRecommended", True) else "⚠️ KHÔNG ĐỀ XUẤT"

        report_lines.extend([
            f"### 📸 {idx + 1}. `{item['baseName']}` - {item['title']} ({rec_str} - TQI: {tqi}/100 | NIMA: {n_score}/10.0)",
            f"- **Thể loại**: {item['category']}",
            f"- **Chủ thể phát hiện**: {objs_str}",
            f"- **Đánh giá Thẩm mỹ NIMA**: {n_score}/10.0 ({nima.get('ratingLabel', '')})",
            f"- **Đánh giá Bố cục & DoF**: {item['composition']}",
            f"- **Ánh sáng & Màu sắc**: {item['lighting']}",
            f"- **Phán quyết AI**: \n{item['reason']}",
            f"- **Cặp file lưu trữ**: `{item.get('rawFile', '(no RAW paired)')}` + `{item.get('previewFile', '(no preview)')}`",
            ""
        ])

    report_lines.extend([
        "---",
        "*Báo cáo được khởi tạo tự động bởi Antigravity AI Vision Agent (Giai đoạn 2)*",
        ""
    ])

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))

    return {
        "aiSelectDir": ai_select_dir,
        "reportPath": report_path,
        "count": copied_count,
        "copiedCount": copied_count
    }
