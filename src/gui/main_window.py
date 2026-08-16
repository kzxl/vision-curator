"""
src/gui/main_window.py - Cửa sổ chính Desktop App (VisionCurator AI - Canon 5D Mark II Studio)
"""

import os
import sys
import shutil
import threading
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from src.core.photo_analyzer import (
    analyze_photo, 
    analyze_photos_batch_parallel, 
    get_exif_info, 
    load_folder_db
)
from src.core.photo_deduplicator import deduplicate_photos
from src.core.photo_exporter import scan_photo_pairs, export_filtered_photos
from src.core.ai_stage2_curator import process_ai_selection, generate_dynamic_visual_critique
from src.core.xmp_writer import write_adobe_xmp_sidecar
from src.gui.sidebar import SidebarFrame
from src.gui.photo_list_view import PhotoListView
from src.gui.preview_panel import PreviewPanel

# Cấu hình CustomTkinter Slate Dark Theme chuẩn Mockup
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("dark-blue")

def check_photo_selection_status(base_name, folder_name="2026_08_02"):
    root_dir = r"d:\Canon 5D2"
    ai_select_jpg = os.path.join(root_dir, "AISelect", folder_name, "JPG", f"{base_name}.JPG")
    image_selected_jpg = os.path.join(root_dir, "ImageSelected", "JPG", f"{base_name}.JPG")

    if os.path.exists(ai_select_jpg):
        return "🎨 AISelect"
    elif os.path.exists(image_selected_jpg):
        return "✅ ImageSelected"
    else:
        return "⚪ Chưa chọn"

