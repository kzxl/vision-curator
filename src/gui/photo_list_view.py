"""
src/gui/photo_list_view.py - Component hiển thị bảng danh sách ảnh với Treeview (Chuẩn VisionCurator AI UI Theme)
"""

import tkinter as tk
from tkinter import ttk
import customtkinter as ctk

class PhotoListView(ctk.CTkFrame):
    def __init__(self, master, on_photo_selected=None):
        super().__init__(master, corner_radius=12, fg_color="#1E293B")

        self.on_photo_selected = on_photo_selected
        self.item_map = {}  # Map baseName -> tree item id

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.grid(row=0, column=0, padx=12, pady=(10, 4), sticky="ew")
        title_frame.grid_columnconfigure(0, weight=1)

        title_list = ctk.CTkLabel(
            title_frame, 
            text="📊 Danh Sách Ảnh & Chỉ Số Kỹ Thuật TQI", 
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#F8FAFC"
        )
        title_list.grid(row=0, column=0, sticky="w")

        # Treeview styling (Matching Dark Obsidian Slate Theme)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview", 
            background="#0F172A", 
            foreground="#F8FAFC", 
            fieldbackground="#0F172A", 
            rowheight=32,
            font=("Segoe UI", 10)
        )
        style.configure(
            "Treeview.Heading", 
            background="#1E293B", 
            foreground="#22D3EE", 
            font=("Segoe UI", 10, "bold")
        )
        style.map("Treeview", background=[("selected", "#0891B2")], foreground=[("selected", "#FFFFFF")])

        columns = ("STT", "TênFile", "TrạngThái", "TQI", "ĐộNét", "EXIF", "Sao")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", selectmode="browse")

        self.tree.heading("STT", text="STT")
        self.tree.heading("TênFile", text="Tên Tập Tin")
        self.tree.heading("TrạngThái", text="Trạng Thái Chọn")
        self.tree.heading("TQI", text="TQI (0-100)")
        self.tree.heading("ĐộNét", text="Độ Nét Focal")
        self.tree.heading("EXIF", text="Khẩu / Tốc / ISO / Focal")
        self.tree.heading("Sao", text="Đánh Giá")

        self.tree.column("STT", width=35, anchor="center")
        self.tree.column("TênFile", width=105, anchor="w")
        self.tree.column("TrạngThái", width=125, anchor="center")
        self.tree.column("TQI", width=75, anchor="center")
        self.tree.column("ĐộNét", width=70, anchor="center")
        self.tree.column("EXIF", width=155, anchor="w")
        self.tree.column("Sao", width=65, anchor="center")

        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.grid(row=1, column=0, sticky="nsew", padx=(12, 0), pady=(0, 10))
        scrollbar.grid(row=1, column=1, sticky="ns", padx=(0, 12), pady=(0, 10))

        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _on_select(self, event):
        if self.on_photo_selected:
            selected_items = self.tree.selection()
            if selected_items:
                item = self.tree.item(selected_items[0])
                values = item.get("values")
                if values and len(values) > 1:
                    base_name = values[1].replace(".JPG", "").replace(".JPEG", "").strip()
                    self.on_photo_selected(base_name)

    def populate(self, photos_data, filter_choice="Tất cả"):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.item_map.clear()

        for photo in photos_data:
            base_name = photo["baseName"]
            status = photo["status"]

            if "AISelect" in filter_choice and "AISelect" not in status:
                continue
            if "ImageSelected" in filter_choice and "ImageSelected" not in status:
                continue
            if "Chưa chọn" in filter_choice and "Chưa chọn" not in status:
                continue

            analysis = photo.get("analysis")
            exif = photo.get("exif") or (analysis.get("exif") if analysis else {})

            if exif and exif.get("aperture") != "N/A":
                exif_str = f"{exif.get('aperture', '')} | {exif.get('shutterSpeed', '')} | ISO {exif.get('iso', '')}"
                if exif.get("focalLength") and exif.get("focalLength") != "N/A":
                    exif_str += f" | {exif.get('focalLength')}"
            else:
                exif_str = "Chưa có EXIF"

            if analysis:
                tqi = f"{analysis.get('tqi', 70)}/100"
                sharpness = analysis.get("effectiveSharpness", analysis.get("sharpnessScore", 0))
                stars = "★" * analysis.get("stars", 3)
            else:
                tqi = "Chưa đo"
                sharpness = "N/A"
                stars = "★★★"

            row_id = self.tree.insert("", "end", values=(
                photo["stt"],
                f"{base_name}.JPG",
                status,
                tqi,
                sharpness,
                exif_str,
                stars
            ))

            self.item_map[base_name] = row_id

    def update_photo_row(self, base_name, analysis, exif, status):
        if base_name in self.item_map:
            item_id = self.item_map[base_name]
            current_vals = list(self.tree.item(item_id).get("values", []))
            
            exif_str = f"{exif.get('aperture', 'f/4')} | {exif.get('shutterSpeed', '1/160s')} | ISO {exif.get('iso', '100')}"
            if exif.get("focalLength") and exif.get("focalLength") != "N/A":
                exif_str += f" | {exif.get('focalLength')}"

            tqi = f"{analysis.get('tqi', 70)}/100"
            sharpness = analysis.get("effectiveSharpness", analysis.get("sharpnessScore", 0))
            stars = "★" * analysis.get("stars", 3)

            current_vals[2] = status
            current_vals[3] = tqi
            current_vals[4] = sharpness
            current_vals[5] = exif_str
            current_vals[6] = stars

            self.tree.item(item_id, values=current_vals)
