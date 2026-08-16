"""
src/gui/sidebar.py - Sidebar điều hướng & Tùy chọn Curation (Chuẩn VisionCurator AI UI Theme)
"""

import tkinter as tk
from tkinter import filedialog
import customtkinter as ctk

class SidebarFrame(ctk.CTkFrame):
    def __init__(self, master, on_browse_dir=None, on_filter_change=None, on_run_full_analysis=None, on_export_filtered=None):
        super().__init__(master, width=280, corner_radius=0, fg_color="#0B1120")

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

        self.grid_rowconfigure(22, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # 1. App Branding & Logo
        logo_frame = ctk.CTkFrame(self, fg_color="transparent")
        logo_frame.grid(row=0, column=0, padx=16, pady=(16, 6), sticky="ew")

        logo_label = ctk.CTkLabel(
            logo_frame, 
            text="⚡ VisionCurator AI", 
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#22D3EE"
        )
        logo_label.pack(anchor="w")

        subtitle_label = ctk.CTkLabel(
            logo_frame, 
            text="Canon 5D Mark II Photo Studio", 
            font=ctk.CTkFont(size=11),
            text_color="#64748B"
        )
        subtitle_label.pack(anchor="w")

        separator1 = ctk.CTkFrame(self, height=1, fg_color="#1E293B")
        separator1.grid(row=1, column=0, sticky="ew", padx=16, pady=8)

        # 2. Navigation Items (Matching Image Mockup)
        nav_label = ctk.CTkLabel(self, text="NAVIGATE", font=ctk.CTkFont(size=10, weight="bold"), text_color="#64748B")
        nav_label.grid(row=2, column=0, padx=16, pady=(4, 4), sticky="w")

        self.btn_nav_dashboard = ctk.CTkButton(
            self, text="🏠  Dashboard", anchor="w", fg_color="transparent", 
            hover_color="#1E293B", text_color="#E2E8F0", height=32, corner_radius=6
        )
        self.btn_nav_dashboard.grid(row=3, column=0, padx=12, pady=2, sticky="ew")

        self.btn_nav_stage1 = ctk.CTkButton(
            self, text="⚡  Stage 1: Technical Pass", anchor="w", fg_color="#0F766E", 
            hover_color="#0D9488", text_color="#22D3EE", height=32, corner_radius=6, font=ctk.CTkFont(weight="bold")
        )
        self.btn_nav_stage1.grid(row=4, column=0, padx=12, pady=2, sticky="ew")

        self.btn_nav_stage2 = ctk.CTkButton(
            self, text="🎨  Stage 2: AI Vision Review", anchor="w", fg_color="transparent", 
            hover_color="#1E293B", text_color="#E2E8F0", height=32, corner_radius=6
        )
        self.btn_nav_stage2.grid(row=5, column=0, padx=12, pady=2, sticky="ew")

        self.btn_nav_selected = ctk.CTkButton(
            self, text="📥  ImageSelected", anchor="w", fg_color="transparent", 
            hover_color="#1E293B", text_color="#E2E8F0", height=32, corner_radius=6
        )
        self.btn_nav_selected.grid(row=6, column=0, padx=12, pady=2, sticky="ew")

        self.btn_nav_aiselect = ctk.CTkButton(
            self, text="✨  AISelect  [New]", anchor="w", fg_color="transparent", 
            hover_color="#1E293B", text_color="#A855F7", height=32, corner_radius=6, font=ctk.CTkFont(weight="bold")
        )
        self.btn_nav_aiselect.grid(row=7, column=0, padx=12, pady=2, sticky="ew")

        self.btn_nav_trash = ctk.CTkButton(
            self, text="🗑️  TrashQuarantine", anchor="w", fg_color="transparent", 
            hover_color="#1E293B", text_color="#F43F5E", height=32, corner_radius=6
        )
        self.btn_nav_trash.grid(row=8, column=0, padx=12, pady=2, sticky="ew")

        separator2 = ctk.CTkFrame(self, height=1, fg_color="#1E293B")
        separator2.grid(row=9, column=0, sticky="ew", padx=16, pady=10)

        # 3. Source Folder Controls
        dir_label = ctk.CTkLabel(self, text="📁 Thư Mục Ảnh Gốc:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#CBD5E1")
        dir_label.grid(row=10, column=0, padx=16, pady=(2, 2), sticky="w")

        self.dir_entry = ctk.CTkEntry(self, placeholder_text="Đường dẫn thư mục...", fg_color="#1E293B", border_color="#334155")
        self.dir_entry.grid(row=11, column=0, padx=16, pady=2, sticky="ew")
        self.dir_entry.insert(0, r"d:\Canon 5D2\2026_08_02")

        browse_btn = ctk.CTkButton(
            self, 
            text="🔍 Chọn Thư Mục Disk", 
            command=self._handle_browse,
            fg_color="#1E293B", 
            hover_color="#334155",
            text_color="#94A3B8",
            height=28
        )
        browse_btn.grid(row=12, column=0, padx=16, pady=4, sticky="ew")

        # 1-Click Run Analysis Button (Cyan Accent)
        self.btn_analyze = ctk.CTkButton(
            self, 
            text="⚡ BẮT ĐẦU PHÂN TÍCH TỔNG THỂ\n(Laplacian, EXIF, TQI & AI Vision)", 
            command=self._handle_analysis,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#06B6D4", 
            hover_color="#0891B2",
            text_color="#0F172A",
            height=42,
            corner_radius=8
        )
        self.btn_analyze.grid(row=13, column=0, padx=16, pady=(10, 10), sticky="ew")

        separator3 = ctk.CTkFrame(self, height=1, fg_color="#1E293B")
        separator3.grid(row=14, column=0, sticky="ew", padx=16, pady=4)

        # 4. Filters & Export Options
        filter_title = ctk.CTkLabel(self, text="📤 Tùy Chọn Xuất Ảnh:", font=ctk.CTkFont(weight="bold", size=12), text_color="#38BDF8")
        filter_title.grid(row=15, column=0, padx=16, pady=(4, 2), sticky="w")

        self.stars_dropdown = ctk.CTkOptionMenu(
            self,
            values=["Tất cả sao", ">= ★3 Sao", ">= ★4 Sao", "chỉ ★5 Sao"],
            variable=self.min_stars_val,
            fg_color="#1E293B",
            button_color="#334155"
        )
        self.stars_dropdown.grid(row=16, column=0, padx=16, pady=3, sticky="ew")

        self.tqi_dropdown = ctk.CTkOptionMenu(
            self,
            values=["TQI >= 50", "TQI >= 65", "TQI >= 75", "TQI >= 85"],
            variable=self.min_tqi_val,
            fg_color="#1E293B",
            button_color="#334155"
        )
        self.tqi_dropdown.grid(row=17, column=0, padx=16, pady=3, sticky="ew")

        # Export Button (Emerald Accent)
        self.btn_export = ctk.CTkButton(
            self,
            text="🚀 Xuất Ảnh Đạt Chuẩn",
            command=self._handle_export,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#10B981",
            hover_color="#059669",
            height=34,
            corner_radius=6
        )
        self.btn_export.grid(row=18, column=0, padx=16, pady=(8, 16), sticky="ew")

    def _handle_browse(self):
        selected = filedialog.askdirectory(title="Chọn Thư Mục Ảnh Gốc")
        if selected:
            self.dir_entry.delete(0, tk.END)
            self.dir_entry.insert(0, selected)
            if self.on_browse_dir:
                self.on_browse_dir(selected)

    def _handle_analysis(self):
        if self.on_run_full_analysis:
            self.on_run_full_analysis(self.dir_entry.get())

    def _handle_export(self):
        if self.on_export_filtered:
            self.on_export_filtered()