class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("⚡ VisionCurator AI - Canon 5D Mark II Photo Studio")
        self.geometry("1400 x 880")
        self.minsize(1080, 720)
        self.configure(fg_color="#0F172A")

        self.selected_dir = r"d:\Canon 5D2\2026_08_02"
        self.is_processing = False
        self.photos_data = []

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # 1. Sidebar Component
        self.sidebar = SidebarFrame(
            self,
            on_browse_dir=self._on_browse_dir,
            on_filter_change=self._on_filter_change,
            on_run_full_analysis=self._run_full_analysis,
            on_export_filtered=self._export_filtered
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        # 2. Main Container Frame (Obsidian Dark Theme)
        self.main_container = ctk.CTkFrame(self, corner_radius=12, fg_color="#0F172A")
        self.main_container.grid(row=0, column=1, padx=12, pady=12, sticky="nsew")
        self.main_container.grid_columnconfigure(0, weight=3)
        self.main_container.grid_columnconfigure(1, weight=3)
        self.main_container.grid_rowconfigure(0, weight=1)

        # 3. Photo List View Component (Left Pane)
        self.photo_list_view = PhotoListView(
            self.main_container,
            on_photo_selected=self._on_photo_selected
        )
        self.photo_list_view.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        # 4. Preview Panel Component (Right Pane)
        self.preview_panel = PreviewPanel(
            self.main_container,
            on_delete_photo=self._on_delete_photo
        )
        self.preview_panel.grid(row=0, column=1, sticky="nsew", padx=8, pady=8)

        # 5. Status Bar
        self._build_statusbar()

        self.after(300, self._load_photos_list)

    def _build_statusbar(self):
        self.status_frame = ctk.CTkFrame(self, height=36, corner_radius=0, fg_color="#0B1120")
        self.status_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=0, pady=0)
        self.status_frame.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(self.status_frame, text="⚡ VisionCurator AI Sẵn sàng thực thi.", anchor="w", text_color="#94A3B8")
        self.status_label.grid(row=0, column=0, padx=16, pady=5, sticky="w")

        self.progressbar = ctk.CTkProgressBar(self.status_frame, width=220, progress_color="#06B6D4", fg_color="#1E293B")
        self.progressbar.grid(row=0, column=1, padx=16, pady=5, sticky="e")
        self.progressbar.set(0)

    def _on_browse_dir(self, selected_dir):
        self.selected_dir = selected_dir
        self._load_photos_list()

    def _on_filter_change(self, *args):
        filter_choice = self.sidebar.filter_status_val.get()
        self.photo_list_view.populate(self.photos_data, filter_choice=filter_choice)

    def _load_photos_list(self):
        if not os.path.exists(self.selected_dir):
            self.status_label.configure(text=f"❌ Thư mục không tồn tại: {self.selected_dir}")
            return

        pairs = scan_photo_pairs(self.selected_dir)
        folder_name = os.path.basename(self.selected_dir)

        db_cache = load_folder_db(self.selected_dir)
        self.photos_data = []

        for idx, pair in enumerate(pairs, 1):
            base_name = pair["baseName"]
            status = check_photo_selection_status(base_name, folder_name)

            cached_item = db_cache.get(base_name)
            if cached_item:
                analysis = cached_item
                exif = cached_item.get("exif", {})
            else:
                analysis = None
                exif = {}

            self.photos_data.append({
                "stt": idx,
                "baseName": base_name,
                "jpgPath": pair["jpgPath"],
                "cr2Path": pair["cr2Path"],
                "status": status,
                "analysis": analysis,
                "exif": exif
            })

        self.photo_list_view.populate(self.photos_data, filter_choice=self.sidebar.filter_status_val.get())
        self.status_label.configure(text=f"📁 Đã nạp {len(self.photos_data)} bộ ảnh từ '{folder_name}'.")

        if self.photos_data:
            first_photo = self.photos_data[0]
            self._on_photo_selected(first_photo["baseName"])

    def _on_photo_selected(self, base_name):
        photo = next((p for p in self.photos_data if p["baseName"] == base_name), None)
        if not photo:
            return

        image_path = photo["jpgPath"]

        if not photo["analysis"]:
            photo["analysis"] = analyze_photo(image_path)
            photo["exif"] = get_exif_info(image_path)

        analysis = photo["analysis"]
        exif = photo["exif"]

        self.preview_panel.render_image(image_path, base_name=base_name)

        tqi = analysis.get("tqi", 70)
        sharpness = analysis.get("effectiveSharpness", analysis.get("sharpnessScore", 0))
        stars = "★" * analysis.get("stars", 3)
        status = photo["status"]

        critique_res = generate_dynamic_visual_critique(image_path)
        critique_reason = critique_res.get("reason", "") if isinstance(critique_res, dict) else str(critique_res)

        details_text = f"📸 TẬP TIN: {base_name}.JPG (Cặp CR2+JPG)\n"
        details_text += f"--------------------------------------------------\n"
        details_text += f"🌟 Điểm Kỹ Thuật TQI: {tqi}/100 | Đánh giá: {stars}\n"
        details_text += f"🎯 Sắc Nét Focal: {sharpness} | Phơi Sáng: {analysis.get('exposureStatus')}\n"
        details_text += f"📊 Khẩu/Tốc/ISO: {exif.get('aperture', 'N/A')} | {exif.get('shutterSpeed', 'N/A')} | ISO {exif.get('iso', 'N/A')}\n"
        details_text += f"📌 Trạng Thái Tuyển Chọn: {status}\n"
        details_text += f"--------------------------------------------------\n"
        details_text += f"👁️ AI VISION CRITIQUE & BỐ CỤC:\n{critique_reason}\n"

        self.preview_panel.details_textbox.delete("1.0", "end")
        self.preview_panel.details_textbox.insert("1.0", details_text)

        self.photo_list_view.update_photo_row(base_name, analysis, exif, status)

    def _run_full_analysis(self, target_dir):
        if self.is_processing:
            messagebox.showwarning("Cảnh báo", "Đang có tiến trình phân tích AI chạy!")
            return

        self.selected_dir = target_dir
        self.is_processing = True
        self.sidebar.btn_analyze.configure(state="disabled", text="⏳ Đang phân tích AI Vision...")

        def thread_target():
            pairs = scan_photo_pairs(self.selected_dir)
            total = len(pairs)

            def progress_callback(idx, count, jpg_path, analysis):
                base_name = os.path.basename(jpg_path).split('.')[0]
                critique_res = generate_dynamic_visual_critique(jpg_path)
                critique_text = critique_res.get("reason", "") if isinstance(critique_res, dict) else str(critique_res)

                self.after(0, lambda: self.progressbar.set(idx / count))
                self.after(0, lambda: self.status_label.configure(text=f"⚡ AI Vision đang nhìn & phân tích: {base_name}.JPG ({idx}/{count})"))
                self.after(0, lambda: self.preview_panel.update_processing_image_realtime(idx, count, jpg_path, critique_text))

            analyzed = analyze_photos_batch_parallel(self.selected_dir, progress_callback=progress_callback)
            dedup_res = deduplicate_photos(analyzed)

            folder_name = os.path.basename(self.selected_dir)

            ai_selections = [
                {
                    "baseName": p["baseName"],
                    "title": f"Tác phẩm {p['baseName']}",
                    "category": "Nhiếp ảnh Canon 5D Mark II",
                    "composition": p.get("composition", {}).get("description", "Bố cục tự nhiên"),
                    "lighting": f"Ánh sáng {p.get('exposureStatus')}",
                    "reason": "Top tác phẩm xuất sắc nhất được AI tuyển chọn trực quan."
                }
                for p in dedup_res["bestShots"][:5]
            ]

            process_ai_selection(folder_name, ai_selections)

            for p in analyzed:
                write_adobe_xmp_sidecar(p["fileName"], p["stars"], p.get("composition", {}).get("description"))

            self.after(0, self._on_analysis_complete)

        threading.Thread(target=thread_target, daemon=True).start()

    def _on_analysis_complete(self):
        self.is_processing = False
        self.sidebar.btn_analyze.configure(state="normal", text="⚡ BẮT ĐẦU PHÂN TÍCH TỔNG THỂ\n(Laplacian, EXIF, TQI & AI Vision)")
        self.progressbar.set(1.0)
        self.status_label.configure(text="✅ Hoàn tất phân tích AI Vision & xuất AISelect!")
        messagebox.showinfo("Thành Công", "Đã hoàn tất phân tích AI Vision 2 Giai Đoạn và xuất tác phẩm sang AISelect!")
        self._load_photos_list()

    def _export_filtered(self):
        dest_dir = filedialog.askdirectory(title="Chọn Thư Mục Đích Xuất Ảnh")
        if not dest_dir:
            return

        analyzed = analyze_photos_batch_parallel(self.selected_dir)

        res = export_filtered_photos(
            self.selected_dir, 
            dest_dir, 
            analyzed, 
            min_stars=4, 
            min_tqi=65, 
            mode="copy"
        )

        messagebox.showinfo("Xuất Ảnh Thành Công", f"Đã xuất thành công {res['copied']} bộ ảnh xuất sắc sang '{dest_dir}'!")

    def _on_delete_photo(self, base_name):
        if not messagebox.askyesno("Xác Nhận Xóa", f"Bạn có chắc muốn di chuyển cặp file {base_name} vào TrashQuarantine?"):
            return

        root_dir = r"d:\Canon 5D2"
        folder_name = os.path.basename(self.selected_dir)
        trash_dir = os.path.join(root_dir, "TrashQuarantine", folder_name)
        os.makedirs(trash_dir, exist_ok=True)

        jpg_src = os.path.join(self.selected_dir, f"{base_name}.JPG")
        cr2_src = os.path.join(self.selected_dir, f"{base_name}.CR2")

        if os.path.exists(jpg_src):
            shutil.move(jpg_src, os.path.join(trash_dir, f"{base_name}.JPG"))
        if os.path.exists(cr2_src):
            shutil.move(cr2_src, os.path.join(trash_dir, f"{base_name}.CR2"))

        self.status_label.configure(text=f"🗑️ Đã di chuyển cặp file {base_name} vào TrashQuarantine/{folder_name}")
        self._load_photos_list()

if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()
