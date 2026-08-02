"""
src/core/photo_exporter.py - Đồng bộ cặp RAW+JPG, xuất thư mục ImageSelected & Báo Cáo Phân Tích Chuyên Sâu Đa Tiêu Chí.
Hỗ trợ cả 2 chế độ: Copy (Sao chép) hoặc Move (Di chuyển file).
"""

import os
import shutil
from datetime import datetime

def scan_photo_pairs(dir_path):
    """Quét các cặp ảnh CR2 + JPG trong thư mục chỉ định"""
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

    return [p for p in pairs_map.values() if p["jpgPath"] is not None]

def export_organized_photos(output_dir, results, is_dry_run=False, export_mode="copy"):
    """
    Xuất các ảnh đạt tiêu chuẩn vào thư mục ImageSelected & tạo báo cáo Markdown
    Tham số export_mode: 'copy' (mặc định sao chép) hoặc 'move' (di chuyển hẳn file sang thư mục chọn)
    """
    raw_dir = os.path.join(output_dir, "RAW")
    jpg_dir = os.path.join(output_dir, "JPG")

    if not is_dry_run:
        os.makedirs(raw_dir, exist_ok=True)
        os.makedirs(jpg_dir, exist_ok=True)

    copied_files = []

    def transfer_pair(pair):
        if not pair:
            return
        if pair.get("jpgPath") and os.path.exists(pair["jpgPath"]):
            dest_jpg = os.path.join(jpg_dir, os.path.basename(pair["jpgPath"]))
            if not is_dry_run:
                if export_mode == "move":
                    shutil.move(pair["jpgPath"], dest_jpg)
                else:
                    shutil.copy2(pair["jpgPath"], dest_jpg)

        if pair.get("cr2Path") and os.path.exists(pair["cr2Path"]):
            dest_cr2 = os.path.join(raw_dir, os.path.basename(pair["cr2Path"]))
            if not is_dry_run:
                if export_mode == "move":
                    shutil.move(pair["cr2Path"], dest_cr2)
                else:
                    shutil.copy2(pair["cr2Path"], dest_cr2)

        copied_files.append(pair["baseName"])

    best_shots = results.get("bestShots", [])
    selected_photos = [p for p in best_shots if p.get("stars", 0) >= 4 or p.get("tqi", 0) >= 65]

    if not selected_photos and best_shots:
        selected_photos = [p for p in best_shots if p.get("isQualityPass", False)]

    for photo in selected_photos:
        transfer_pair(photo.get("pair"))

    report_path = os.path.join(output_dir, "BaoCao_BoCuc_Va_ChatLuong.md")
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    mode_str = "SỬ DỤNG CHẾ ĐỘ DI CHUYỂN FILE (MOVE)" if export_mode == "move" else "SỬ DỤNG CHẾ ĐỘ SAO CHÉP (COPY)"

    report_lines = [
        "# Báo Cáo Phân Tích Kỹ Thuật Đa Tiêu Chí Chuyên Sâu (ImageSelected - Deep Engine)",
        "",
        f"**Thời gian phân tích**: {now_str}",
        f"**Chế độ xuất file**: `{mode_str}`",
        f"**Tổng số ảnh được chọn lọc**: {len(selected_photos)} bức ảnh",
        f"**Thư mục lưu trữ**: `{output_dir}`",
        "",
        "---",
        "",
        "## 1. Danh Sách Ảnh Được Chọn & Chỉ Số Chất Lượng Kỹ Thuật TQI (0-100)",
        "",
        "| STT | Tên Tập Tin | TQI (0-100) | Độ Nét Focal | Xóa Phông Bokeh | Nhiễu ISO | EXIF (Khẩu / Tốc / ISO) | Đánh Giá |",
        "|:---:|:---|:---:|:---:|:---|:---|:---:|:---:|"
    ]

    for idx, p in enumerate(selected_photos):
        stars_str = "★" * p.get("stars", 3)
        exif = p.get("exif", {})
        exif_str = f"{exif.get('aperture', 'N/A')} | {exif.get('shutterSpeed', 'N/A')} | ISO {exif.get('iso', 'N/A')}"
        eff_sharp = p.get('effectiveSharpness', p.get('sharpnessScore'))
        bokeh = p.get("bokehAnalysis", {}).get("dofStyle", "N/A")
        noise = p.get("noiseAnalysis", {}).get("noiseStatus", "N/A")
        tqi = p.get("tqi", 70)
        report_lines.append(
            f"| {idx + 1} | `{p['fileName']}` | **{tqi}/100** | **{eff_sharp}** | {bokeh} | {noise} | {exif_str} | {stars_str} |"
        )

    report_lines.extend([
        "",
        "---",
        "",
        "## 2. Phân Tích Kỹ Thuật Đa Tiêu Chí Chi Tiết Cho Từng Ảnh",
        ""
    ])

    for idx, p in enumerate(selected_photos):
        comp = p.get("composition", {})
        pair_info = p.get("pair", {})
        exif = p.get("exif", {})
        focal = p.get("focalAnalysis", {})
        noise = p.get("noiseAnalysis", {})
        bokeh = p.get("bokehAnalysis", {})
        clip = p.get("clippingAnalysis", {})
        color = p.get("colorAnalysis", {})
        tqi = p.get("tqi", 70)

        report_lines.extend([
            f"### 📸 {idx + 1}. {p['fileName']} (TQI: {tqi}/100 - {'★' * p.get('stars', 3)})",
            f"- **Chỉ số Chất Lượng Kỹ Thuật (TQI)**: **{tqi} / 100 điểm**",
            f"- **Độ sắc nét điểm lấy nét (Focal Sharpness)**: {focal.get('focalSharpness', p.get('sharpnessScore'))} (Laplacian toàn cảnh: {p['sharpnessScore']})",
            f"- **Độ xóa phông Bokeh / DoF**: {bokeh.get('description', 'N/A')}",
            f"- **Đánh giá Nhiễu ISO**: {noise.get('description', 'N/A')} (Chỉ số: {noise.get('noiseVal', 0)})",
            f"- **Clipping & Dải Tương Phản**: {clip.get('description', 'N/A')} (Dynamic Range: {clip.get('dynamicRange', 0)})",
            f"- **Sắc màu & Tông màu**: Tông màu {color.get('toneStatus', 'NEUTRAL')} | Sắc độ {color.get('satStatus', 'NORMAL')}",
            f"- **Thông số nhiếp ảnh Canon**: {exif.get('camera')} | Tiêu cự: {exif.get('focalLength')} | Khẩu độ: {exif.get('aperture')} | Tốc độ: {exif.get('shutterSpeed')} | ISO: {exif.get('iso')}",
            f"- **Kiểu bố cục**: {comp.get('style', 'N/A')} ({comp.get('description', 'N/A')})",
            f"- **Cặp file đính kèm**: Cặp ảnh `{pair_info.get('baseName', '')}.CR2` + `{pair_info.get('baseName', '')}.JPG`",
            ""
        ])

    report_lines.extend([
        "---",
        "",
        "## 3. Quy Trình Bảo Toàn Dữ Liệu",
        f"- Toàn bộ ảnh chọn lọc đã được xử lý bằng chế độ **{export_mode.upper()}** nguyên vẹn cặp RAW gốc (`.CR2`) và xem trước (`.JPG`) vào thư mục `ImageSelected/`.",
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
