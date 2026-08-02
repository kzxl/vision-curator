"""
app_desktop.py - Giao diện Desktop App Chuyên Nghiệp (Canon 5D M2 AI Studio - Visual Edition)
Bổ sung:
1. Tự động phát hiện ảnh đã tuyển chọn vào ImageSelected & AISelect.
2. Khung xem trước Live Photo Preview phóng to Thumbnail sắc nét.
3. Thống kê thông số EXIF Canon & Nhãn AI YOLOv8 Nano trực quan.
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image
import customtkinter as ctk

# Tái cấu hình UTF-8 cho Windows stdout/stderr
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

# Đảm bảo đường dẫn import
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scripts.photo_analyzer import analyze_photo
from scripts.photo_deduplicator import deduplicate_photos
from scripts.photo_exporter import scan_photo_pairs, export_organized_photos
from scripts.ai_stage2_curator import process_ai_selection, generate_dynamic_visual_critique

# Thiết lập giao diện CustomTkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

def check_photo_selection_status(base_name, folder_name="2026_08_02"):
    """
    Tự động kiểm tra trạng thái tuyển chọn của bức ảnh trên đĩa
    """
    root_dir = r"d:\Canon 5D2"
    ai_select_jpg = os.path.join(root_dir, "AISelect", folder_name, "JPG", f"{base_name}.JPG")
    image_selected_jpg = os.path.join(root_dir, "ImageSelected", "JPG", f"{base_name}.JPG")

    if os.path.exists(ai_select_jpg):
        return "🎨 AISelect"
    elif os.path.exists(image_selected_jpg):
        return "✅ ImageSelected"
    else:
        return "⏳ Chưa chọn"

class CanonAIStudioApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("📷 Canon 5D Mark II - AI Photo Curation Studio (Visual Desktop Edition)")
        self.geometry("1280 x 800")
        self.minsize(1080, 720)

        # Biến trạng thái
        self.selected_dir = r"d:\Canon 5D2\2026_08_02"
        self.is_dry_run = tk.BooleanVar(value=True)
        self.threshold_val = tk.IntVar(value=6)
        self.filter_status_val = tk.StringVar(value="Tất cả")
        self.is_processing = False
        self.photos_data = []  # Lưu dữ liệu phân tích các ảnh
        self.current_preview_image = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_area()
        self._build_statusbar()

        # Tự động nạp danh sách ảnh ban đầu
        self.after(500, self._initial_load)

    def _build_sidebar(self):
        """Khung điều khiển bên trái Sidebar"""
        self.sidebar_frame = ctk.CTkFrame(self, width=280, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        self.sidebar_frame.grid_rowconfigure(12, weight=1)

        # Title Logo
        logo_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="📷 Canon 5D M2 AI Studio", 
            font=ctk.CTkFont(size=18, weight="bold")
        )
        logo_label.grid(row=0, column=0, padx=20, pady=(20, 5))

        subtitle_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="Trợ Lý Lọc & AI Vision Nhiếp Ảnh", 
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 10))

        separator = ctk.CTkFrame(self.sidebar_frame, height=2, fg_color="gray30")
        separator.grid(row=2, column=0, sticky="ew", padx=15, pady=5)

        # Chọn Thư Mục Ảnh
        dir_label = ctk.CTkLabel(self.sidebar_frame, text="📁 Thư Mục Ảnh Gốc:", font=ctk.CTkFont(weight="bold"))
        dir_label.grid(row=3, column=0, padx=20, pady=(10, 2), sticky="w")

        self.dir_entry = ctk.CTkEntry(self.sidebar_frame, placeholder_text="Đường dẫn thư mục...")
        self.dir_entry.grid(row=4, column=0, padx=20, pady=5, sticky="ew")
        self.dir_entry.insert(0, self.selected_dir)

        browse_btn = ctk.CTkButton(
            self.sidebar_frame, 
            text="🔍 Chọn Thư Mục Disk", 
            command=self._browse_directory,
            fg_color="#1F2937", 
            hover_color="#374151"
        )
        browse_btn.grid(row=5, column=0, padx=20, pady=5, sticky="ew")

        # Bộ lọc trạng thái tuyển chọn
        filter_label = ctk.CTkLabel(self.sidebar_frame, text="🏷️ Lọc Trạng Thái Tuyển Chọn:")
        filter_label.grid(row=6, column=0, padx=20, pady=(10, 2), sticky="w")

        self.filter_dropdown = ctk.CTkOptionMenu(
            self.sidebar_frame,
            values=["Tất cả", "🎨 Chỉ ảnh AISelect", "✅ Chỉ ảnh ImageSelected", "⏳ Chỉ ảnh Chưa chọn"],
            variable=self.filter_status_val,
            command=self._apply_filter
        )
        self.filter_dropdown.grid(row=7, column=0, padx=20, pady=5, sticky="ew")

        # Công tắc Dry-run & Slider dHash
        self.dry_run_switch = ctk.CTkSwitch(
            self.sidebar_frame, 
            text="Chế độ Mô phỏng (--dry-run)", 
            variable=self.is_dry_run,
            onvalue=True, offvalue=False
        )
        self.dry_run_switch.grid(row=8, column=0, padx=20, pady=(15, 5), sticky="w")

        thresh_label = ctk.CTkLabel(self.sidebar_frame, text="⚡ Ngưỡng dHash Trùng:")
        thresh_label.grid(row=9, column=0, padx=20, pady=(5, 0), sticky="w")

        self.thresh_slider = ctk.CTkSlider(
            self.sidebar_frame, 
            from_=1, to=12, 
            number_of_steps=11, 
            variable=self.threshold_val
        )
        self.thresh_slider.grid(row=10, column=0, padx=20, pady=(5, 15), sticky="ew")

        # Nút Thực thi
        self.btn_stage1 = ctk.CTkButton(
            self.sidebar_frame, 
            text="⚡ [Stage 1] Lọc Kỹ Thuật & EXIF", 
            command=self._run_stage1,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#10B981", 
            hover_color="#059669",
            height=40
        )
        self.btn_stage1.grid(row=13, column=0, padx=20, pady=10, sticky="ew")

        self.btn_stage2 = ctk.CTkButton(
            self.sidebar_frame, 
            text="🎨 [Stage 2] AI Vision YOLOv8", 
            command=self._run_stage2,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#3B82F6", 
            hover_color="#2563EB",
            height=40
        )
        self.btn_stage2.grid(row=14, column=0, padx=20, pady=(0, 20), sticky="ew")

    def _build_main_area(self):
        """Khu vực hiển thị chính: Bảng danh sách bên trái + Khung Preview bên phải"""
        self.main_container = ctk.CTkFrame(self, corner_radius=8)
        self.main_container.grid(row=0, column=1, padx=15, pady=15, sticky="nsew")
        self.main_container.grid_columnconfigure(0, weight=3)
        self.main_container.grid_columnconfigure(1, weight=2)
        self.main_container.grid_rowconfigure(0, weight=1)

        # ---------------- KHUNG TRÁI: DANH SÁCH ÁNH (TREEVIEW/TABLE) ----------------
        self.left_frame = ctk.CTkFrame(self.main_container, corner_radius=6)
        self.left_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.left_frame.grid_rowconfigure(1, weight=1)
        self.left_frame.grid_columnconfigure(0, weight=1)

        title_list = ctk.CTkLabel(self.left_frame, text="📊 Danh Sách Ảnh & Trạng Thái Tuyển Chọn", font=ctk.CTkFont(size=15, weight="bold"))
        title_list.grid(row=0, column=0, padx=10, pady=10, sticky="w")

        # Tạo bảng Treeview hiển thị dữ liệu đẹp mắt
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background="#1E1E24", foreground="#FFFFFF", fieldbackground="#1E1E24", rowheight=30)
        style.configure("Treeview.Heading", background="#2D2D38", foreground="#10B981", font=("Segoe UI", 10, "bold"))
        style.map("Treeview", background=[("selected", "#059669")])

        columns = ("STT", "TênFile", "TrạngThái", "NétLaplacian", "EXIF", "Sao")
        self.tree = ttk.Treeview(self.left_frame, columns=columns, show="headings", selectmode="browse")

        self.tree.heading("STT", text="STT")
        self.tree.heading("TênFile", text="Tên Tập Tin")
        self.tree.heading("TrạngThái", text="Trạng Thái Chọn")
        self.tree.heading("NétLaplacian", text="Độ Nét")
        self.tree.heading("EXIF", text="Khẩu / Tốc / ISO")
        self.tree.heading("Sao", text="Đánh Giá")

        self.tree.column("STT", width=40, anchor="center")
        self.tree.column("TênFile", width=110, anchor="w")
        self.tree.column("TrạngThái", width=120, anchor="center")
        self.tree.column("NétLaplacian", width=70, anchor="center")
        self.tree.column("EXIF", width=150, anchor="w")
        self.tree.column("Sao", width=70, anchor="center")

        scrollbar = ttk.Scrollbar(self.left_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.grid(row=1, column=0, sticky="nsew", padx=(10, 0), pady=10)
        scrollbar.grid(row=1, column=1, sticky="ns", padx=(0, 10), pady=10)

        # Lắng nghe sự kiện chọn dòng ảnh để xem trước Preview
        self.tree.bind("<<TreeviewSelect>>", self._on_photo_selected)

        # ---------------- KHUNG PHẢI: LIVE PHOTO PREVIEW & DETAILS ----------------
        self.right_frame = ctk.CTkFrame(self.main_container, corner_radius=6)
        self.right_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.right_frame.grid_rowconfigure(1, weight=1)
        self.right_frame.grid_columnconfigure(0, weight=1)

        title_preview = ctk.CTkLabel(self.right_frame, text="🖼️ Xem Trước & Chi Tiết AI", font=ctk.CTkFont(size=15, weight="bold"))
        title_preview.grid(row=0, column=0, padx=10, pady=10, sticky="w")

        # Khung chứa ảnh Preview
        self.image_container = ctk.CTkFrame(self.right_frame, fg_color="#121216", height=280)
        self.image_container.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
        self.image_container.grid_rowconfigure(0, weight=1)
        self.image_container.grid_columnconfigure(0, weight=1)

        self.preview_label = ctk.CTkLabel(self.image_container, text="👉 Chọn một bức ảnh bên trái để xem trước", text_color="gray")
        self.preview_label.grid(row=0, column=0, padx=10, pady=10)

        # Khung Text chứa thông số chi tiết & YOLOv8
        self.details_textbox = ctk.CTkTextbox(self.right_frame, font=ctk.CTkFont(family="Consolas", size=12))
        self.details_textbox.grid(row=2, column=0, sticky="nsew", padx=10, pady=(5, 10))
        self.details_textbox.insert("1.0", "💡 Chọn bức ảnh bất kỳ để hiển thị thông số EXIF Canon và nhãn nhận diện AI YOLOv8 Nano...\n")

    def _build_statusbar(self):
        """Thanh trạng thái bên dưới"""
        self.status_frame = ctk.CTkFrame(self, height=35, corner_radius=0)
        self.status_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=0, pady=0)
        self.status_frame.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(self.status_frame, text="Sẵn sàng thực thi.", anchor="w")
        self.status_label.grid(row=0, column=0, padx=15, pady=5, sticky="w")

        self.progressbar = ctk.CTkProgressBar(self.status_frame, width=200)
        self.progressbar.grid(row=0, column=1, padx=15, pady=5, sticky="e")
        self.progressbar.set(0)

    def _initial_load(self):
        """Nạp danh sách ảnh ban đầu khi khởi động app"""
        self._load_photos_list()

    def _browse_directory(self):
        """Mở hộp thoại chọn thư mục Windows"""
        chosen = filedialog.askdirectory(initialdir=self.selected_dir)
        if chosen:
            self.selected_dir = chosen
            self.dir_entry.delete(0, tk.END)
            self.dir_entry.insert(0, chosen)
            self._load_photos_list()

    def _load_photos_list(self):
        """Quét và tải danh sách ảnh trong thư mục kèm kiểm tra trạng thái tuyển chọn"""
        target_dir = self.dir_entry.get().strip()
        if not os.path.exists(target_dir):
            return

        folder_name = os.path.basename(target_dir.rstrip("/\\"))
        pairs = scan_photo_pairs(target_dir)

        self.photos_data = []
        for idx, pair in enumerate(pairs):
            status = check_photo_selection_status(pair["baseName"], folder_name)
            self.photos_data.append({
                "stt": idx + 1,
                "baseName": pair["baseName"],
                "status": status,
                "pair": pair,
                "analysis": None
            })

        self._populate_treeview()
        self.status_label.configure(text=f"📁 Đã quét {len(pairs)} bộ ảnh trong thư mục '{folder_name}'.")

    def _populate_treeview(self):
        """Đổ dữ liệu vào bảng Treeview"""
        for item in self.tree.get_children():
            self.tree.delete(item)

        filter_val = self.filter_status_val.get()

        for photo in self.photos_data:
            status = photo["status"]

            # Lọc theo bộ lọc dropdown
            if "AISelect" in filter_val and "AISelect" not in status:
                continue
            if "ImageSelected" in filter_val and "ImageSelected" not in status:
                continue
            if "Chưa chọn" in filter_val and "Chưa chọn" not in status:
                continue

            analysis = photo["analysis"]
            if analysis:
                sharpness = analysis.get("sharpnessScore", 0)
                exif = analysis.get("exif", {})
                exif_str = f"{exif.get('aperture', 'N/A')} | {exif.get('shutterSpeed', 'N/A')} | ISO {exif.get('iso', 'N/A')}"
                stars = "★" * analysis.get("stars", 3)
            else:
                sharpness = "-"
                exif_str = "Chưa phân tích"
                stars = "-"

            self.tree.insert("", tk.END, values=(
                photo["stt"],
                f"{photo['baseName']}.JPG",
                status,
                sharpness,
                exif_str,
                stars
            ), tags=(photo["baseName"],))

    def _apply_filter(self, choice):
        """Áp dụng bộ lọc trạng thái"""
        self._populate_treeview()

    def _on_photo_selected(self, event):
        """Xử lý khi người dùng click chọn 1 ảnh trong bảng"""
        selected_items = self.tree.selection()
        if not selected_items:
            return

        item = self.tree.item(selected_items[0])
        values = item["values"]
        if not values:
            return

        base_name = os.path.splitext(str(values[1]))[0]

        # Tìm photo record
        photo_record = next((p for p in self.photos_data if p["baseName"] == base_name), None)
        if not photo_record:
            return

        jpg_path = photo_record["pair"]["jpgPath"]
        if os.path.exists(jpg_path):
            self._render_image_preview(jpg_path)

        # Nếu chưa phân tích, phân tích nhanh ảnh được chọn
        if photo_record["analysis"] is None and os.path.exists(jpg_path):
            photo_record["analysis"] = analyze_photo(jpg_path)

        self._render_details_info(photo_record, jpg_path)

    def _render_image_preview(self, image_path):
        """Tải và hiển thị ảnh phóng to Thumbnail sắc nét"""
        try:
            pil_img = Image.open(image_path)
            pil_img.thumbnail((360, 250))
            
            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
            self.preview_label.configure(image=ctk_img, text="")
            self.current_preview_image = ctk_img
        except Exception as e:
            self.preview_label.configure(image=None, text=f"❌ Không thể tải ảnh: {e}")

    def _render_details_info(self, photo_record, jpg_path):
        """Hiển thị chi tiết thông số EXIF & Phân tích YOLOv8"""
        target_dir = self.dir_entry.get().strip()
        folder_name = os.path.basename(target_dir.rstrip("/\\"))
        
        critique = generate_dynamic_visual_critique(jpg_path, photo_record["analysis"])
        
        detail_lines = [
            f"📸 TẬP TIN: {photo_record['baseName']}.JPG (.CR2)",
            f"🏷️ TRẠNG THÁI: {photo_record['status']}",
            f"--------------------------------------------------",
            f"🎯 THỂ LOẠI: {critique.get('category')}",
            f"🤖 CHỦ THỂ (YOLOv8): {critique.get('title')}",
            f"📐 BỐ CỤC: {critique.get('composition')}",
            f"💡 ÁNH SÁNG: {critique.get('lighting')}",
            f"--------------------------------------------------",
            f"📄 LÝ DO CHỌN: {critique.get('reason')}"
        ]

        self.details_textbox.delete("1.0", tk.END)
        self.details_textbox.insert("1.0", "\n".join(detail_lines))

    def _set_ui_processing(self, processing=True, status_msg=""):
        """Khóa/Mở khóa nút bấm khi đang xử lý"""
        self.is_processing = processing
        state = "disabled" if processing else "normal"
        self.btn_stage1.configure(state=state)
        self.btn_stage2.configure(state=state)
        if status_msg:
            self.status_label.configure(text=status_msg)
        if processing:
            self.progressbar.start()
        else:
            self.progressbar.stop()
            self.progressbar.set(1.0)

    def _run_stage1(self):
        """Chạy Stage 1 trong Thread riêng"""
        if self.is_processing:
            return

        target_dir = self.dir_entry.get().strip()
        if not os.path.exists(target_dir):
            messagebox.showerror("Lỗi", f"Thư mục không tồn tại: {target_dir}")
            return

        self._set_ui_processing(True, "⏳ Đang chạy Stage 1: Giải mã điểm ảnh Laplacian & EXIF...")
        threading.Thread(target=self._worker_stage1, args=(target_dir,), daemon=True).start()

    def _worker_stage1(self, input_dir):
        try:
            dry_run = self.is_dry_run.get()
            thresh = self.threshold_val.get()
            out_dir = r"d:\Canon 5D2\ImageSelected"

            pairs = scan_photo_pairs(input_dir)
            if not pairs:
                self.after(0, lambda: self._finish_worker("❌ Không tìm thấy file JPG/CR2 nào!"))
                return

            analyzed = []
            for idx, pair in enumerate(pairs):
                res = analyze_photo(pair["jpgPath"])
                analyzed.append({**res, "pair": pair})

            dedup = deduplicate_photos(analyzed, threshold_distance=thresh)
            exported = export_organized_photos(out_dir, dedup, is_dry_run=dry_run)

            # Cập nhật lại dữ liệu phân tích
            folder_name = os.path.basename(input_dir.rstrip("/\\"))
            for photo in self.photos_data:
                matching_res = next((a for a in analyzed if a["fileName"] == f"{photo['baseName']}.JPG"), None)
                if matching_res:
                    photo["analysis"] = matching_res
                photo["status"] = check_photo_selection_status(photo["baseName"], folder_name)

            self.after(0, lambda: self._finish_worker("✅ Đã hoàn thành Stage 1!"))

        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._finish_worker(f"❌ Lỗi Stage 1: {err_msg}"))

    def _run_stage2(self):
        """Chạy Stage 2 trong Thread riêng"""
        if self.is_processing:
            return

        target_dir = self.dir_entry.get().strip()
        folder_name = os.path.basename(target_dir.rstrip("/\\"))

        self._set_ui_processing(True, f"⏳ Đang chạy Stage 2: AI YOLOv8 Nano phân tích '{folder_name}'...")
        threading.Thread(target=self._worker_stage2, args=(folder_name,), daemon=True).start()

    def _worker_stage2(self, folder_name):
        try:
            res = process_ai_selection(folder_name)

            # Cập nhật trạng thái
            for photo in self.photos_data:
                photo["status"] = check_photo_selection_status(photo["baseName"], folder_name)

            self.after(0, lambda: self._finish_worker("✅ Đã hoàn thành Stage 2 AISelect!"))

        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._finish_worker(f"❌ Lỗi Stage 2: {err_msg}"))

    def _finish_worker(self, status_msg):
        """Cập nhật giao diện sau khi worker hoàn thành"""
        self._set_ui_processing(False, status_msg)
        self._populate_treeview()

if __name__ == "__main__":
    app = CanonAIStudioApp()
    app.mainloop()
