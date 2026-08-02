"""
src/gui/preview_panel.py - Component xem trước ảnh (Live Photo Preview), Histogram RGB & Đánh giá Đa Tiêu Chí Realtime
"""

import os
from PIL import Image
import customtkinter as ctk
from src.gui.histogram_widget import HistogramWidget

class PreviewPanel(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, corner_radius=6)

        self.grid_rowconfigure(3, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Header Title
        self.title_preview = ctk.CTkLabel(
            self, 
            text="🖼️ Live Preview & Real-time AI Viewer", 
            font=ctk.CTkFont(size=15, weight="bold")
        )
        self.title_preview.grid(row=0, column=0, padx=10, pady=5, sticky="w")

        # 1. Khung hiển thị hình ảnh
        self.image_container = ctk.CTkFrame(self, fg_color="#121216", height=240)
        self.image_container.grid(row=1, column=0, sticky="nsew", padx=10, pady=2)
        self.image_container.grid_rowconfigure(0, weight=1)
        self.image_container.grid_columnconfigure(0, weight=1)

        self.preview_label = ctk.CTkLabel(
            self.image_container, 
            text="👉 Chọn một bức ảnh bên trái để xem trước\nhoặc thực thi để xem ảnh đang xử lý realtime", 
            text_color="gray"
        )
        self.preview_label.grid(row=0, column=0, padx=10, pady=5)

        # 2. Histogram RGB Canvas Widget (Lightroom Style)
        self.histogram_widget = HistogramWidget(self, width=340, height=70)
        self.histogram_widget.grid(row=2, column=0, sticky="ew", padx=10, pady=4)

        # 3. Khung Text chứa thông số chi tiết & YOLOv8
        self.details_textbox = ctk.CTkTextbox(self, font=ctk.CTkFont(family="Consolas", size=12))
        self.details_textbox.grid(row=3, column=0, sticky="nsew", padx=10, pady=(4, 10))
        self.details_textbox.insert("1.0", "💡 Chọn bức ảnh bất kỳ để hiển thị chỉ số TQI 0-100, EXIF Canon, Noise, Bokeh & YOLOv8 Nano...\n")

        self.current_ctk_image = None

    def render_image(self, image_path):
        """Tải ảnh, vẽ Histogram RGB và hiển thị Thumbnail"""
        if not os.path.exists(image_path):
            self.preview_label.configure(image=None, text="❌ File ảnh không tồn tại!")
            return

        try:
            pil_img = Image.open(image_path)
            pil_img.thumbnail((360, 230))
            
            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
            self.preview_label.configure(image=ctk_img, text="")
            self.current_ctk_image = ctk_img

            # Vẽ Histogram RGB sắc màu
            self.histogram_widget.draw_histogram(image_path)
        except Exception as e:
            self.preview_label.configure(image=None, text=f"❌ Lỗi tải ảnh: {e}")

    def update_processing_image_realtime(self, current_idx, total_count, image_path, critique_info=None):
        """Hiển thị ảnh đang được xử lý realtime trên màn hình"""
        file_name = os.path.basename(image_path)
        self.title_preview.configure(text=f"🔄 Đang xử lý: {file_name} ({current_idx}/{total_count})")
        self.render_image(image_path)

        if critique_info:
            analysis = critique_info.get("analysis", {})
            tqi = analysis.get("tqi", 70)
            noise = analysis.get("noiseAnalysis", {})
            bokeh = analysis.get("bokehAnalysis", {})
            clip = analysis.get("clippingAnalysis", {})
            color = analysis.get("colorAnalysis", {})

            detail_lines = [
                f"⚡ ĐANG PHÂN TÍCH CHUYÊN SÂU REALTIME [{current_idx}/{total_count}]",
                f"📸 TẬP TIN: {file_name}",
                f"🌟 ĐIỂM CHẤT LƯỢNG KỸ THUẬT (TQI): {tqi} / 100 điểm",
                f"--------------------------------------------------",
                f"🎯 THỂ LOẠI: {critique_info.get('category')}",
                f"🤖 CHỦ THỂ (YOLOv8): {critique_info.get('title')}",
                f"🌸 XÓA PHÔNG (BOKEH/DOF): {bokeh.get('description', 'N/A')}",
                f"🔊 NHIỄU ISO (NOISE): {noise.get('description', 'N/A')}",
                f"☀️ CLIPPING & RANGE: {clip.get('description', 'N/A')}",
                f"🎨 TÔNG MÀU: {color.get('toneStatus', 'N/A')} | Sắc độ: {color.get('satStatus', 'N/A')}",
                f"📐 BỐ CỤC: {critique_info.get('composition')}",
                f"--------------------------------------------------",
                f"📄 LÝ DO CHỌN: {critique_info.get('reason')}"
            ]
            self.details_textbox.delete("1.0", ctk.END)
            self.details_textbox.insert("1.0", "\n".join(detail_lines))

    def reset_title(self):
        self.title_preview.configure(text="🖼️ Live Preview & Real-time AI Viewer")

    def render_details(self, detail_text):
        self.details_textbox.delete("1.0", ctk.END)
        self.details_textbox.insert("1.0", detail_text)
