"""
run_ai_stage2.py - CLI Runner cho Stage 2 AI Vision Curation
Cú pháp:
  py scripts/run_ai_stage2.py --dir <TênThưMục>
"""

import sys
import os
import argparse

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.ai_stage2_curator import process_ai_selection

def main():
    parser = argparse.ArgumentParser(description="Stage 2: AI Vision Fine Curation & Visual Art Critique")
    parser.add_argument("--dir", type=str, default="2026_08_02", help="Tên thư mục ảnh (ví dụ: 2026_08_02)")
    args = parser.parse_args()

    folder_name = os.path.basename(args.dir.rstrip("/\\"))
    print(f"\n🎨 [PYTHON STAGE 2] BẮT ĐẦU PHÂN TÍCH NGHỆ THUẬT AI VISION CHO THƯ MỤC: '{folder_name}'...")
    
    result = process_ai_selection(folder_name)
    
    print("===========================================================================")
    print(f"✅ HOÀN THÀNH TUYỂN CHỌN NGHỆ THUẬT GIAI ĐOẠN 2 (AISELECT)!")
    print("===========================================================================")
    print(f"📊 TỔNG KẾT:")
    print(f"   - Số lượng tác phẩm xuất sắc được chọn: {result['count']}")
    print(f"   - Thư mục lưu trữ tác phẩm: {result['aiSelectDir']}")
    print(f"   - Báo cáo ghi chú nghệ thuật: {result['reportPath']}")
    print("===========================================================================\n")

if __name__ == "__main__":
    main()
