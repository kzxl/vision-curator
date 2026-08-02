---
name: photo-analysis
description: Phân tích chất lượng kỹ thuật ảnh (độ nét, ánh sáng, tương phản, mờ rung) để chọn ảnh đẹp cho máy DSLR/Canon 5D2.
---

# Skill Phân Tích Chọn Ảnh Đẹp (Photo Analysis)

Skill này hướng dẫn Agent và hệ thống phân tích đánh giá chất lượng ảnh dựa trên các chỉ số kỹ thuật nhiếp ảnh thực tế.

## 1. Tiêu chí đánh giá chất lượng (Metrics)

### A. Độ sắc nét (Sharpness Score)
- **Phương pháp**: Phân tích độ tương phản vùng biên (Edge Density / Laplacian Variance).
- **Phân loại**:
  - `High Sharpness (> 150)`: Ảnh cực nét, chi tiết rõ ràng ở mắt/chủ thể.
  - `Acceptable (50 - 150)`: Độ nét trung bình, chấp nhận được.
  - `Blur / Out-of-Focus (< 50)`: Ảnh bị mờ out-focus hoặc rung máy (camera shake).

### B. Ánh sáng & Phơi sáng (Exposure Score)
- **Phương pháp**: Phân tích Histogram phân bố độ sáng (Mean Brightness & Std Deviation).
- **Phân loại**:
  - `Well Exposed (Dải 70 - 180)`: Ánh sáng hài hòa, không mất chi tiết.
  - `Underexposed (< 60)`: Ảnh thiếu sáng/tối.
  - `Overexposed / Blown-out (> 200)`: Ảnh cháy sáng, mất chi tiết vùng highlight.

### C. Độ tương phản & Dải động (Dynamic Range)
- **Phương pháp**: Đo khoảng cách giữa điểm tối nhất (5th percentile) và điểm sáng nhất (95th percentile).
- **Đánh giá**: Dải tương phản rực rỡ giúp chủ thể nổi bật so với phông nền.

---

## 2. Quy trình phân tích từng ảnh

1. Đọc file preview JPG (đi kèm file RAW CR2).
2. Trích xuất kích thước và độ sáng trung bình.
3. Tính điểm độ nét `sharpness_score`.
4. Gán xếp hạng ban đầu (Rank):
   - **5 Sao (★5)**: Sharpness > 150 AND Exposure hợp lý (80-170).
   - **3-4 Sao (★3-4)**: Sharpness (70-150) AND Exposure vừa phải.
   - **1-2 Sao (★1-2)**: Sharpness < 50 (Cần xem xét loại bỏ).

---

## 3. Lệnh gợi ý khi kích hoạt Skill
- Quét và phân tích nhanh danh sách ảnh bằng Python OpenCV:
  `py scripts/run_pipeline.py --dir <path>`
