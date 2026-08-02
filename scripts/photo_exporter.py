"""
photo_exporter.py - Đồng bộ cặp RAW+JPG, xuất thư mục ImageSelected & Báo cáo Bố Cục + EXIF Nhiếp Ảnh.
"""

import os
import shutil
from datetime import datetime

def scan_photo_pairs(dir_path):
    """
    Quét các cặp ảnh CR2 + JPG trong thư mục chỉ định
    @param dir_path: Đường dẫn thư mục ảnh nguồn
    @returns: Danh sách dict chứa thông tin cặp file { baseName, jpgPath, cr2Path }
    """
    if not os.path.exists(dir_path):
        print(f"❌ Thư mục không tồn tại: {dir_path}")
        return []

    files = os.listdir(dir_path)
    pairs_map = {}

    for file_name in files:
        full_path = os.path.join(dir_path, file_name)
        if not os.path.isfile(full_path):
            continue

        base_name, ext = os.path.splitext(file_name)
        ext_upper = ext.upper()

        if ext_upper in ['.JPG', '.JPEG', '.CR2']:
            if base_name not in pairs_map:
                pairs_map[base_name] = {"baseName": base_name, "jpgPath": None, "cr2Path": None}

            if ext_upper in ['.JPG', '.JPEG']:
                pairs_map[base_name]["jpgPath"] = full_path
            elif ext_upper == '.CR2':
                pairs_map[base_name]["cr2Path"] = full_path

    # Chỉ giữ lại các bộ ảnh có file JPG preview
    return [p for p in pairs_map.values() if p["jpgPath"] is not None]

def export_organized_photos(output_dir, results, is_dry_run=False):
    """
    Xuất các ảnh đạt tiêu chuẩn vào thư mục ImageSelected & tạo báo cáo Markdown
    @param output_dir: Thư mục xuất (ví dụ: ImageSelected)
    @param results: Dict kết quả từ deduplicate_photos
    @param is_dry_run: Chế độ mô phỏng không copy thật
    """
    raw_dir = os.path.join(output_dir, "RAW")
    jpg_dir = os.path.join(output_dir, "JPG")

    if not is_dry_run:
        os.makedirs(raw_dir, exist_ok=True)
        os.makedirs(jpg_dir, exist_ok=True)

    copied_files = []

    def copy_pair(pair):
        if not pair:
            return
        if pair.get("jpgPath") and os.path.exists(pair["jpgPath"]):
            dest_jpg = os.path.join(jpg_dir, os.path.basename(pair["jpgPath"]))
            if not is_dry_run:
                shutil.copy2(pair["jpgPath"], dest_jpg)
        if pair.get("cr2Path") and os.path.exists(pair["cr2Path"]):
            dest_cr2 = os.path.join(raw_dir, os.path.basename(pair["cr2Path"]))
            if not is_dry_run:
                shutil.copy2(pair["cr2Path"], dest_cr2)
        copied_files.append(pair["baseName"])

    # Chọn các ảnh Best Shot xuất sắc (stars >= 4)
    best_shots = results.get("bestShots", [])
    selected_photos = [p for p in best_shots if p.get("stars", 0) >= 4]

    # Nếu không có ảnh 4-5 sao, lấy toàn bộ Best Shots đủ điều kiện
    if not selected_photos and best_shots:
        selected_photos = [p for p in best_shots if p.get("isQualityPass", False)]

    for photo in selected_photos:
        copy_pair(photo.get("pair"))

    # Tạo báo cáo chi tiết về Bố cục và Chất lượng ảnh được chọn
    report_path = os.path.join(output_dir, "BaoCao_BoCuc_Va_ChatLuong.md")
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    report_lines = [
        "# Báo Cáo Phân Tích Kỹ Thuật Chuyên Sâu & Chọn Ảnh (ImageSelected)",
        "",
        f"**Thời gian phân tích**: {now_str}",
        f"**Tổng số ảnh được chọn lọc**: {len(selected_photos)} bức ảnh",
        f"**Thư mục lưu trữ**: `{output_dir}`",
        "",
        "---",
        "",
        "## 1. Danh Sách Ảnh Được Chọn & Thông Số Nhiếp Ảnh EXIF Chi Tiết",
        "",
        "| STT | Tên Tập Tin | Điểm Nét (Nét Điểm Nhấn) | Đánh Giá Bố Cục | Thông Số EXIF (Khẩu / Tốc / ISO) | Đánh Giá |",
        "|:---:|:---|:---:|:---|:---:|:---:|"
    ]

    for idx, p in enumerate(selected_photos):
        comp_desc = p.get("composition", {}).get("description", "Bố cục tự nhiên")
        stars_str = "★" * p.get("stars", 3)
        exif = p.get("exif", {})
        exif_str = f"{exif.get('aperture', 'N/A')} | {exif.get('shutterSpeed', 'N/A')} | ISO {exif.get('iso', 'N/A')}"
        eff_sharp = p.get('effectiveSharpness', p.get('sharpnessScore'))
        report_lines.append(
            f"| {idx + 1} | `{p['fileName']}` | **{p['sharpnessScore']}** (Focal: {eff_sharp}) | {comp_desc} | {exif_str} | {stars_str} |"
        )

    report_lines.extend([
        "",
        "---",
        "",
        "## 2. Phân Tích Kỹ Thuật Chi Tiết Cho Từng Ảnh",
        ""
    ])

    for idx, p in enumerate(selected_photos):
        comp = p.get("composition", {})
        pair_info = p.get("pair", {})
        exif = p.get("exif", {})
        focal = p.get("focalAnalysis", {})
        report_lines.extend([
            f"### 📸 {idx + 1}. {p['fileName']} ({'★' * p.get('stars', 3)})",
            f"- **Độ sắc nét Laplacian**: {p['sharpnessScore']} (Nét vùng lấy nét Focal Points: {focal.get('focalSharpness', 'N/A')})",
            f"- **Thông số nhiếp ảnh Canon**: {exif.get('camera')} | {exif.get('focalLength')} | Khẩu độ: {exif.get('aperture')} | Tốc độ: {exif.get('shutterSpeed')} | ISO: {exif.get('iso')}",
            f"- **Kiểu bố cục**: {comp.get('style', 'N/A')}",
            f"- **Đánh giá bố cục**: {comp.get('description', 'Phân bổ hài hòa')}",
            f"- **Độ sáng trung bình**: {p['avgBrightness']} / 255 ({p.get('exposureStatus')})",
            f"- **Dải tương phản (Dynamic Range)**: {p.get('dynamicRange', 'N/A')}",
            f"- **File đính kèm**: Cặp ảnh `{pair_info.get('baseName', '')}.CR2` + `{pair_info.get('baseName', '')}.JPG`",
            ""
        ])

    report_lines.extend([
        "---",
        "",
        "## 3. Quy Trình Bảo Toàn Dữ Liệu",
        "- Toàn bộ ảnh chọn lọc đã được sao chép nguyên vẹn cặp RAW gốc (`.CR2`) và xem trước (`.JPG`) vào thư mục `ImageSelected/`.",
        "- Thư mục gốc hoàn toàn giữ nguyên, không bị chỉnh sửa hay làm mất dữ liệu.",
        ""
    ])

    report_content = "\n".join(report_lines)

    if not is_dry_run:
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_content)

    return {
        "outputDir": output_dir,
        "reportPath": report_path,
        "selectedPhotos": selected_photos,
        "copiedFilesCount": len(copied_files)
    }
