"""
src/gui/zoom_viewer.py - Cửa Sổ Soi Độ Nét 1:1 & Phóng To Toàn Màn Hình (High-Res Pixel Inspector)
Hỗ trợ lăn chuột Zoom (50% - 400%), Kéo rê Pan ảnh và soi từng chi tiết lông mi, mắt, bokeh.
"""

import os
from PIL import Image, ImageTk
import tkinter as tk
import customtkinter as ctk
from src.core import formats
from src.core.thumbnail_manager import load_image_auto

class ZoomViewerWindow(ctk.CTkToplevel):
    def __init__(self, master, image_path, base_name="", exif_text="", analysis=None):
        super().__init__(master)

        self.image_path = image_path
        self.base_name = base_name or os.path.splitext(os.path.basename(image_path))[0]
        self.exif_text = exif_text
        self.analysis = analysis or {}

        self.title(f"🔍 Pixel Sharpness Inspector - {self.base_name} (100% 1:1 Zoom)")
        self.geometry("1100x750")
        self.minsize(800, 600)
        self.configure(fg_color="#0B1120")

        # Thuộc tính Zoom & Pan
        self.zoom_level = 1.0  # 1.0 = 100% fit-to-view, 2.0 = 200%, etc.
        self.pil_original = None
        self.tk_image = None
        self.pan_start_x = 0
        self.pan_start_y = 0

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # 1. Top Toolbar
        self._build_toolbar()

        # 2. Main Canvas for Pan & Zoom
        self._build_canvas()

        # 3. Bottom Status Overlay
        self._build_bottom_bar()

        # Bindings
        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<space>", lambda e: self.destroy())

        # Load Full Image
        self._load_and_display_image()

    def _build_toolbar(self):
        toolbar = ctk.CTkFrame(self, height=44, fg_color="#0F172A", corner_radius=0)
        toolbar.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        toolbar.grid_columnconfigure(1, weight=1)

        title_lbl = ctk.CTkLabel(
            toolbar, 
            text=f"📸 {formats.display_name(self.base_name, self.image_path)}",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#22D3EE"
        )
        title_lbl.grid(row=0, column=0, padx=16, pady=8, sticky="w")

        controls_frame = ctk.CTkFrame(toolbar, fg_color="transparent")
        controls_frame.grid(row=0, column=1, sticky="e", padx=16)

        btn_fit = ctk.CTkButton(
            controls_frame, text="Fit View", width=70, height=28,
            fg_color="#1E293B", hover_color="#334155", font=ctk.CTkFont(size=11),
            command=self._fit_to_screen
        )
        btn_fit.pack(side="left", padx=4)

        btn_100 = ctk.CTkButton(
            controls_frame, text="1:1 (100%)", width=80, height=28,
            fg_color="#0284C7", hover_color="#0369A1", font=ctk.CTkFont(size=11, weight="bold"),
            command=self._zoom_100_percent
        )
        btn_100.pack(side="left", padx=4)

        btn_zoom_in = ctk.CTkButton(
            controls_frame, text="🔍+ Zoom In", width=85, height=28,
            fg_color="#1E293B", hover_color="#334155", font=ctk.CTkFont(size=11),
            command=lambda: self._zoom_step(1.25)
        )
        btn_zoom_in.pack(side="left", padx=4)

        btn_zoom_out = ctk.CTkButton(
            controls_frame, text="🔍- Zoom Out", width=85, height=28,
            fg_color="#1E293B", hover_color="#334155", font=ctk.CTkFont(size=11),
            command=lambda: self._zoom_step(0.8)
        )
        btn_zoom_out.pack(side="left", padx=4)

        btn_close = ctk.CTkButton(
            controls_frame, text="✕ Close (Esc)", width=95, height=28,
            fg_color="#EF4444", hover_color="#DC2626", font=ctk.CTkFont(size=11, weight="bold"),
            command=self.destroy
        )
        btn_close.pack(side="left", padx=(12, 0))

    def _build_canvas(self):
        self.canvas_frame = ctk.CTkFrame(self, fg_color="#050811", corner_radius=0)
        self.canvas_frame.grid(row=1, column=0, sticky="nsew")
        self.canvas_frame.grid_rowconfigure(0, weight=1)
        self.canvas_frame.grid_columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            self.canvas_frame, 
            bg="#050811", 
            highlightthickness=0,
            cursor="fleur"
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")

        # Bind Mouse Wheel & Pan Dragging
        self.canvas.bind("<ButtonPress-1>", self._on_pan_start)
        self.canvas.bind("<B1-Motion>", self._on_pan_move)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)  # Windows
        self.canvas.bind("<Button-4>", lambda e: self._zoom_step(1.15)) # Linux Up
        self.canvas.bind("<Button-5>", lambda e: self._zoom_step(0.85)) # Linux Down

    def _build_bottom_bar(self):
        bottom_bar = ctk.CTkFrame(self, height=36, fg_color="#0F172A", corner_radius=0)
        bottom_bar.grid(row=2, column=0, sticky="ew", padx=0, pady=0)
        bottom_bar.grid_columnconfigure(0, weight=1)

        sharp = self.analysis.get("effectiveSharpness", self.analysis.get("sharpnessScore", "N/A"))
        tqi = self.analysis.get("tqi", "N/A")
        info_text = f"🎯 Focal Sharpness: {sharp} | TQI: {tqi}/100 | EXIF: {self.exif_text} | 💡 Cuộn chuột để Zoom, giữ chuột trái kéo để Pan"

        self.lbl_info = ctk.CTkLabel(
            bottom_bar, 
            text=info_text, 
            font=ctk.CTkFont(size=11),
            text_color="#94A3B8"
        )
        self.lbl_info.grid(row=0, column=0, padx=16, pady=6, sticky="w")

        self.lbl_zoom = ctk.CTkLabel(
            bottom_bar, 
            text="Zoom: 100%", 
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#38BDF8"
        )
        self.lbl_zoom.grid(row=0, column=1, padx=16, pady=6, sticky="e")

    def _load_and_display_image(self):
        if not os.path.exists(self.image_path):
            return

        try:
            self.pil_original = load_image_auto(self.image_path)
            self._fit_to_screen()
        except Exception as e:
            print(f"⚠️ Không thể mở ảnh {self.image_path}: {e}")

    def _fit_to_screen(self):
        if not self.pil_original:
            return

        self.update_idletasks()
        canv_w = max(400, self.canvas.winfo_width())
        canv_h = max(300, self.canvas.winfo_height())

        img_w, img_h = self.pil_original.size
        scale = min(canv_w / img_w, canv_h / img_h)
        self.zoom_level = scale
        self._redraw_image()

    def _zoom_100_percent(self):
        self.zoom_level = 1.0
        self._redraw_image()

    def _zoom_step(self, factor):
        new_zoom = self.zoom_level * factor
        # Giới hạn zoom từ 10% đến 400%
        if 0.1 <= new_zoom <= 4.0:
            self.zoom_level = new_zoom
            self._redraw_image()

    def _on_mousewheel(self, event):
        if event.delta > 0:
            self._zoom_step(1.15)
        else:
            self._zoom_step(0.85)

    def _on_pan_start(self, event):
        self.pan_start_x = event.x
        self.pan_start_y = event.y

    def _on_pan_move(self, event):
        dx = event.x - self.pan_start_x
        dy = event.y - self.pan_start_y
        self.canvas.move("image", dx, dy)
        self.pan_start_x = event.x
        self.pan_start_y = event.y

    def _redraw_image(self):
        if not self.pil_original:
            return

        img_w, img_h = self.pil_original.size
        new_w = max(10, int(img_w * self.zoom_level))
        new_h = max(10, int(img_h * self.zoom_level))

        # Resize ảnh mượt
        resized_pil = self.pil_original.resize((new_w, new_h), Image.Resampling.BILINEAR)
        self.tk_image = ImageTk.PhotoImage(resized_pil)

        self.canvas.delete("all")
        canv_w = max(400, self.canvas.winfo_width())
        canv_h = max(300, self.canvas.winfo_height())

        # Canh giữa
        pos_x = canv_w // 2
        pos_y = canv_h // 2

        self.canvas.create_image(pos_x, pos_y, image=self.tk_image, tags="image")
        self.lbl_zoom.configure(text=f"Zoom: {int(self.zoom_level * 100)}%")
