import os
import threading
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
from src.core import formats
from src.core.thumbnail_manager import get_or_create_thumbnail

class PhotoListView(ctk.CTkFrame):
    def __init__(self, master, on_photo_selected=None):
        super().__init__(master, corner_radius=12, fg_color="#1E293B")

        self.on_photo_selected = on_photo_selected
        self.item_map = {}          # baseName -> tree item id
        self.card_map = {}          # baseName -> card frame dict
        self.photos_cache = []      # Store photo objects
        self.current_view_mode = "grid" # "grid" or "list"
        self.selected_base_name = None
        self.ctk_images_cache = {}  # Retain references to PIL/CTk images
        self.thumb_executor = ThreadPoolExecutor(max_workers=6)
        self.render_generation_id = 0

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # 1. Header Toolbar with Title & View Mode Toggle Buttons
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.grid(row=0, column=0, padx=12, pady=(10, 4), sticky="ew")
        title_frame.grid_columnconfigure(0, weight=1)

        self.title_list = ctk.CTkLabel(
            title_frame, 
            text="📊 Photo Gallery & Visual Curation", 
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#F8FAFC"
        )
        self.title_list.grid(row=0, column=0, sticky="w")

        # View Mode Toggle Segmented Control Buttons (Matching Mockup Icons)
        self.toggle_frame = ctk.CTkFrame(title_frame, fg_color="#0F172A", corner_radius=8)
        self.toggle_frame.grid(row=0, column=1, sticky="e")

        self.btn_grid_mode = ctk.CTkButton(
            self.toggle_frame,
            text="田 Grid",
            width=65,
            height=26,
            fg_color="#06B6D4",
            hover_color="#0891B2",
            text_color="#0F172A",
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=6,
            command=lambda: self.switch_view_mode("grid")
        )
        self.btn_grid_mode.pack(side="left", padx=2, pady=2)

        self.btn_list_mode = ctk.CTkButton(
            self.toggle_frame,
            text="≡ List",
            width=65,
            height=26,
            fg_color="transparent",
            hover_color="#1E293B",
            text_color="#94A3B8",
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=6,
            command=lambda: self.switch_view_mode("list")
        )
        self.btn_list_mode.pack(side="left", padx=2, pady=2)

        # 2. Main Content Container - Scrollable Grid Frame
        self.grid_container = ctk.CTkScrollableFrame(self, fg_color="#0F172A", corner_radius=8)
        self.grid_container.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 10))
        self.grid_container.grid_columnconfigure(0, weight=1)
        self.grid_container.grid_columnconfigure(1, weight=1)
        self.grid_container.grid_columnconfigure(2, weight=1)

        # 3. Treeview Table Container (List View)
        self.table_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.table_frame.grid_rowconfigure(0, weight=1)
        self.table_frame.grid_columnconfigure(0, weight=1)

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

        columns = ("No", "Filename", "Status", "TQI", "Sharpness", "EXIF", "Rating")
        self.tree = ttk.Treeview(self.table_frame, columns=columns, show="headings", selectmode="browse")

        self.tree.heading("No", text="No.")
        self.tree.heading("Filename", text="Filename")
        self.tree.heading("Status", text="Status")
        self.tree.heading("TQI", text="TQI (0-100)")
        self.tree.heading("Sharpness", text="Focal Sharpness")
        self.tree.heading("EXIF", text="Aperture / Shutter / ISO / Focal")
        self.tree.heading("Rating", text="Rating")

        self.tree.column("No", width=35, anchor="center")
        self.tree.column("Filename", width=105, anchor="w")
        self.tree.column("Status", width=125, anchor="center")
        self.tree.column("TQI", width=75, anchor="center")
        self.tree.column("Sharpness", width=70, anchor="center")
        self.tree.column("EXIF", width=155, anchor="w")
        self.tree.column("Rating", width=65, anchor="center")

        scrollbar = ttk.Scrollbar(self.table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

    def switch_view_mode(self, mode):
        """Switch between Visual Grid Thumbnail View and Table List View"""
        self.current_view_mode = mode
        if mode == "grid":
            self.btn_grid_mode.configure(fg_color="#06B6D4", text_color="#0F172A")
            self.btn_list_mode.configure(fg_color="transparent", text_color="#94A3B8")
            self.table_frame.grid_forget()
            self.grid_container.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 10))
        else:
            self.btn_list_mode.configure(fg_color="#06B6D4", text_color="#0F172A")
            self.btn_grid_mode.configure(fg_color="transparent", text_color="#94A3B8")
            self.grid_container.grid_forget()
            self.table_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 10))

    def _on_tree_select(self, event):
        if self.on_photo_selected:
            selected_items = self.tree.selection()
            if selected_items:
                item = self.tree.item(selected_items[0])
                tags = item.get("tags")
                if tags:
                    self._select_photo_card(tags[0])

    def _select_photo_card(self, base_name):
        self.selected_base_name = base_name

        # Highlight card in grid
        for name, card_dict in self.card_map.items():
            frame = card_dict["frame"]
            if name == base_name:
                frame.configure(border_color="#22D3EE", border_width=2)
            else:
                frame.configure(border_color="#334155", border_width=1)

        if self.on_photo_selected:
            self.on_photo_selected(base_name)

    def populate(self, photos_data, filter_choice="All Photos"):
        self.photos_cache = photos_data
        
        # Clear List Treeview
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.item_map.clear()

        # Clear Grid Cards
        for child in self.grid_container.winfo_children():
            child.destroy()
        self.card_map.clear()
        self.ctk_images_cache.clear()

        col_count = 3
        card_idx = 0

        self.render_generation_id += 1
        current_gen = self.render_generation_id

        if isinstance(filter_choice, dict):
            status_filter = filter_choice.get("status", "All Photos")
            stars_filter = filter_choice.get("min_stars", "All Ratings")
            tqi_filter = filter_choice.get("min_tqi", "All TQI")
        else:
            status_filter = filter_choice
            stars_filter = "All Ratings"
            tqi_filter = "All TQI"

        self.filtered_photos = []
        for photo in photos_data:
            base_name = photo["baseName"]
            status = photo["status"]
            analysis = photo.get("analysis")

            if "AISelect" in status_filter and "AISelect" not in status:
                continue
            if "ImageSelected" in status_filter and "ImageSelected" not in status:
                continue
            if "Unselected" in status_filter and "Unselected" not in status:
                continue

            if analysis:
                tqi_val = analysis.get("tqi", 70)
                tqi = f"{tqi_val}/100"
                sharpness = analysis.get("effectiveSharpness", analysis.get("sharpnessScore", 0))
                stars_count = analysis.get("stars", 3)
                stars = "★" * stars_count
            else:
                tqi_val = 0
                tqi = "Pending"
                sharpness = "N/A"
                stars_count = 3
                stars = "★★★"

            # Check Star Rating Filter
            if ">= ★3" in stars_filter and stars_count < 3:
                continue
            if ">= ★4" in stars_filter and stars_count < 4:
                continue
            if "★5" in stars_filter and stars_count < 5:
                continue

            # Check TQI Filter
            if "TQI >= 50" in tqi_filter and tqi_val < 50:
                continue
            if "TQI >= 65" in tqi_filter and tqi_val < 65:
                continue
            if "TQI >= 75" in tqi_filter and tqi_val < 75:
                continue
            if "TQI >= 85" in tqi_filter and tqi_val < 85:
                continue

            self.filtered_photos.append(photo)
            exif = photo.get("exif") or (analysis.get("exif") if analysis else {})
            if exif:
                exif_str = f"{exif.get('aperture', 'f/4')} | {exif.get('shutterSpeed', '1/160s')} | ISO {exif.get('iso', '100')}"
                if exif.get("focalLength") and exif.get("focalLength") != "N/A":
                    exif_str += f" | {exif.get('focalLength')}"
            else:
                exif_str = "f/4 | 1/160s | ISO 100"

            # 1. Populate Treeview
            row_id = self.tree.insert("", "end", tags=(base_name,), values=(
                photo["stt"],
                formats.display_name(base_name, photo.get("previewPath")),
                status,
                tqi,
                sharpness,
                exif_str,
                stars
            ))
            self.item_map[base_name] = row_id

            # 2. Build Grid Card (Matching UI Mockup)
            r = card_idx // col_count
            c = card_idx % col_count

            card = ctk.CTkFrame(
                self.grid_container, 
                corner_radius=10, 
                fg_color="#1E293B", 
                border_color="#334155", 
                border_width=1
            )
            card.grid(row=r, column=c, padx=6, pady=6, sticky="nsew")
            card.grid_columnconfigure(0, weight=1)

            # Top Badge Bar (Status & Tags)
            status_badge_text = "🎨 AISelect" if "AISelect" in status else ("✅ Stage 1" if "ImageSelected" in status else "⚪ Unselected")
            badge_bg = "#8B5CF6" if "AISelect" in status else ("#10B981" if "ImageSelected" in status else "#475569")
            
            top_badge_frame = ctk.CTkFrame(card, fg_color="transparent")
            top_badge_frame.grid(row=0, column=0, padx=6, pady=(6, 2), sticky="ew")
            top_badge_frame.grid_columnconfigure(0, weight=1)

            status_pill = ctk.CTkLabel(
                top_badge_frame,
                text=status_badge_text,
                font=ctk.CTkFont(size=9, weight="bold"),
                fg_color=badge_bg,
                text_color="#FFFFFF",
                corner_radius=4,
                padx=5,
                pady=1
            )
            status_pill.grid(row=0, column=0, sticky="w")

            if stars_count >= 4:
                star_tag = ctk.CTkLabel(
                    top_badge_frame,
                    text="⭐ Best",
                    font=ctk.CTkFont(size=9, weight="bold"),
                    fg_color="#F59E0B",
                    text_color="#0F172A",
                    corner_radius=4,
                    padx=4,
                    pady=1
                )
                star_tag.grid(row=0, column=1, sticky="e")

            # Thumbnail Image Placeholder
            preview_path = photo["previewPath"]
            img_label = ctk.CTkLabel(card, text="🖼️", text_color="#64748B", height=115)
            img_label.grid(row=1, column=0, padx=6, pady=2, sticky="ew")

            # Asynchronous multi-threaded thumbnail fetch
            if base_name in self.ctk_images_cache:
                img_label.configure(image=self.ctk_images_cache[base_name], text="")
            else:
                self.thumb_executor.submit(self._async_load_thumbnail, current_gen, base_name, preview_path, img_label)

            # Badge Bar (Stars & Sharpness Pill)
            badge_frame = ctk.CTkFrame(card, fg_color="transparent")
            badge_frame.grid(row=2, column=0, padx=8, pady=2, sticky="ew")
            badge_frame.grid_columnconfigure(0, weight=1)

            stars_lbl = ctk.CTkLabel(badge_frame, text=stars, font=ctk.CTkFont(size=11, weight="bold"), text_color="#F59E0B")
            stars_lbl.grid(row=0, column=0, sticky="w")

            sharp_color = "#EF4444" if (isinstance(sharpness, (int, float)) and sharpness < 40) else "#06B6D4"
            sharp_pill = ctk.CTkLabel(
                badge_frame, 
                text=f"Sharp: {sharpness}", 
                font=ctk.CTkFont(size=9, weight="bold"),
                fg_color=sharp_color,
                text_color="#FFFFFF" if sharp_color == "#EF4444" else "#0F172A",
                corner_radius=4,
                padx=6,
                pady=1
            )
            sharp_pill.grid(row=0, column=1, sticky="e")

            # Bottom Bar (Filename & Camera)
            bottom_lbl = ctk.CTkLabel(
                card, 
                text=f"📷 {formats.display_name(base_name, photo.get('previewPath'))}", 
                font=ctk.CTkFont(size=10, weight="bold"), 
                text_color="#94A3B8"
            )
            bottom_lbl.grid(row=3, column=0, padx=8, pady=(0, 6), sticky="w")

            # Card Click Events
            for widget in (card, img_label, badge_frame, top_badge_frame, status_pill, stars_lbl, sharp_pill, bottom_lbl):
                widget.bind("<Button-1>", lambda e, b=base_name: self._select_photo_card(b))

            self.card_map[base_name] = {
                "frame": card,
                "sharp_pill": sharp_pill,
                "stars_lbl": stars_lbl
            }

            card_idx += 1

    def get_current_filtered_photos(self):
        return getattr(self, "filtered_photos", self.photos_cache)

    def update_photo_row(self, base_name, analysis, exif, status):
        # Update Treeview List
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

        # Update Grid Card
        if base_name in self.card_map:
            card_dict = self.card_map[base_name]
            sharpness = analysis.get("effectiveSharpness", analysis.get("sharpnessScore", 0))
            stars = "★" * analysis.get("stars", 3)

            card_dict["sharp_pill"].configure(text=f"Sharp: {sharpness}")
            card_dict["stars_lbl"].configure(text=stars)

    def _async_load_thumbnail(self, gen_id, base_name, preview_path, img_label):
        """Worker chạy ngầm trên ThreadPoolExecutor tải thumbnail và bắn về luồng UI chính"""
        try:
            pil_thumb = get_or_create_thumbnail(preview_path)
            if pil_thumb and gen_id == self.render_generation_id:
                def _apply():
                    if gen_id == self.render_generation_id and img_label.winfo_exists():
                        ctk_img = ctk.CTkImage(light_image=pil_thumb, dark_image=pil_thumb, size=pil_thumb.size)
                        self.ctk_images_cache[base_name] = ctk_img
                        img_label.configure(image=ctk_img, text="")
                self.after(0, _apply)
        except Exception:
            pass
