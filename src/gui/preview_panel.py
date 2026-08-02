"""
src/gui/preview_panel.py - Component xem trước ảnh (Live Photo Preview Bự), Histogram RGB, Đánh giá Đa Tiêu Chí Realtime & Nút Xóa Ảnh An Toàn
"""

import os
from PIL import Image
import customtkinter as ctk
from src.gui.histogram_widget import HistogramWidget

class PreviewPanel(ctk.CTkFrame):
    def __init__(self, master, on_delete_photo=None):
        super().__init__(master, corner_radius=6)

        self.on_delete_photo = on_delete_photo
        self.current_base_name = None

        self.grid_rowconfigure(3, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Header Title & Action Frame
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=5)
        self.header_frame.grid_columnconfigure(0, weight=1)

        self.title_preview = ctk.CTkLabel(
            self.header_frame, 
            text="🖼️ Live Preview & Real-time AI Viewer", 
            font=ctk.CTkFont(size=15, weight="bold")
        )
        self.title_preview.grid(row=0, column=0, sticky="w")

        # Nút xóa ảnh an toàn
        self.delete_btn = ctk.CTkButton(
            self.header_frame,
            text="🗑️ Xóa Cặp Ảnh (Move to Trash)",
            command=self._handle_delete,
            fg_color="#EF4444",
            hover_color="#DC2626",
            width=160,
            height=28,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.delete_btn.grid(row=0, column=1, sticky="e")

        # 1. Khung hiển thị hình ảnh phóng to BỰ (Height 320px)
        self.image_container = ctk.CTkFrame(self, fg_color="#121216", height=320)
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
        self.histogram_widget = HistogramWidget(self, width=420, height=75)
        self.histogram_widget.grid(row=2, column=0, sticky="ew", padx=10, pady=4)

        # 3. Khung Text chứa thông số chi tiết & YOLOv8
        self.details_textbox = ctk.CTkTextbox(self, font=ctk.CTkFont(family="Consolas", size=12))
        self.details_textbox.grid(row=3, column=0, sticky="nsew", padx=10, pady=(4, 10))
        self.details_textbox.insert("1.0", "💡 Chọn bức ảnh bất kỳ để hiển thị chỉ số TQI 0-100, EXIF Canon, Noise, Bokeh & YOLOv8 Nano...\n")

        self.current_ctk_image = None

    def _handle_delete(self):
        if self.current_base_name and self.on_delete_photo:
            self.on_delete_photo(self.current_base_name)

    def render_image(self, image_path, base_name=None):
        """Tải ảnh phóng to bự (480x310), vẽ Histogram RGB và hiển thị Thumbnail"""
        if base_name:
            self.current_base_name = base_name

        if not os.path.exists(image_path):
            self.preview_label.configure(image=None, text="❌ File ảnh không tồn tại!")
            return

        try:
            pil_img = Image.open(image_path)
            pil_img.thumbnail((480, 310))
            
            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
            self.preview_label.configure(image=ctk_img, text="")
            self.current_ctk_image = ctk_img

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
