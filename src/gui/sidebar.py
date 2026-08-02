"""
src/gui/sidebar.py - Thanh Sidebar trái: 1-Nút Phân Tích Tổng Thể & Cụm Tùy Chọn Xuất Ảnh Theo Tiêu Chí
"""

import tkinter as tk
from tkinter import filedialog
import customtkinter as ctk

class SidebarFrame(ctk.CTkFrame):
    def __init__(self, master, on_browse_dir=None, on_filter_change=None, on_run_full_analysis=None, on_export_filtered=None):
        super().__init__(master, width=300, corner_radius=0)

        self.on_browse_dir = on_browse_dir
        self.on_filter_change = on_filter_change
        self.on_run_full_analysis = on_run_full_analysis
        self.on_export_filtered = on_export_filtered

        self.is_dry_run = tk.BooleanVar(value=False)
        self.threshold_val = tk.IntVar(value=6)
        self.filter_status_val = tk.StringVar(value="Tất cả")
        self.export_mode_val = tk.StringVar(value="📋 Copy (Sao chép)")
        self.min_stars_val = tk.StringVar(value=">= ★4 Sao")
        self.min_tqi_val = tk.StringVar(value="TQI >= 65")
        self.category_export_val = tk.StringVar(value="Tất cả thể loại")

        self.grid_rowconfigure(18, weight=1)

        # Title Logo
        logo_label = ctk.CTkLabel(
            self, 
            text="📷 Canon 5D M2 AI Studio", 
            font=ctk.CTkFont(size=18, weight="bold")
        )
        logo_label.grid(row=0, column=0, padx=20, pady=(15, 2))

        subtitle_label = ctk.CTkLabel(
            self, 
            text="Hệ Thống Phân Tích & Tuyển Chọn Tự Động", 
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 8))

        separator1 = ctk.CTkFrame(self, height=2, fg_color="gray30")
        separator1.grid(row=2, column=0, sticky="ew", padx=15, pady=2)

        # ---------------- 1. KHUNG CHỌN THƯ MỤC & NÚT PHÂN TÍCH 1-CLICK ----------------
        dir_label = ctk.CTkLabel(self, text="📁 Thư Mục Ảnh Gốc:", font=ctk.CTkFont(weight="bold"))
        dir_label.grid(row=3, column=0, padx=20, pady=(6, 2), sticky="w")

        self.dir_entry = ctk.CTkEntry(self, placeholder_text="Đường dẫn thư mục...")
        self.dir_entry.grid(row=4, column=0, padx=20, pady=2, sticky="ew")
        self.dir_entry.insert(0, r"d:\Canon 5D2\2026_08_02")

        browse_btn = ctk.CTkButton(
            self, 
            text="🔍 Chọn Thư Mục Disk", 
            command=self._handle_browse,
            fg_color="#1F2937", 
            hover_color="#374151",
            height=28
        )
        browse_btn.grid(row=5, column=0, padx=20, pady=4, sticky="ew")

        # NÚT BẤM 1-CLICK PHÂN TÍCH TỔNG THỂ DUY NHẤT
        self.btn_analyze = ctk.CTkButton(
            self, 
            text="⚡ BẮT ĐẦU PHÂN TÍCH TỔNG THỂ\n(Laplacian, EXIF, TQI & AI Vision)", 
            command=self._handle_analysis,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#10B981", 
            hover_color="#059669",
            height=44
        )
        self.btn_analyze.grid(row=6, column=0, padx=20, pady=(8, 10), sticky="ew")

        separator2 = ctk.CTkFrame(self, height=2, fg_color="gray30")
        separator2.grid(row=7, column=0, sticky="ew", padx=15, pady=2)

        # ---------------- 2. CỤM TIÊU CHÍ XUẤT ÁNH THEO NỘI DUNG ----------------
        export_title = ctk.CTkLabel(self, text="📤 Cụm Tùy Chọn Xuất Ảnh:", font=ctk.CTkFont(weight="bold", size=13), text_color="#3B82F6")
        export_title.grid(row=8, column=0, padx=20, pady=(6, 2), sticky="w")

        # Tiêu chí Sao
        stars_label = ctk.CTkLabel(self, text="⭐ Mức Đánh Giá Sao:")
        stars_label.grid(row=9, column=0, padx=20, pady=(2, 0), sticky="w")
        self.stars_dropdown = ctk.CTkOptionMenu(
            self,
            values=["Tất cả sao", ">= ★3 Sao", ">= ★4 Sao", "chỉ ★5 Sao"],
            variable=self.min_stars_val
        )
        self.stars_dropdown.grid(row=10, column=0, padx=20, pady=2, sticky="ew")

        # Ngưỡng TQI
        tqi_label = ctk.CTkLabel(self, text="🌟 Điểm Kỹ Thuật TQI:")
        tqi_label.grid(row=11, column=0, padx=20, pady=(2, 0), sticky="w")
        self.tqi_dropdown = ctk.CTkOptionMenu(
            self,
            values=["TQI >= 50", "TQI >= 65", "TQI >= 75", "TQI >= 85"],
            variable=self.min_tqi_val
        )
        self.tqi_dropdown.grid(row=12, column=0, padx=20, pady=2, sticky="ew")

        # Lọc Thể loại AI
        cat_label = ctk.CTkLabel(self, text="🤖 Lọc Thể Loaị AI:")
        cat_label.grid(row=13, column=0, padx=20, pady=(2, 0), sticky="w")
        self.cat_dropdown = ctk.CTkOptionMenu(
            self,
            values=["Tất cả thể loại", "🌸 Chỉ Hoa & Thực vật", "👤 Chỉ Chân dung", "🐾 Chỉ Thú cưng", "🏛️ Chỉ Tĩnh vật"],
            variable=self.category_export_val
        )
        self.cat_dropdown.grid(row=14, column=0, padx=20, pady=2, sticky="ew")

        # Chế độ Copy / Move
        mode_label = ctk.CTkLabel(self, text="📦 Mode Xuất File:")
        mode_label.grid(row=15, column=0, padx=20, pady=(2, 0), sticky="w")
        self.mode_dropdown = ctk.CTkOptionMenu(
            self,
            values=["📋 Copy (Sao chép)", "🚚 Move (Di chuyển file)"],
            variable=self.export_mode_val
        )
        self.mode_dropdown.grid(row=16, column=0, padx=20, pady=2, sticky="ew")

        # NÚT XUẤT THỰC THI THEO BỘ LỌC
        self.btn_export = ctk.CTkButton(
            self, 
            text="📤 XUẤT ÁNH THEO BỘ LỌC ĐÃ CHỌN", 
            command=self._handle_export,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#3B82F6", 
            hover_color="#2563EB",
            height=38
        )
        self.btn_export.grid(row=17, column=0, padx=20, pady=(10, 15), sticky="ew")

    def _handle_browse(self):
        chosen = filedialog.askdirectory(initialdir=self.dir_entry.get())
        if chosen:
            self.dir_entry.delete(0, tk.END)
            self.dir_entry.insert(0, chosen)
            if self.on_browse_dir:
                self.on_browse_dir(chosen)

    def _handle_analysis(self):
        if self.on_run_full_analysis:
            self.on_run_full_analysis()

    def _handle_export(self):
        if self.on_export_filtered:
            self.on_export_filtered()

    def set_processing_state(self, is_processing):
        state = "disabled" if is_processing else "normal"
        self.btn_analyze.configure(state=state)
        self.btn_export.configure(state=state)
