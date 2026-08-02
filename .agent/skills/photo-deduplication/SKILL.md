---
name: photo-deduplication
description: Phát hiện ảnh trùng lặp, gom nhóm ảnh chụp liên tiếp (burst shot) và tự động chọn ra bức ảnh đẹp nhất (Best Shot).
---

# Skill Loại Bỏ Ảnh Trùng Lặp & Chọn Best Shot (Photo Deduplication)

Skill này cung cấp các nguyên tắc và giải thuật để so sánh các bức ảnh giống nhau hoặc chụp liên tiếp trong cùng một góc máy, loại bỏ ảnh thừa và giữ lại bức đẹp nhất.

## 1. Giải thuật phát hiện trùng lặp

### A. Thuật toán Perceptual Hashing (dHash - Difference Hash)
- Thu nhỏ ảnh về kích thước 9x8 pixel xám.
- So sánh sự chênh lệch độ sáng giữa các pixel kề nhau để tạo chuỗi băm 64-bit.
- **Hamming Distance**:
  - `Distance <= 6` (Độ tương đồng >= 90%): Ảnh trùng lặp gần như tuyệt đối (Duplicate / Burst shot).
  - `Distance 7 - 12` (Độ tương đồng 80-90%): Ảnh cùng góc chụp / cùng bố cục.
  - `Distance > 12`: Ảnh khác biệt hoàn toàn.

### B. Nhóm ảnh chụp liên tiếp (Burst Shot Grouping)
- Gom tất cả các ảnh có `dHash similarity >= 85%` vào cùng một **Cluster**.
- Nếu có EXIF timestamp, bổ sung tiêu chí các ảnh chụp trong khoảng thời gian `< 5 giây`.

---

## 2. Tiêu chí chọn "Best Shot" cho từng nhóm

Trong mỗi cụm ảnh trùng lặp (Cluster):
1. **So sánh Sharpness Score**: Ưu tiên chọn ảnh có độ nét cao nhất (không bị nhắm mắt / nhòe do di chuyển).
2. **So sánh Exposure & Histogram**: Chọn ảnh có phơi sáng cân bằng nhất.
3. **Đánh dấu (Tagging)**:
   - **Best Shot**: Ảnh có điểm tổng hợp (Quality Score) cao nhất cụm -> Giữ lại làm ảnh chính.
   - **Duplicate**: Các ảnh còn lại trong cụm -> Chuyển vào thư mục lưu trữ trùng lặp (`03_Duplicates`).

---

## 3. Lệnh gợi ý khi kích hoạt Skill
- Gom nhóm và tìm ảnh trùng lặp dHash bằng Python:
  `py scripts/run_pipeline.py --dir <path>`
