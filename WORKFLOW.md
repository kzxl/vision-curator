# QUY TRÌNH CHUẨN (SOP) LỌC ÁNH, LOẠI TRÙNG & XUẤT ÁNH CHẤT LƯỢNG HIGH-QUALITY

Tài liệu hướng dẫn quy trình vận hành hệ thống lọc ảnh tự động bằng **Antigravity Agent Skills** và **Bộ công cụ Pipeline Node.js** dành cho máy Canon 5D Mark II (và các dòng máy DSLR/Mirrorless).

---

## 1. Tổng Quan Kiến Trúc Hệ Thống

Hệ thống bao gồm 3 Skill nội bộ được tích hợp vào Agent và bộ script thực thi trực tiếp trên hệ thống file local:

```
d:\Canon 5D2\
├── 📁 .agent/skills/                  <- Các Skill nội bộ cho Agent
│   ├── 📁 photo-analysis/
│   │   └── 📄 SKILL.md                 <- Quy tắc phân tích sắc nét, phơi sáng
│   ├── 📁 photo-deduplication/
│   │   └── 📄 SKILL.md                 <- Quy tắc loại trùng dHash & chọn Best Shot
│   └── 📁 photo-export-workflow/
│       └── 📄 SKILL.md                 <- Quy tắc đồng bộ CR2+JPG & xuất thư mục
│
├── 📁 scripts/                         <- Bộ công cụ CLI tự động hóa
│   ├── 📄 photo_analyzer.js
│   ├── 📄 photo_deduplicator.js
│   ├── 📄 photo_exporter.js
│   └── 📄 run_pipeline.js              <- Script runner chính
│
└── 📄 WORKFLOW.md                      <- Hướng dẫn vận hành này
```

---

## 2. Quy Trình Vận Hành 4 Bước

```mermaid
flowchart LR
    A[1. Quét Ảnh Gốc CR2+JPG] --> B[2. Phân Tích & Chấm Điểm]
    B --> C[3. Gom Nhóm & Loại Trùng]
    C --> D[4. Xuất Thư Mục & Báo Cáo]
```

### Bước 1: Quét và kiểm tra kho ảnh (`Scan & Inspect`)
- Copy/chép thư mục thẻ nhớ máy ảnh vào máy tính (ví dụ: `d:\Canon 5D2\2026_08_02`).
- Đảm bảo mỗi bức ảnh chụp chế độ RAW+JPG có đủ cặp `IMG_XXXX.CR2` và `IMG_XXXX.JPG`.

### Bước 2: Chạy chế độ Mô Phỏng (`Dry-Run`)
- Mở Terminal tại thư mục `d:\Canon 5D2` và thực thi:
  ```bash
  node scripts/run_pipeline.js --dir "./2026_08_02" --dry-run
  ```
- Hệ thống sẽ đọc phân tích toàn bộ ảnh, tính toán điểm độ nét, phơi sáng và gom nhóm ảnh trùng mà **không làm thay đổi hay di chuyển bất kỳ file nào**.

### Bước 3: Kiểm tra kết quả mô phỏng
- Quan sát bảng thống kê số lượng ảnh ★5, ★3-4, ảnh trùng lặp và ảnh mờ/kém chất lượng trên console.

### Bước 4: Thực thi Xuất file Thực Tế (`Execute Curation`)
- Chạy lệnh thực thi di chuyển và phân loại file:
  ```bash
  node scripts/run_pipeline.js --dir "./2026_08_02"
  ```
- Kết quả được phân loại tự động vào thư mục `./2026_08_02_Curated/`:
  - `01_Top_Selected/`: Ảnh xuất sắc nhất (★5), đã loại bỏ ảnh trùng.
  - `02_Accepted/`: Ảnh đạt tiêu chuẩn (★3-4).
  - `03_Duplicates/`: Các ảnh trùng lặp góc chụp/burst shot.
  - `04_Low_Quality/`: Ảnh bị mờ out-focus, rung máy hoặc cháy/thiếu sáng nặng.
  - `Summary_Report.md`: Báo cáo chi tiết dạng Markdown.

---

## 3. Cách Tương Tác Với AI Agent Kèm Skill Nội Bộ

Khi làm việc với Antigravity Agent trong các phiên làm việc sau, bạn chỉ cần ra lệnh tự nhiên:

- *"Phân tích và chọn ảnh đẹp trong thư mục 2026_08_02 giúp tôi"*
- *"Loại bỏ các ảnh trùng lặp trong thư mục 2024_11_30"*
- *"Hãy quét tất cả các thư mục ảnh trong kho Canon 5D2 và lọc ảnh chất lượng cao"*

Agent sẽ tự động gọi Skill `photo-analysis`, `photo-deduplication` hoặc `photo-export-workflow` tương ứng và thực thi pipeline một cách chính xác.
