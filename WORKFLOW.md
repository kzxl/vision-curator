# QUY TRÌNH CHUẨN (SOP) 2 GIAI ĐOẠN: LỌC NGHỆ THUẬT VÀ XUẤT ÁNH CAO CẤP (AISelect Workflow)

Quy trình phối hợp 2 giai đoạn giữa **Công Cụ Tự Động (Tool Batch)** và **Trí Tuệ Nhân Tạo Nhìn Ảnh Trực Tiếp (AI Vision Review)** để đạt chất lượng ảnh đầu ra cao nhất.

---

## 🔄 Cấu Trúc 2 Giai Đoạn (2-Stage Workflow)

```mermaid
flowchart TD
    A[Kho Ảnh Gốc RAW+JPG] -->|Giai đoạn 1: Tool Quét Nhanh| B[Thư Mục ImageSelected]
    B -->|Bỏ ảnh trùng, mờ nhòe, phơi sáng kém| B
    B -->|Giai đoạn 2: AI Nhìn Trực Tiếp| C[Thư Mục AISelect]
    C -->|Báo Cáo Ghi Chú Nghệ Thuật| D[AI_Selection_Notes.md]
```

---

## 📌 Chi Tiết Từng Giai Đoạn

### ⚡ GIAI ĐOẠN 1: Tool Quét Nhanh (Automated Technical Filtering)
- **Mục tiêu**: Loại bỏ 80% rác kỹ thuật (ảnh mờ out-focus, ảnh rung máy, ảnh trùng lặp burst shots, ảnh cháy/tối).
- **Lệnh thực thi**:
  ```bash
  py scripts/run_pipeline.py --dir "d:\Canon 5D2\<TênThưMục>"
  ```
- **Kết quả Stage 1**: Các ảnh đạt chuẩn kỹ thuật được đưa vào thư mục **`ImageSelected/`**.

---

### 🎨 GIAI ĐOẠN 2: AI Đọc Ảnh & Chọn Lọc Nghệ Thuật (AI Vision Fine Curation)
- **Mục tiêu**: AI dùng mắt thần (Computer Vision) đọc trực tiếp các ảnh từ Stage 1 để phân tích cảm xúc, ánh sáng nghệ thuật (Rembrandt, Rim light, Side light), bố cục đường dẫn (Leading lines, Negative space, Rule of Thirds) và thần thái chủ thể.
- **Thư mục đầu ra**: **`d:\Canon 5D2\AISelect\<TênThưMục>\`**
  - `RAW/`: Chứa file `.CR2` xuất sắc nhất.
  - `JPG/`: Chứa file `.JPG` xuất sắc nhất.
  - `AI_Selection_Notes.md`: Ghi chú chi tiết lý do chọn và đánh giá nghệ thuật cho từng bức ảnh.

---

## ⌨️ Phím Tắt Bàn Phím Trong Desktop App

- **`↑` / `↓` / `←` / `→`**: Di chuyển nhanh qua lại giữa các ảnh trong danh sách.
- **`Delete`**: Đưa cặp ảnh đang chọn vào thư mục cách ly `TrashQuarantine`.
- **`Nút Grid / List`**: Chuyển đổi giữa chế độ xem lưới ảnh (Grid Cards với Badges) và danh sách chi tiết (List Table).

---

## 📂 Thư Mục Kết Quả

- **`ImageSelected/`**: Danh sách ảnh đã qua lọc sơ bộ kỹ thuật (Stage 1).
- **`AISelect/`**: Danh sách các tác phẩm nghệ thuật đẹp nhất được AI xem và tuyển chọn trực tiếp (Stage 2).
- **`TrashQuarantine/`**: Thư mục lưu trữ các ảnh mờ/lỗi bị loại bỏ hoặc xóa.
