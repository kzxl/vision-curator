"""
src/gui/preview_panel.py - Inspector Panel Component (English UI - Lazy Load & Async Inspection)
"""

import os
from PIL import Image
import customtkinter as ctk
from src.gui.histogram_widget import HistogramWidget

class PreviewPanel(ctk.CTkFrame):
    def __init__(self, master, on_delete_photo=None):
        super().__init__(master, corner_radius=12, fg_color="#1E293B")

        self.on_delete_photo = on_delete_photo
        self.current_base_name = None

        self.grid_rowconfigure(4, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # 1. Header Frame
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))
        self.header_frame.grid_columnconfigure(0, weight=1)

        self.title_preview = ctk.CTkLabel(
            self.header_frame, 
            text="🖼️ Live Preview & AI Inspection", 
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#F8FAFC"
        )
        self.title_preview.grid(row=0, column=0, sticky="w")

        self.delete_btn = ctk.CTkButton(
            self.header_frame,
            text="🗑️ Move to Trash",
            command=self._handle_delete,
            fg_color="#EF4444",
            hover_color="#DC2626",
            width=130,
            height=26,
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=6
        )
        self.delete_btn.grid(row=0, column=1, sticky="e")

        # 2. Main Live Image Container
        self.image_container = ctk.CTkFrame(self, fg_color="#0F172A", height=280, corner_radius=8)
        self.image_container.grid(row=1, column=0, sticky="nsew", padx=12, pady=4)
        self.image_container.grid_rowconfigure(0, weight=1)
        self.image_container.grid_columnconfigure(0, weight=1)

        self.preview_label = ctk.CTkLabel(
            self.image_container, 
            text="👉 Select a photo from the left list to inspect\nor start AI Vision analysis", 
            text_color="#64748B"
        )
        self.preview_label.grid(row=0, column=0, padx=10, pady=5)

        # 3. Live RGB Histogram Widget
        self.histogram_widget = HistogramWidget(self, width=380, height=95)
        self.histogram_widget.grid(row=2, column=0, sticky="ew", padx=12, pady=4)

        # 4. Exposure Meter & EXIF Indicator Bar
        self.exposure_frame = ctk.CTkFrame(self, fg_color="#0F172A", corner_radius=8)
        self.exposure_frame.grid(row=3, column=0, sticky="ew", padx=12, pady=4)
        self.exposure_frame.grid_columnconfigure(1, weight=1)

        exp_label = ctk.CTkLabel(
            self.exposure_frame, 
            text="Exposure Meter:", 
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#94A3B8"
        )
        exp_label.grid(row=0, column=0, padx=10, pady=4, sticky="w")

        self.exp_slider = ctk.CTkSlider(
            self.exposure_frame, 
            from_=-3.0, 
            to=3.0, 
            number_of_steps=60, 
            fg_color="#334155", 
            progress_color="#06B6D4",
            button_color="#22D3EE"
        )
        self.exp_slider.set(0)
        self.exp_slider.grid(row=0, column=1, padx=10, pady=4, sticky="ew")

        self.exif_bar = ctk.CTkLabel(
            self.exposure_frame, 
            text="f/5.6   1/320s   ISO 400   24mm", 
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#22D3EE"
        )
        self.exif_bar.grid(row=1, column=0, columnspan=2, padx=10, pady=(0, 4))

        # 5. Details & AI Selection Notes Box
        self.details_textbox = ctk.CTkTextbox(self, font=ctk.CTkFont(family="Consolas", size=11), fg_color="#0F172A", text_color="#E2E8F0")
        self.details_textbox.grid(row=4, column=0, sticky="nsew", padx=12, pady=(4, 10))
        self.details_textbox.insert("1.0", "💡 Select any photo to display TQI metrics, EXIF info, dHash duplicate grouping & AI Vision Critique...\n")

        self.current_ctk_image = None

    def _handle_delete(self):
        if self.current_base_name and self.on_delete_photo:
            self.on_delete_photo(self.current_base_name)

    def render_image(self, image_path, base_name=None):
        """Render photo immediately on main UI thread for 0ms delay"""
        if base_name:
            self.current_base_name = base_name

        if not os.path.exists(image_path):
            self.preview_label.configure(image=None, text="❌ Image file not found!")
            return

        try:
            pil_img = Image.open(image_path)
            pil_img.thumbnail((440, 270))
            
            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
            self.preview_label.configure(image=ctk_img, text="")
            self.current_ctk_image = ctk_img

            self.histogram_widget.draw_histogram(image_path)
        except Exception as e:
            self.preview_label.configure(image=None, text=f"❌ Image loading error: {e}")

    def set_analyzing_state(self, base_name):
        """Displays instant loading state while background AI analysis runs"""
        loading_text = f"📸 FILE: {base_name}.JPG (RAW+JPG Pair)\n"
        loading_text += f"--------------------------------------------------\n"
        loading_text += f"⏳ ANALYZING AI VISION & EXIF METRICS...\n"
        loading_text += f"   [ ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ 100% ]\n"
        loading_text += f"   Evaluating Laplacian sharpness, NIMA aesthetic score & composition...\n"

        self.details_textbox.delete("1.0", "end")
        self.details_textbox.insert("1.0", loading_text)
        self.exif_bar.configure(text="⏳ Reading EXIF & Exposure Meter...")

    def update_details(self, details_text, exif_text=None):
        """Safely updates details textbox and EXIF bar upon async completion"""
        self.details_textbox.delete("1.0", "end")
        self.details_textbox.insert("1.0", details_text)
        if exif_text:
            self.exif_bar.configure(text=exif_text)

    def update_processing_image_realtime(self, current_idx, total_count, image_path, critique_info=None):
        file_name = os.path.basename(image_path)
        self.title_preview.configure(text=f"🔄 Processing: {file_name} ({current_idx}/{total_count})")
        self.render_image(image_path)

        if critique_info:
            self.details_textbox.delete("1.0", "end")
            self.details_textbox.insert("1.0", critique_info)
