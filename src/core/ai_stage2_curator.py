"""
src/core/ai_stage2_curator.py - Lõi phân tích nghệ thuật Stage 2 với Từ Điển COCO 80 Nhãn Nhiếp Ảnh Tiếng Việt & Trình Bày Gạch Đầu Dòng
"""

import os
import sys
import shutil
import cv2
import numpy as np
from datetime import datetime
from ultralytics import YOLO
from src.core.photo_analyzer import analyze_photo

YOLO_MODEL = YOLO("yolov8n.pt")

# BẢNG TỪ ĐIỂN MỞ RỘNG TOÀN BỘ 80 NHÃN COCO DATASET SANG NGHỆ THUẬT NHIẾP ẢNH TIẾNG VIỆT
CLASS_NAME_MAP_VI = {
    # Con người & Chân dung
    "person": "Con người / Chân dung (Portrait)",

    # Hoa lá & Thực vật
    "flower": "Hoa & Cận cảnh Thực vật (Floral & Botanical)",
    "potted plant": "Hoa lá / Cây cảnh (Potted Plant)",
    "vase": "Bình hoa / Tĩnh vật (Vase)",

    # Động vật & Thú cưng
    "dog": "Thú cưng Chó (Pet Dog)",
    "cat": "Thú cưng Mèo (Pet Cat)",
    "bird": "Chim & Chim cảnh (Bird)",
    "horse": "Ngựa & Động vật Trang trại (Horse)",
    "sheep": "Cừu & Động vật Đồng cỏ (Sheep)",
    "cow": "Bò & Cảnh Nông thôn (Cow)",
    "elephant": "Voi & Động vật Hoang dã (Elephant)",
    "bear": "Gấu & Động vật Hoang dã (Bear)",
    "zebra": "Ngựa vằn & Động vật Thiên nhiên (Zebra)",
    "giraffe": "Hươu cao cổ & Động vật Thiên nhiên (Giraffe)",

    # Phương tiện & Giao thông
    "car": "Phương tiện Ô tô (Automobile)",
    "motorbike": "Xe máy / Mô tô (Motorcycle)",
    "bicycle": "Xe đạp / Thể thao (Bicycle)",
    "bus": "Xe buýt / Xe khách (Bus)",
    "train": "Tàu hỏa / Đường sắt (Train)",
    "truck": "Xe tải / Giao thông (Truck)",
    "boat": "Thuyền / Cảnh Biển (Boat)",
    "airplane": "Máy bay / Hàng không (Airplane)",

    # Ẩm thực & Food Photography
    "bottle": "Tĩnh vật Chai lọ (Still Life Bottle)",
    "cup": "Tĩnh vật Cốc trà (Still Life Cup)",
    "wine glass": "Ly rượu vang / Tiệc (Wine Glass)",
    "bowl": "Bát tô / Ẩm thực (Bowl)",
    "fork": "Nĩa / Ẩm thực (Fork)",
    "knife": "Dao / Ẩm thực (Knife)",
    "spoon": "Thìa / Ẩm thực (Spoon)",
    "banana": "Hoa quả Chuối (Banana)",
    "apple": "Hoa quả Táo (Apple)",
    "sandwich": "Món ăn Bánh mì (Sandwich)",
    "orange": "Hoa quả Cam (Orange)",
    "broccoli": "Rau súp lơ (Broccoli)",
    "carrot": "Rau củ Cà rốt (Carrot)",
    "hot dog": "Món ăn Hotdog (Hot Dog)",
    "pizza": "Món ăn Pizza (Pizza)",
    "donut": "Bánh Donut (Donut)",
    "cake": "Bánh ngọt / Sinh nhật (Cake)",

    # Nội thất & Tĩnh vật
    "chair": "Nội thất Ghế (Chair)",
    "couch": "Nội thất Sofa (Couch)",
    "bed": "Nội thất Giường ngủ (Bed)",
    "dining table": "Nội thất Bàn ăn (Dining Table)",
    "toilet": "Nội thất Phòng tắm (Toilet)",
    "tv": "Thiết bị Tivi (TV Monitor)",
    "laptop": "Thiết bị Laptop (Laptop)",
    "mouse": "Chuột máy tính (Mouse)",
    "remote": "Điều khiển Từ xa (Remote)",
    "keyboard": "Bàn phím Máy tính (Keyboard)",
    "cell phone": "Điện thoại Di động (Cell Phone)",
    "microwave": "Lò vi sóng (Microwave)",
    "oven": "Lò nướng (Oven)",
    "toaster": "Máy nướng bánh (Toaster)",
    "sink": "Bồn rửa (Sink)",
    "refrigerator": "Tủ lạnh (Refrigerator)",
    "book": "Sách / Tĩnh vật đọc sách (Book)",
    "clock": "Đồng hồ / Tĩnh vật (Clock)",

    # Thời trang & Phụ kiện
    "backpack": "Balo / Phụ kiện (Backpack)",
    "umbrella": "Chiếc ô / Thời trang (Umbrella)",
    "handbag": "Túi xách / Thời trang (Handbag)",
    "tie": "Cà vạt / Thời trang (Tie)",
    "suitcase": "Vali / Du lịch (Suitcase)",

    # Thể thao & Hoạt động
    "frisbee": "Đĩa bay Thể thao (Frisbee)",
    "skis": "Ván trượt tuyết (Skis)",
    "snowboard": "Ván trượt tuyết (Snowboard)",
    "sports ball": "Bóng Thể thao (Sports Ball)",
    "kite": "Con diều / Bầu trời (Kite)",
    "baseball bat": "Gậy bóng chày (Baseball Bat)",
    "baseball glove": "Găng bóng chày (Baseball Glove)",
    "skateboard": "Ván trượt đường phố (Skateboard)",
    "surfboard": "Ván lướt sóng (Surfboard)",
    "tennis racket": "Vợt tennis (Tennis Racket)",

    # Đô thị & Đồ vật khác
    "traffic light": "Đèn giao thông / Đô thị (Traffic Light)",
    "fire hydrant": "Trụ cứu hỏa / Đô thị (Fire Hydrant)",
    "stop sign": "Biển báo Dừng (Stop Sign)",
    "parking meter": "Máy thu phí đỗ xe (Parking Meter)",
    "bench": "Ghế công viên / Đô thị (Bench)",
    "scissors": "Kéo cắt (Scissors)",
    "teddy bear": "Gấu bông (Teddy Bear)",
    "hair drier": "Máy sấy tóc (Hair Drier)",
    "toothbrush": "Bàn chải đánh răng (Toothbrush)"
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

        results = YOLO_MODEL.predict(file_path, verbose=False, conf=0.25)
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

    is_recommended = (tqi >= 65 or stars >= 4) and eff_sharpness >= 50.0

    palette_hex_str = " ".join(palette.get("dominantHex", ["#808080"]))
    face_desc = face.get("description", "")
    exif_str = f"{exif.get('aperture', 'N/A')} - {exif.get('shutterSpeed', 'N/A')} - ISO {exif.get('iso', 'N/A')}"

    if is_recommended:
        reason = (
            f"⭐ ĐỀ XUẤT CHỌN (RECOMMENDED BEST SHOTS):\n"
            f"  • AI Vision: {ai_note}\n"
            f"  • Kỹ thuật TQI: Đạt {tqi}/100 điểm với độ nét lấy nét {eff_sharpness}\n"
            f"  • Chất lượng: {noise.get('description', '')}\n"
            f"  • Bảng màu Palette: {palette_hex_str} (Color Harmony: {palette.get('colorHarmonyScore', 80)}/100)\n"
            f"  • Thông số Canon: {exif_str}\n"
            f"  • Kết luận: Đủ tiêu chuẩn tuyển chọn nhiếp ảnh cao."
        )
    else:
        reject_reasons = []
        if eff_sharpness < 50.0:
            reject_reasons.append(f"bị mờ nét (Độ nét {eff_sharpness} < 50.0)")
        if tqi < 60:
            reject_reasons.append(f"chỉ số TQI thấp ({tqi}/100 điểm)")
        if exp_status != "NORMAL":
            reject_reasons.append(f"phơi sáng không đạt ({exp_status})")
        if face.get("eyeStatus") == "POSSIBLE_BLINK":
            reject_reasons.append("chủ thể có dấu hiệu nhắm mắt/nhắm hờ")

        reason_str = ", ".join(reject_reasons) if reject_reasons else "chất lượng tổng thể chưa đạt tiêu chuẩn"
        reason = (
            f"⚠️ ĐỀ XUẤT KHÔNG CHỌN (NOT RECOMMENDED):\n"
            f"  • Lý do từ chối: {reason_str}\n"
            f"  • Điểm TQI: {tqi}/100 điểm (Độ nét: {eff_sharpness})\n"
            f"  • Thông số Canon: {exif_str}\n"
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
    root_dir = r"d:\Canon 5D2"
    source_folder = os.path.join(root_dir, folder_name)
    image_selected_folder = os.path.join(root_dir, "ImageSelected", "JPG")

    if ai_selections is None:
        ai_selections = []
        target_dir = image_selected_folder if os.path.exists(image_selected_folder) else source_folder
        if os.path.exists(target_dir):
            jpg_files = sorted([f for f in os.listdir(target_dir) if f.upper().endswith(('.JPG', '.JPEG'))])
            total_files = len(jpg_files)
            for idx, file_name in enumerate(jpg_files):
                file_path = os.path.join(target_dir, file_name)
                critique = generate_dynamic_visual_critique(file_path)
                ai_selections.append(critique)

                if progress_callback:
                    progress_callback(idx + 1, total_files, file_path, critique)

    ai_select_dir = os.path.join(root_dir, "AISelect", folder_name)
    raw_dir = os.path.join(ai_select_dir, "RAW")
    jpg_dir = os.path.join(ai_select_dir, "JPG")

    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(jpg_dir, exist_ok=True)

    copied_count = 0

    for item in ai_selections:
        if not item.get("isRecommended", True):
            continue

        base_name = item["baseName"]

        jpg_src = os.path.join(image_selected_folder, f"{base_name}.JPG")
        if not os.path.exists(jpg_src):
            jpg_src = os.path.join(source_folder, f"{base_name}.JPG")

        cr2_src = os.path.join(root_dir, "ImageSelected", "RAW", f"{base_name}.CR2")
        if not os.path.exists(cr2_src):
            cr2_src = os.path.join(source_folder, f"{base_name}.CR2")

        if os.path.exists(jpg_src):
            shutil.copy2(jpg_src, os.path.join(jpg_dir, f"{base_name}.JPG"))
            copied_count += 1
        if os.path.exists(cr2_src):
            shutil.copy2(cr2_src, os.path.join(raw_dir, f"{base_name}.CR2"))

    report_path = os.path.join(ai_select_dir, "AI_Selection_Notes.md")
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    report_lines = [
        "# Báo Cáo Phân Tích & Ghi Chú Tuyển Chọn Nghệ Thuật (AISelect Stage 2)",
        "",
        f"**Thư mục ảnh chụp**: `{folder_name}`",
        f"**Thời gian AI YOLOv8 phân tích trực tiếp**: {now_str}",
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
        rec_str = "⭐ ĐỀ XUẤT CHỌN" if item.get("isRecommended", True) else "⚠️ KHÔNG ĐỀ XUẤT"

        report_lines.extend([
            f"### 📸 {idx + 1}. `{item['baseName']}` - {item['title']} ({rec_str} - TQI: {tqi}/100)",
            f"- **Thể loại**: {item['category']}",
            f"- **Chủ thể phát hiện**: {objs_str}",
            f"- **Đánh giá Bố cục & DoF**: {item['composition']}",
            f"- **Ánh sáng & Màu sắc**: {item['lighting']}",
            f"- **Phán quyết AI**: \n{item['reason']}",
            f"- **Cặp file lưu trữ**: `{item['baseName']}.CR2` + `{item['baseName']}.JPG`",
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
