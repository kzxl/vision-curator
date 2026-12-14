"""
photo_pipeline.py - CLI Runner chính cho Pipeline lọc ảnh Stage 1 (Modular Core)

Cú pháp:
  py scripts/photo_pipeline.py --dir <Thư_mục_ảnh_gốc> [--out <Thư_mục_xuất>] [--dry-run]
"""

import sys
import os
import argparse
from itertools import count

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core import config
from src.core.photo_analyzer import analyze_photos_batch_parallel
from src.core.photo_deduplicator import deduplicate_photos
from src.core.thresholds import DUPLICATE_DISTANCE_MAX
from src.core.photo_exporter import scan_photo_pairs, export_organized_photos

def parse_arguments():
    parser = argparse.ArgumentParser(description="Stage 1: Quét nhanh & chọn ảnh kỹ thuật bằng Python OpenCV")
    parser.add_argument("--dir", type=str, default=config.default_source_dir(), help="Đường dẫn thư mục ảnh gốc")
    parser.add_argument("--out", type=str, default=None, help=f"Thư mục xuất ảnh (mặc định: {config.image_selected_dir()})")
    parser.add_argument("--dry-run", action="store_true", help="Mô phỏng không copy file thật")
    parser.add_argument("--threshold", type=int, default=DUPLICATE_DISTANCE_MAX, help="Ngưỡng dHash Hamming Distance (mặc định <= 6)")
    return parser.parse_args()

def main():
    args = parse_arguments()

    input_dir = os.path.abspath(args.dir)
    output_dir = os.path.abspath(args.out) if args.out else config.image_selected_dir()
    is_dry_run = args.dry_run

    print("\n📷 [PYTHON CV CORE] PHÂN TÍCH BỐ CỤC & LỌC ÁNH ĐẸP VÀO THƯ MỤC: 'ImageSelected'")
    print(f"📁 Thư mục ảnh nguồn: '{input_dir}'")
    print(f"📁 Thư mục xuất dữ liệu: '{output_dir}'")
    print(f"⚡ Chế độ: {'MÔ PHỎNG (Dry-Run)' if is_dry_run else 'THỰC THI THỰC TẾ (Copy & Analyze)'}\n")

    print("[Bước 1/4] 🔍 Quét các cặp ảnh RAW + preview theo src/core/formats.py...")
    pairs = scan_photo_pairs(input_dir)
    print(f"  => Đã tìm thấy {len(pairs)} bộ ảnh.")

    if not pairs:
        print("❌ Không tìm thấy file ảnh nào trong thư mục!")
        sys.exit(0)

    print("\n[Bước 2/4] 📐 Đang phân tích kỹ thuật: Độ nét Laplacian, Phơi sáng & Bố cục 3x3...")
    completed = count(1)

    def report_progress(idx, pair_count, preview_path, analysis):
        done = next(completed)
        if done % 25 == 0 or done == pair_count:
            print(f"  - Đã phân tích độ nét & bố cục {done}/{pair_count} ảnh...")

    analyzed_photos = analyze_photos_batch_parallel(pairs, folder_path=input_dir, progress_callback=report_progress)
    print(f"  => Hoàn tất {len(analyzed_photos)}/{len(pairs)} ảnh (cache '.curation_db.json' của thư mục gốc đã được dùng).")

    print(f"\n[Bước 3/4] 🔄 Đang gom nhóm burst theo dHash 9x8 đã cache & loại ảnh trùng (Threshold <= {args.threshold})...")
    dedup_results = deduplicate_photos(analyzed_photos, threshold_distance=args.threshold)
    print(f"  => Số lượng ảnh Best Shot được chọn: {len(dedup_results['bestShots'])}")
    print(f"  => Số ảnh trùng lặp loại bỏ: {len(dedup_results['duplicates'])}")

    print("\n[Bước 4/4] 📁 Đang sao chép ảnh đẹp sang thư mục ImageSelected & tạo báo cáo...")
    export_results = export_organized_photos(output_dir, dedup_results, is_dry_run=is_dry_run)

    print("\n===========================================================================")
    print("✅ HOÀN THÀNH LỌC ÁNH & PHÂN TÍCH BỐ CỤC BẰNG PYTHON (OPENCV CORE)!")
    print("===========================================================================")
    print("📊 TỔNG KẾT:")
    print(f"   - Tổng số bộ ảnh nguồn: {len(pairs)}")
    print(f"   - Số ảnh được chọn vào ImageSelected: {len(export_results['selectedPhotos'])}")
    print(f"   - Thư mục lưu trữ: {export_results['outputDir']}")
    print("---------------------------------------------------------------------------")
    if is_dry_run:
        print("💡 Bạn đang ở chế độ MÔ PHỎNG. Hãy chạy không có tham số --dry-run để thực hiện copy file.")
    else:
        print(f"📄 Báo cáo phân tích bố cục đã tạo tại: {export_results['reportPath']}")
    print("===========================================================================\n")

if __name__ == "__main__":
    main()
