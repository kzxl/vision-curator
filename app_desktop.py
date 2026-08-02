"""
app_desktop.py - Giao diện Desktop App Chuyên Nghiệp (Canon 5D M2 AI Studio)
Xây dựng bằng CustomTkinter (Windows 11 Dark Mode UI)
Tích hợp OpenCV, dHash 9x8, EXIF RAW & YOLOv8 Nano.
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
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
from scripts.ai_stage2_curator import process_ai_selection

# Thiết lập giao diện CustomTkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

class CanonAIStudioApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("📷 Canon 5D Mark II - AI Photo Curation Studio (Desktop Edition)")
        self.geometry("1180 x 760")
        self.minsize(1000, 680)

        # Biến trạng thái
        self.selected_dir = r"d:\Canon 5D2\2026_08_02"
        self.output_dir = r"d:\Canon 5D2\ImageSelected"
        self.is_dry_run = tk.BooleanVar(value=True)
        self.threshold_val = tk.IntVar(value=6)
        self.is_processing = False

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_area()
        self._build_statusbar()

    def _build_sidebar(self):
        """Khung điều khiển bên trái Sidebar"""
        self.sidebar_frame = ctk.CTkFrame(self, width=280, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        self.sidebar_frame.grid_rowconfigure(9, weight=1)

        # Title Logo
        logo_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="📷 Canon 5D M2 AI Studio", 
            font=ctk.CTkFont(size=18, weight="bold")
        )
        logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        subtitle_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="Hệ Thống Lọc Ảnh Kỹ Thuật & AI Vision", 
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 15))

        # Phân cách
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

        # Công tắc Dry-run & Slider
        self.dry_run_switch = ctk.CTkSwitch(
            self.sidebar_frame, 
            text="Chế độ Mô phỏng (--dry-run)", 
            variable=self.is_dry_run,
            onvalue=True, offvalue=False
        )
        self.dry_run_switch.grid(row=6, column=0, padx=20, pady=(15, 10), sticky="w")

        thresh_label = ctk.CTkLabel(self.sidebar_frame, text="⚡ Ngưỡng dHash (Trùng lặp):")
        thresh_label.grid(row=7, column=0, padx=20, pady=(5, 0), sticky="w")

        self.thresh_slider = ctk.CTkSlider(
            self.sidebar_frame, 
            from_=1, to=12, 
            number_of_steps=11, 
            variable=self.threshold_val
        )
        self.thresh_slider.grid(row=8, column=0, padx=20, pady=(5, 15), sticky="ew")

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
        self.btn_stage1.grid(row=10, column=0, padx=20, pady=10, sticky="ew")

        self.btn_stage2 = ctk.CTkButton(
            self.sidebar_frame, 
            text="🎨 [Stage 2] AI Vision YOLOv8", 
            command=self._run_stage2,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#3B82F6", 
            hover_color="#2563EB",
            height=40
        )
        self.btn_stage2.grid(row=11, column=0, padx=20, pady=(0, 20), sticky="ew")

    def _build_main_area(self):
        """Khu vực hiển thị tab và kết quả phân tích"""
        self.tabview = ctk.CTkTabview(self, corner_radius=8)
        self.tabview.grid(row=0, column=1, padx=15, pady=15, sticky="nsew")

        self.tab_photos = self.tabview.add("📊 Danh Sách Ảnh & Điểm Số")
        self.tab_report = self.tabview.add("📄 Xem Báo Cáo Markdown")

        # Tab 1: Khung danh sách ảnh
        self.tab_photos.grid_rowconfigure(0, weight=1)
        self.tab_photos.grid_columnconfigure(0, weight=1)

        self.photo_textbox = ctk.CTkTextbox(self.tab_photos, font=ctk.CTkFont(family="Consolas", size=13))
        self.photo_textbox.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.photo_textbox.insert("1.0", "💡 Bấm nút '[Stage 1] Lọc Kỹ Thuật' để bắt đầu quét và phân tích ma trận điểm ảnh thực tế...\n")

        # Tab 2: Khung xem báo cáo
        self.tab_report.grid_rowconfigure(0, weight=1)
        self.tab_report.grid_columnconfigure(0, weight=1)

        self.report_textbox = ctk.CTkTextbox(self.tab_report, font=ctk.CTkFont(family="Consolas", size=13))
        self.report_textbox.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.report_textbox.insert("1.0", "📄 Chưa có báo cáo nào được khởi tạo. Hãy thực thi Stage 1 hoặc Stage 2.\n")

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

    def _browse_directory(self):
        """Mở hộp thoại chọn thư mục Windows"""
        chosen = filedialog.askdirectory(initialdir=self.selected_dir)
        if chosen:
            self.selected_dir = chosen
            self.dir_entry.delete(0, tk.END)
            self.dir_entry.insert(0, chosen)
            self.status_label.configure(text=f"Đã chọn thư mục: {chosen}")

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
        """Chạy Stage 1 trong Thread riêng để GUI không bị treo"""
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
                self.after(0, lambda: self._finish_worker("❌ Không tìm thấy file JPG/CR2 nào!", ""))
                return

            analyzed = []
            for idx, pair in enumerate(pairs):
                res = analyze_photo(pair["jpgPath"])
                analyzed.append({**res, "pair": pair})

            dedup = deduplicate_photos(analyzed, threshold_distance=thresh)
            exported = export_organized_photos(out_dir, dedup, is_dry_run=dry_run)

            # Tạo text hiển thị kết quả
            output_lines = [
                f"✅ HOÀN THÀNH STAGE 1 (COMPUTER VISION CORE)",
                f"----------------------------------------------------------------",
                f"📁 Thư mục ảnh nguồn: {input_dir}",
                f"📁 Thư mục xuất: {exported['outputDir']}",
                f"⚡ Chế độ: {'MÔ PHỎNG (Dry-Run)' if dry_run else 'THỰC THI THỰC TẾ'}",
                f"📊 Tổng số bộ ảnh: {len(pairs)} | Best Shots được chọn: {len(exported['selectedPhotos'])}",
                f"----------------------------------------------------------------\n",
                f"| STT | Tên Tập Tin | Laplacian Nét | EXIF (Khẩu/Tốc/ISO) | Bố Cục | Đánh Giá |",
                f"|:---:|:---|:---:|:---|:---|:---:|"
            ]

            for idx, p in enumerate(exported["selectedPhotos"]):
                exif = p.get("exif", {})
                exif_str = f"{exif.get('aperture', 'N/A')} | {exif.get('shutterSpeed', 'N/A')} | ISO {exif.get('iso', 'N/A')}"
                stars_str = "★" * p.get("stars", 3)
                output_lines.append(f"| {idx + 1} | {p['fileName']} | {p['sharpnessScore']} | {exif_str} | {p.get('composition', {}).get('style')} | {stars_str} |")

            result_text = "\n".join(output_lines)

            # Đọc báo cáo Markdown
            report_text = ""
            if os.path.exists(exported["reportPath"]):
                with open(exported["reportPath"], "r", encoding="utf-8") as f:
                    report_text = f.read()

            self.after(0, lambda: self._finish_worker("✅ Đã hoàn thành Stage 1!", result_text, report_text))

        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._finish_worker(f"❌ Lỗi thực thi Stage 1: {err_msg}", f"Lỗi: {err_msg}"))

    def _run_stage2(self):
        """Chạy Stage 2 trong Thread riêng"""
        if self.is_processing:
            return

        target_dir = self.dir_entry.get().strip()
        folder_name = os.path.basename(target_dir.rstrip("/\\"))

        self._set_ui_processing(True, f"⏳ Đang chạy Stage 2: AI YOLOv8 Nano đọc ảnh '{folder_name}'...")
        threading.Thread(target=self._worker_stage2, args=(folder_name,), daemon=True).start()

    def _worker_stage2(self, folder_name):
        try:
            res = process_ai_selection(folder_name)

            output_lines = [
                f"🎨 HOÀN THÀNH STAGE 2 (AI VISION YOLOv8 NANO CORE)",
                f"----------------------------------------------------------------",
                f"📁 Thư mục ảnh: {folder_name}",
                f"📁 Thư mục xuất AISelect: {res['aiSelectDir']}",
                f"📊 Tổng số tác phẩm tuyển chọn: {res['count']} bức ảnh",
                f"📄 Báo cáo ghi chú nghệ thuật: {res['reportPath']}",
                f"----------------------------------------------------------------"
            ]

            report_text = ""
            if os.path.exists(res["reportPath"]):
                with open(res["reportPath"], "r", encoding="utf-8") as f:
                    report_text = f.read()

            self.after(0, lambda: self._finish_worker("✅ Đã hoàn thành Stage 2 AISelect!", "\n".join(output_lines), report_text))

        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._finish_worker(f"❌ Lỗi thực thi Stage 2: {err_msg}", f"Lỗi: {err_msg}"))

    def _finish_worker(self, status_msg, result_text, report_text=""):
        """Cập nhật giao diện sau khi worker hoàn thành"""
        self._set_ui_processing(False, status_msg)
        
        if result_text:
            self.photo_textbox.delete("1.0", tk.END)
            self.photo_textbox.insert("1.0", result_text)
            self.tabview.set("📊 Danh Sách Ảnh & Điểm Số")

        if report_text:
            self.report_textbox.delete("1.0", tk.END)
            self.report_textbox.insert("1.0", report_text)

if __name__ == "__main__":
    app = CanonAIStudioApp()
    app.mainloop()
