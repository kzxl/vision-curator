"""
src/gui/preview_panel.py - Component xem trước ảnh (Live Photo Preview) & Đánh giá Đa Tiêu Chí Chuyên Sâu Realtime
"""

import os
from PIL import Image
import customtkinter as ctk

class PreviewPanel(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, corner_radius=6)

        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Header Title
        self.title_preview = ctk.CTkLabel(
            self, 
            text="🖼️ Live Preview & Real-time AI Viewer", 
            font=ctk.CTkFont(size=15, weight="bold")
        )
        self.title_preview.grid(row=0, column=0, padx=10, pady=10, sticky="w")

        # Khung hiển thị hình ảnh
        self.image_container = ctk.CTkFrame(self, fg_color="#121216", height=280)
        self.image_container.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
        self.image_container.grid_rowconfigure(0, weight=1)
        self.image_container.grid_columnconfigure(0, weight=1)

        self.preview_label = ctk.CTkLabel(
            self.image_container, 
            text="👉 Chọn một bức ảnh bên trái để xem trước\nhoặc thực thi để xem ảnh đang xử lý realtime", 
            text_color="gray"
        )
        self.preview_label.grid(row=0, column=0, padx=10, pady=10)

        # Khung Text chứa thông số chi tiết & YOLOv8
        self.details_textbox = ctk.CTkTextbox(self, font=ctk.CTkFont(family="Consolas", size=12))
        self.details_textbox.grid(row=2, column=0, sticky="nsew", padx=10, pady=(5, 10))
        self.details_textbox.insert("1.0", "💡 Chọn bức ảnh bất kỳ để hiển thị chỉ số TQI 0-100, EXIF Canon, Noise, Bokeh & YOLOv8 Nano...\n")

        self.current_ctk_image = None

    def render_image(self, image_path):
        """Tải và hiển thị ảnh phóng to Thumbnail sắc nét"""
        if not os.path.exists(image_path):
            self.preview_label.configure(image=None, text="❌ File ảnh không tồn tại!")
            return

        try:
            pil_img = Image.open(image_path)
            pil_img.thumbnail((360, 250))
            
            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
            self.preview_label.configure(image=ctk_img, text="")
            self.current_ctk_image = ctk_img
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
