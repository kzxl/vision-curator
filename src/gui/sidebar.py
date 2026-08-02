"""
src/gui/sidebar.py - Thanh Sidebar trái cho ứng dụng CustomTkinter Desktop (hỗ trợ tùy chọn Copy / Move)
"""

import tkinter as tk
from tkinter import filedialog
import customtkinter as ctk

class SidebarFrame(ctk.CTkFrame):
    def __init__(self, master, on_browse_dir=None, on_filter_change=None, on_run_stage1=None, on_run_stage2=None):
        super().__init__(master, width=280, corner_radius=0)

        self.on_browse_dir = on_browse_dir
        self.on_filter_change = on_filter_change
        self.on_run_stage1 = on_run_stage1
        self.on_run_stage2 = on_run_stage2

        self.is_dry_run = tk.BooleanVar(value=True)
        self.threshold_val = tk.IntVar(value=6)
        self.filter_status_val = tk.StringVar(value="Tất cả")
        self.export_mode_val = tk.StringVar(value="📋 Copy (Sao chép)")

        self.grid_rowconfigure(14, weight=1)

        # Title Logo
        logo_label = ctk.CTkLabel(
            self, 
            text="📷 Canon 5D M2 AI Studio", 
            font=ctk.CTkFont(size=18, weight="bold")
        )
        logo_label.grid(row=0, column=0, padx=20, pady=(20, 5))

        subtitle_label = ctk.CTkLabel(
            self, 
            text="Trợ Lý Lọc & AI Vision Nhiếp Ảnh", 
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 10))

        separator = ctk.CTkFrame(self, height=2, fg_color="gray30")
        separator.grid(row=2, column=0, sticky="ew", padx=15, pady=5)

        # Chọn Thư Mục Ảnh
        dir_label = ctk.CTkLabel(self, text="📁 Thư Mục Ảnh Gốc:", font=ctk.CTkFont(weight="bold"))
        dir_label.grid(row=3, column=0, padx=20, pady=(10, 2), sticky="w")

        self.dir_entry = ctk.CTkEntry(self, placeholder_text="Đường dẫn thư mục...")
        self.dir_entry.grid(row=4, column=0, padx=20, pady=5, sticky="ew")
        self.dir_entry.insert(0, r"d:\Canon 5D2\2026_08_02")

        browse_btn = ctk.CTkButton(
            self, 
            text="🔍 Chọn Thư Mục Disk", 
            command=self._handle_browse,
            fg_color="#1F2937", 
            hover_color="#374151"
        )
        browse_btn.grid(row=5, column=0, padx=20, pady=5, sticky="ew")

        # Chế độ Xuất file (Copy vs Move)
        mode_label = ctk.CTkLabel(self, text="📦 Tùy Chọn Xuất File:", font=ctk.CTkFont(weight="bold"))
        mode_label.grid(row=6, column=0, padx=20, pady=(10, 2), sticky="w")

        self.mode_dropdown = ctk.CTkOptionMenu(
            self,
            values=["📋 Copy (Sao chép)", "🚚 Move (Di chuyển file)"],
            variable=self.export_mode_val
        )
        self.mode_dropdown.grid(row=7, column=0, padx=20, pady=5, sticky="ew")

        # Bộ lọc trạng thái tuyển chọn
        filter_label = ctk.CTkLabel(self, text="🏷️ Lọc Trạng Thái Tuyển Chọn:")
        filter_label.grid(row=8, column=0, padx=20, pady=(10, 2), sticky="w")

        self.filter_dropdown = ctk.CTkOptionMenu(
            self,
            values=["Tất cả", "🎨 Chỉ ảnh AISelect", "✅ Chỉ ảnh ImageSelected", "⏳ Chỉ ảnh Chưa chọn"],
            variable=self.filter_status_val,
            command=self._handle_filter
        )
        self.filter_dropdown.grid(row=9, column=0, padx=20, pady=5, sticky="ew")

        # Công tắc Dry-run & Slider dHash
        self.dry_run_switch = ctk.CTkSwitch(
            self, 
            text="Chế độ Mô phỏng (--dry-run)", 
            variable=self.is_dry_run,
            onvalue=True, offvalue=False
        )
        self.dry_run_switch.grid(row=10, column=0, padx=20, pady=(12, 5), sticky="w")

        thresh_label = ctk.CTkLabel(self, text="⚡ Ngưỡng dHash Trùng:")
        thresh_label.grid(row=11, column=0, padx=20, pady=(5, 0), sticky="w")

        self.thresh_slider = ctk.CTkSlider(
            self, 
            from_=1, to=12, 
            number_of_steps=11, 
            variable=self.threshold_val
        )
        self.thresh_slider.grid(row=12, column=0, padx=20, pady=(5, 10), sticky="ew")

        # Nút Thực thi
        self.btn_stage1 = ctk.CTkButton(
            self, 
            text="⚡ [Stage 1] Lọc Kỹ Thuật & EXIF", 
            command=self._handle_stage1,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#10B981", 
            hover_color="#059669",
            height=38
        )
        self.btn_stage1.grid(row=15, column=0, padx=20, pady=8, sticky="ew")

        self.btn_stage2 = ctk.CTkButton(
            self, 
            text="🎨 [Stage 2] AI Vision YOLOv8", 
            command=self._handle_stage2,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#3B82F6", 
            hover_color="#2563EB",
            height=38
        )
        self.btn_stage2.grid(row=16, column=0, padx=20, pady=(0, 20), sticky="ew")

    def _handle_browse(self):
        chosen = filedialog.askdirectory(initialdir=self.dir_entry.get())
        if chosen:
            self.dir_entry.delete(0, tk.END)
            self.dir_entry.insert(0, chosen)
            if self.on_browse_dir:
                self.on_browse_dir(chosen)

    def _handle_filter(self, choice):
        if self.on_filter_change:
            self.on_filter_change(choice)

    def _handle_stage1(self):
        if self.on_run_stage1:
            self.on_run_stage1()

    def _handle_stage2(self):
        if self.on_run_stage2:
            self.on_run_stage2()

    def set_processing_state(self, is_processing):
        state = "disabled" if is_processing else "normal"
        self.btn_stage1.configure(state=state)
        self.btn_stage2.configure(state=state)
