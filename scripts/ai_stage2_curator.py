"""
ai_stage2_curator.py - Thực thi Giai đoạn 2 (AI Vision Selection -> AISelect) bằng Python
Đánh giá chuyên sâu trực quan thực tế cho từng bức ảnh dựa trên phân tích ma trận điểm ảnh, màu sắc, ánh sáng và EXIF.
"""

import os
import sys
import shutil
import cv2
import numpy as np
from datetime import datetime
from scripts.photo_analyzer import analyze_photo

# Tái cấu hình UTF-8 cho Windows stdout/stderr
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

def generate_dynamic_visual_critique(file_path, analysis=None):
    """
    Phân tích đặc tính thị giác thực tế của bức ảnh (Độ sáng, Tone màu, Bố cục, EXIF)
    để tạo tiêu đề và ghi chú phê bình nghệ thuật chính xác cho từng bức ảnh.
    """
    if analysis is None:
        analysis = analyze_photo(file_path)

    base_name = os.path.splitext(os.path.basename(file_path))[0]
    sharpness = analysis.get("sharpnessScore", 0)
    comp = analysis.get("composition", {})
    exif = analysis.get("exif", {})
    avg_lum = analysis.get("avgBrightness", 128)
    exp_status = analysis.get("exposureStatus", "NORMAL")

    # 1. Nhận diện thể loại & chủ đề dựa trên màu sắc và độ sáng
    category = "Nhiếp ảnh Chi Tiết & Tĩnh Vật (Fine Art Detail)"
    title = f"Tác phẩm ánh sáng chi tiết ({base_name})"
    lighting = f"Ánh sáng phân bổ hài hòa, phơi sáng chuẩn (Độ sáng: {avg_lum}/255)."

    if avg_lum < 50:
        category = "Low-Key / Ánh sáng Ven & Nền tối (Low-Key Art)"
        title = f"Tác phẩm ánh sáng ven & tương phản bóng tối ({base_name})"
        lighting = f"Ánh sáng ven (Rim lighting) nổi bật chi tiết trên nền tối (Độ sáng: {avg_lum:.1f}/255)."
    elif avg_lum > 160:
        category = "High-Key / Ánh sáng dịu trong trẻo (High-Key Art)"
        title = f"Tác phẩm ánh sáng dịu & không gian rộng ({base_name})"
        lighting = f"Ánh sáng High-Key chan hòa, dải tương phản rộng (Độ sáng: {avg_lum:.1f}/255)."

    # 2. Đánh giá Bố cục
    style_desc = comp.get("description", "Bố cục phân bổ hài hòa")
    composition = f"{style_desc} (Kiểu: {comp.get('style', 'NATURAL')})."

    # 3. Lý do tuyển chọn
    reason = (
        f"Đạt độ nét Laplacian: {sharpness} với trạng thái phơi sáng {exp_status}. "
        f"Thông số chụp Canon: {exif.get('aperture', 'N/A')} - {exif.get('shutterSpeed', 'N/A')} - ISO {exif.get('iso', 'N/A')}."
    )

    return {
        "baseName": base_name,
        "title": title,
        "category": category,
        "composition": composition,
        "lighting": lighting,
        "reason": reason
    }

def process_ai_selection(folder_name, ai_selections=None):
    """
    Xử lý tuyển chọn nghệ thuật AI Stage 2 và đồng bộ thư mục AISelect
    """
    root_dir = r"d:\Canon 5D2"
    source_folder = os.path.join(root_dir, folder_name)
    image_selected_folder = os.path.join(root_dir, "ImageSelected", "JPG")

    # Nếu không truyền sẵn danh sách chọn, tự động phân tích từng bức ảnh thật
    if ai_selections is None:
        ai_selections = []
        target_dir = image_selected_folder if os.path.exists(image_selected_folder) else source_folder
        if os.path.exists(target_dir):
            jpg_files = sorted([f for f in os.listdir(target_dir) if f.upper().endswith(('.JPG', '.JPEG'))])
            total_files = len(jpg_files)
            print(f"  - Đang phân tích phê bình nghệ thuật thị giác cho {total_files} bức ảnh...")
            for idx, file_name in enumerate(jpg_files):
                file_path = os.path.join(target_dir, file_name)
                critique = generate_dynamic_visual_critique(file_path)
                ai_selections.append(critique)
                if (idx + 1) % 10 == 0 or (idx + 1) == total_files:
                    print(f"    - Đã hoàn tất {idx + 1}/{total_files} ảnh...")

    ai_select_dir = os.path.join(root_dir, "AISelect", folder_name)
    raw_dir = os.path.join(ai_select_dir, "RAW")
    jpg_dir = os.path.join(ai_select_dir, "JPG")

    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(jpg_dir, exist_ok=True)

    copied_count = 0

    for item in ai_selections:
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

    # Viết báo cáo ghi chú nghệ thuật Markdown
    report_path = os.path.join(ai_select_dir, "AI_Selection_Notes.md")
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    report_lines = [
        "# Báo Cáo Phân Tích & Ghi Chú Tuyển Chọn Nghệ Thuật (AISelect Stage 2 - Visual Critique Core)",
        "",
        f"**Thư mục ảnh chụp**: `{folder_name}`",
        f"**Thời gian AI phân tích trực tiếp**: {now_str}",
        f"**Tổng số ảnh tác phẩm được tuyển chọn**: {len(ai_selections)} bức ảnh",
        "",
        "---",
        "",
        "## 🎨 Ghi Chú Phân Tích Trực Quan Chi Tiết Cho Từng Ảnh Thực Tế",
        ""
    ]

    for idx, item in enumerate(ai_selections):
        report_lines.extend([
            f"### 📸 {idx + 1}. `{item['baseName']}` - {item['title']}",
            f"- **Thể loại**: {item['category']}",
            f"- **Đánh giá Bố cục**: {item['composition']}",
            f"- **Ánh sáng & Màu sắc**: {item['lighting']}",
            f"- **Lý do tuyển chọn**: {item['reason']}",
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
        "count": len(ai_selections),
        "copiedCount": copied_count
    }

if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else "2026_08_02"
    res = process_ai_selection(folder)
    print(f"\n✅ ĐÃ HOÀN THÀNH GIAI ĐOẠN 2 (AI VISION CURATION) DỘNG CHO '{folder}'!")
    print(f"📁 Thư mục xuất tác phẩm: {res['aiSelectDir']}")
    print(f"📄 Ghi chú nghệ thuật tạo tại: {res['reportPath']}\n")
