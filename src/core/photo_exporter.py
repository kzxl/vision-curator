"""
src/core/photo_exporter.py - Đồng bộ cặp RAW+JPG, xuất thư mục ImageSelected theo Bộ Lọc Tiêu Chí & Nội Dung AI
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

def export_filtered_photos(output_dir, photos_data, min_stars=4, min_tqi=65, category_filter="Tất cả", is_dry_run=False, export_mode="copy"):
    """
    Xuất ảnh theo cụm bộ lọc tùy chọn của người dùng (Sao, TQI, Thể loại AI, Copy/Move)
    """
    raw_dir = os.path.join(output_dir, "RAW")
    jpg_dir = os.path.join(output_dir, "JPG")

    if not is_dry_run:
        os.makedirs(raw_dir, exist_ok=True)
        os.makedirs(jpg_dir, exist_ok=True)

    selected_photos = []

    for photo in photos_data:
        analysis = photo.get("analysis")
        if not analysis:
            continue

        stars = analysis.get("stars", 3)
        tqi = analysis.get("tqi", 70)
        category = photo.get("category", "Tất cả")

        # 1. Kiểm tra tiêu chí sao
        if stars < min_stars:
            continue

        # 2. Kiểm tra tiêu chí TQI
        if tqi < min_tqi:
            continue

        # 3. Kiểm tra thể loại AI
        if "Hoa" in category_filter and "Hoa" not in category:
            continue
        if "Chân dung" in category_filter and "Chân dung" not in category and "Con người" not in category:
            continue
        if "Thú cưng" in category_filter and "Thú cưng" not in category and "Động vật" not in category:
            continue
        if "Tĩnh vật" in category_filter and "Tĩnh vật" not in category and "Nội thất" not in category:
            continue

        selected_photos.append(photo)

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

    for photo in selected_photos:
        transfer_pair(photo.get("pair"))

    report_path = os.path.join(output_dir, "BaoCao_BoCuc_Va_ChatLuong.md")
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    mode_str = "DI CHUYỂN FILE (MOVE)" if export_mode == "move" else "SAO CHÉP FILE (COPY)"

    report_lines = [
        "# Báo Cáo Phân Tích & Xuất Ảnh Theo Bộ Lọc Tùy Chọn Nhiếp Ảnh Gia",
        "",
        f"**Thời gian xuất dữ liệu**: {now_str}",
        f"**Chế độ xuất file**: `{mode_str}`",
        f"**Bộ lọc chọn lọc**: Điểm TQI >= {min_tqi} | Đánh giá >= {min_stars} Sao | Thể loại: `{category_filter}`",
        f"**Tổng số tác phẩm tuyển chọn được xuất**: {len(selected_photos)} bức ảnh",
        f"**Thư mục lưu trữ**: `{output_dir}`",
        "",
        "---",
        "",
        "## 1. Danh Sách Ảnh Được Chọn Xuất & Chỉ Số Kỹ Thuật TQI",
        "",
        "| STT | Tên Tập Tin | TQI (0-100) | Độ Nét Focal | Xóa Phông Bokeh | Nhiễu ISO | EXIF (Khẩu / Tốc / ISO) | Đánh Giá |",
        "|:---:|:---|:---:|:---:|:---|:---|:---:|:---:|"
    ]

    for idx, photo in enumerate(selected_photos):
        p = photo.get("analysis", {})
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
        "## 2. Quy Trình Bảo Toàn Dữ Liệu",
        f"- Toàn bộ ảnh chọn lọc đã được xử lý bằng chế độ **{mode_str}** nguyên vẹn cặp RAW gốc (`.CR2`) và xem trước (`.JPG`) vào thư mục `ImageSelected/`.",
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

def export_organized_photos(output_dir, results, is_dry_run=False, export_mode="copy"):
    best_shots = results.get("bestShots", [])
    photos_data = [{"analysis": p, "pair": p.get("pair")} for p in best_shots]
    return export_filtered_photos(output_dir, photos_data, min_stars=4, min_tqi=65, is_dry_run=is_dry_run, export_mode=export_mode)
