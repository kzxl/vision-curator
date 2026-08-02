---
name: photo-export-workflow
description: Quy trình đồng bộ cặp RAW+JPG, gắn tag phơi sáng/độ nét, tổ chức thư mục xuất chất lượng cao và tạo báo cáo tổng hợp.
---

# Skill Quy Trình Phân Loại & Xuất Ảnh Chất Lượng (Photo Export Workflow)

Skill này quy định quy trình chuẩn hóa từ khâu quét tập tin máy ảnh (Canon 5D2 CR2+JPG) cho đến xuất file và tạo cấu trúc lưu giữ chuyên nghiệp.

## 1. Đồng bộ cặp file (RAW + JPG Pairing)

Khi chụp chế độ RAW + JPG:
- Mỗi bức ảnh có 2 file đồng tên: `IMG_XXXX.CR2` (File gốc RAW) và `IMG_XXXX.JPG` (File xem trước).
- **Quy tắc vàng**: File JPG dùng để tính toán điểm số phân tích và hash cực nhanh. Khi quyết định phân loại (Select / Duplicate / Discard), **CẢ 2 FILE CR2 VÀ JPG ĐỀU ĐƯỢC DI CHUYỂN CÙNG NHAU**.

---

## 2. Cấu trúc thư mục đầu ra (Output Directory Structure)

Sau khi xử lý, dữ liệu được sắp xếp vào thư mục xuất `[TênThưMục]_Curated/`:

```
📁 [TênThưMục]_Curated/
├── 📁 01_Top_Selected/           <- Các bức ảnh "Best Shot" đạt điểm chất lượng cao nhất
│   ├── 📁 RAW/                   <- File CR2 gốc
│   └── 📁 JPG/                   <- File JPG đi kèm
├── 📁 02_Accepted/               <- Các bức ảnh đạt tiêu chuẩn (không trùng, đủ nét)
│   ├── 📁 RAW/
│   └── 📁 JPG/
├── 📁 03_Duplicates/             <- Các bức ảnh trùng lặp (Burst shots phụ)
├── 📁 04_Low_Quality/            <- Các ảnh bị mờ out-focus, nhòe rung nặng
└── 📄 Summary_Report.md          <- Báo cáo tổng hợp số lượng, danh sách chọn
```

---

## 3. An toàn dữ liệu & Quy trình xuất
1. Không thay đổi hoặc chỉnh sửa nội dung file RAW gốc.
2. Hỗ trợ chế độ `--dry-run` trước khi thực hiện di chuyển thực tế.
3. Xuất file báo cáo Markdown liệt kê chi tiết lý do phân loại từng ảnh.
