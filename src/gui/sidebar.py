"""
src/gui/sidebar.py - Sidebar navigation & Curation options (Interactive Navigation)
"""

import os
import tkinter as tk
from tkinter import filedialog
import customtkinter as ctk

from src.core import config

class SidebarFrame(ctk.CTkFrame):
    def __init__(self, master, on_browse_dir=None, on_filter_change=None, on_run_full_analysis=None, on_export_filtered=None, on_nav_section=None):
        super().__init__(master, width=280, corner_radius=0, fg_color="#0B1120")

        self.on_browse_dir = on_browse_dir
        self.on_filter_change = on_filter_change
        self.on_run_full_analysis = on_run_full_analysis
        self.on_export_filtered = on_export_filtered
        self.on_nav_section = on_nav_section

        self.is_dry_run = tk.BooleanVar(value=False)
        self.threshold_val = tk.IntVar(value=6)
        self.filter_status_val = tk.StringVar(value="All Photos")
        self.export_mode_val = tk.StringVar(value="📋 Copy Mode")
        self.min_stars_val = tk.StringVar(value="All Ratings")
        self.min_tqi_val = tk.StringVar(value="All TQI")
        self.category_export_val = tk.StringVar(value="All Categories")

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

        # 2. Navigation Items
        nav_label = ctk.CTkLabel(self, text="NAVIGATE", font=ctk.CTkFont(size=10, weight="bold"), text_color="#64748B")
        nav_label.grid(row=2, column=0, padx=16, pady=(4, 4), sticky="w")

        self.nav_buttons = {}

        self.btn_nav_dashboard = ctk.CTkButton(
            self, text="🏠  Dashboard (All Photos)", anchor="w", fg_color="transparent", 
            hover_color="#1E293B", text_color="#E2E8F0", height=32, corner_radius=6,
            command=lambda: self._handle_nav("dashboard")
        )
        self.btn_nav_dashboard.grid(row=3, column=0, padx=12, pady=2, sticky="ew")
        self.nav_buttons["dashboard"] = self.btn_nav_dashboard

        self.btn_nav_stage1 = ctk.CTkButton(
            self, text="⚡  Stage 1: Technical Pass", anchor="w", fg_color="#0F766E", 
            hover_color="#0D9488", text_color="#22D3EE", height=32, corner_radius=6, font=ctk.CTkFont(weight="bold"),
            command=lambda: self._handle_nav("stage1")
        )
        self.btn_nav_stage1.grid(row=4, column=0, padx=12, pady=2, sticky="ew")
        self.nav_buttons["stage1"] = self.btn_nav_stage1

        self.btn_nav_stage2 = ctk.CTkButton(
            self, text="🎨  Stage 2: AI Vision Review", anchor="w", fg_color="transparent", 
            hover_color="#1E293B", text_color="#E2E8F0", height=32, corner_radius=6,
            command=lambda: self._handle_nav("stage2")
        )
        self.btn_nav_stage2.grid(row=5, column=0, padx=12, pady=2, sticky="ew")
        self.nav_buttons["stage2"] = self.btn_nav_stage2

        self.btn_nav_selected = ctk.CTkButton(
            self, text="📥  ImageSelected Folder", anchor="w", fg_color="transparent", 
            hover_color="#1E293B", text_color="#10B981", height=32, corner_radius=6,
            command=lambda: self._handle_nav("imageselected")
        )
        self.btn_nav_selected.grid(row=6, column=0, padx=12, pady=2, sticky="ew")
        self.nav_buttons["imageselected"] = self.btn_nav_selected

        self.btn_nav_aiselect = ctk.CTkButton(
            self, text="✨  AISelect Top Picks", anchor="w", fg_color="transparent", 
            hover_color="#1E293B", text_color="#A855F7", height=32, corner_radius=6, font=ctk.CTkFont(weight="bold"),
            command=lambda: self._handle_nav("aiselect")
        )
        self.btn_nav_aiselect.grid(row=7, column=0, padx=12, pady=2, sticky="ew")
        self.nav_buttons["aiselect"] = self.btn_nav_aiselect

        self.btn_nav_trash = ctk.CTkButton(
            self, text="🗑️  TrashQuarantine", anchor="w", fg_color="transparent", 
            hover_color="#1E293B", text_color="#F43F5E", height=32, corner_radius=6,
            command=lambda: self._handle_nav("trash")
        )
        self.btn_nav_trash.grid(row=8, column=0, padx=12, pady=2, sticky="ew")
        self.nav_buttons["trash"] = self.btn_nav_trash

        separator2 = ctk.CTkFrame(self, height=1, fg_color="#1E293B")
        separator2.grid(row=9, column=0, sticky="ew", padx=16, pady=10)

        # 3. Source Folder Controls
        dir_label = ctk.CTkLabel(self, text="📁 Source Image Directory:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#CBD5E1")
        dir_label.grid(row=10, column=0, padx=16, pady=(2, 2), sticky="w")

        self.dir_entry = ctk.CTkEntry(self, placeholder_text="Folder path...", fg_color="#1E293B", border_color="#334155")
        self.dir_entry.grid(row=11, column=0, padx=16, pady=2, sticky="ew")
        self.dir_entry.insert(0, config.default_source_dir())
        self.dir_entry.bind("<Return>", lambda e: self._handle_dir_enter())

        browse_btn = ctk.CTkButton(
            self, 
            text="🔍 Browse Folder", 
            command=self._handle_browse,
            fg_color="#1E293B", 
            hover_color="#334155",
            text_color="#94A3B8",
            height=28
        )
        browse_btn.grid(row=12, column=0, padx=16, pady=4, sticky="ew")

        # 1-Click Run Analysis Button
        self.btn_analyze = ctk.CTkButton(
            self, 
            text="⚡ START FULL AI ANALYSIS\n(Laplacian, EXIF, TQI & AI Vision)", 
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
        filter_title = ctk.CTkLabel(self, text="📤 Export Options:", font=ctk.CTkFont(weight="bold", size=12), text_color="#38BDF8")
        filter_title.grid(row=15, column=0, padx=16, pady=(4, 2), sticky="w")

        self.stars_dropdown = ctk.CTkOptionMenu(
            self,
            values=["All Ratings", ">= ★3 Stars", ">= ★4 Stars", "Only ★5 Stars"],
            variable=self.min_stars_val,
            fg_color="#1E293B",
            button_color="#334155",
            command=self._on_filter_dropdown_change
        )
        self.stars_dropdown.grid(row=16, column=0, padx=16, pady=3, sticky="ew")

        self.tqi_dropdown = ctk.CTkOptionMenu(
            self,
            values=["All TQI", "TQI >= 50", "TQI >= 65", "TQI >= 75", "TQI >= 85"],
            variable=self.min_tqi_val,
            fg_color="#1E293B",
            button_color="#334155",
            command=self._on_filter_dropdown_change
        )
        self.tqi_dropdown.grid(row=17, column=0, padx=16, pady=3, sticky="ew")

        # Export Button
        self.btn_export = ctk.CTkButton(
            self,
            text="🚀 Export Qualified Photos",
            command=self._handle_export,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#10B981",
            hover_color="#059669",
            height=34,
            corner_radius=6
        )
        self.btn_export.grid(row=18, column=0, padx=16, pady=(8, 16), sticky="ew")

    def _on_filter_dropdown_change(self, *args):
        if self.on_filter_change:
            self.on_filter_change()

    def get_filter_criteria(self):
        return {
            "status": self.filter_status_val.get(),
            "min_stars": self.min_stars_val.get(),
            "min_tqi": self.min_tqi_val.get()
        }

    def _handle_nav(self, section_name):
        # Update button highlights
        for key, btn in self.nav_buttons.items():
            if key == section_name:
                btn.configure(fg_color="#0F766E", text_color="#22D3EE")
            else:
                btn.configure(fg_color="transparent", text_color="#E2E8F0")

        if self.on_nav_section:
            self.on_nav_section(section_name)

    def set_directory_path(self, path):
        self.dir_entry.delete(0, tk.END)
        self.dir_entry.insert(0, path)

    def _handle_dir_enter(self):
        target = self.dir_entry.get().strip()
        if os.path.exists(target) and self.on_browse_dir:
            self.on_browse_dir(target)

    def _handle_browse(self):
        selected = filedialog.askdirectory(title="Select Source Image Directory")
        if selected:
            self.set_directory_path(selected)
            if self.on_browse_dir:
                self.on_browse_dir(selected)

    def _handle_analysis(self):
        if self.on_run_full_analysis:
            self.on_run_full_analysis(self.dir_entry.get())

    def _handle_export(self):
        if self.on_export_filtered:
            self.on_export_filtered()
