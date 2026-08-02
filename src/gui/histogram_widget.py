"""
src/gui/histogram_widget.py - Widget hiển thị Biểu đồ Histogram 3 màu RGB (Lightroom Style - Fixed Index Scalar)
"""

import cv2
import numpy as np
import tkinter as tk
import customtkinter as ctk

class HistogramWidget(ctk.CTkFrame):
    def __init__(self, master, width=420, height=80):
        super().__init__(master, corner_radius=6, fg_color="#121216")

        self.width = width
        self.height = height

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.label_title = ctk.CTkLabel(
            self, 
            text="📊 Biểu Đồ Exposure RGB (Shadows - Midtones - Highlights)", 
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="gray70"
        )
        self.label_title.grid(row=0, column=0, padx=10, pady=(5, 2), sticky="w")

        self.canvas = tk.Canvas(
            self, 
            width=self.width, 
            height=self.height, 
            bg="#18181F", 
            highlightthickness=0
        )
        self.canvas.grid(row=1, column=0, padx=10, pady=(0, 5), sticky="ew")

    def draw_histogram(self, image_path):
        """Vẽ đường cong Histogram RGB 3 màu Đỏ, Xanh lá, Xanh dương và Luminance chuẩn Lightroom"""
        self.canvas.delete("all")

        if not image_path or not cv2:
            return

        img = cv2.imread(image_path)
        if img is None:
            return

        h, w = img.shape[:2]
        if h > 600:
            scale = 600.0 / h
            img = cv2.resize(img, (int(w * scale), 600))

        b, g, r = cv2.split(img)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        hist_b = cv2.calcHist([b], [0], None, [256], [0, 256]).ravel()
        hist_g = cv2.calcHist([g], [0], None, [256], [0, 256]).ravel()
        hist_r = cv2.calcHist([r], [0], None, [256], [0, 256]).ravel()
        hist_l = cv2.calcHist([gray], [0], None, [256], [0, 256]).ravel()

        max_val = max(np.max(hist_b), np.max(hist_g), np.max(hist_r), np.max(hist_l))
        if max_val == 0:
            return

        c_w = float(self.canvas.winfo_width() or self.width)
        c_h = float(self.height)

        # 1. Vẽ dải phân chia 3 vùng (Shadows | Midtones | Highlights)
        self.canvas.create_line(c_w * 0.33, 0, c_w * 0.33, c_h, fill="#2A2A36", dash=(2, 2))
        self.canvas.create_line(c_w * 0.66, 0, c_w * 0.66, c_h, fill="#2A2A36", dash=(2, 2))

        def get_polyline_points(hist_data):
            pts = []
            for i in range(256):
                x = (float(i) / 255.0) * c_w
                y = c_h - (float(hist_data[i]) / max_val) * (c_h - 4.0)
                pts.extend([x, y])
            return pts

        # 2. Vẽ đường cong Blue, Green, Red và White Luminance
        pts_b = get_polyline_points(hist_b)
        pts_g = get_polyline_points(hist_g)
        pts_r = get_polyline_points(hist_r)
        pts_l = get_polyline_points(hist_l)

        if len(pts_b) >= 4:
            self.canvas.create_line(pts_b, fill="#3B82F6", width=1.5)
            self.canvas.create_line(pts_g, fill="#10B981", width=1.5)
            self.canvas.create_line(pts_r, fill="#EF4444", width=1.5)
            self.canvas.create_line(pts_l, fill="#FFFFFF", width=2.0)
