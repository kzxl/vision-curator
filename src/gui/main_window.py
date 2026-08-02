"""
src/gui/main_window.py - Cửa sổ chính ứng dụng Desktop App (Loading Indicator & Fixed RGB Histogram Edition)
"""

import os
import sys
import shutil
import threading
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

from src.core.photo_analyzer import analyze_photo, analyze_photos_batch_parallel
from src.core.photo_deduplicator import deduplicate_photos
from src.core.photo_exporter import scan_photo_pairs, export_organized_photos
from src.core.ai_stage2_curator import process_ai_selection, generate_dynamic_visual_critique
from src.gui.sidebar import SidebarFrame
from src.gui.photo_list_view import PhotoListView
from src.gui.preview_panel import PreviewPanel

def check_photo_selection_status(base_name, folder_name="2026_08_02"):
    root_dir = r"d:\Canon 5D2"
    ai_select_jpg = os.path.join(root_dir, "AISelect", folder_name, "JPG", f"{base_name}.JPG")
    image_selected_jpg = os.path.join(root_dir, "ImageSelected", "JPG", f"{base_name}.JPG")

    if os.path.exists(ai_select_jpg):
        return "🎨 AISelect"
    elif os.path.exists(image_selected_jpg):
        return "✅ ImageSelected"
    else:
        return "⏳ Chưa chọn"

class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("📷 Canon 5D Mark II - AI Photo Curation Studio (Instant Speed & RGB Histogram)")
        self.geometry("1360 x 850")
        self.minsize(1080, 720)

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
            on_run_stage1=self._run_stage1,
            on_run_stage2=self._run_stage2
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        # 2. Main Container Frame
        self.main_container = ctk.CTkFrame(self, corner_radius=8)
        self.main_container.grid(row=0, column=1, padx=15, pady=15, sticky="nsew")
        self.main_container.grid_columnconfigure(0, weight=3)
        self.main_container.grid_columnconfigure(1, weight=3)
        self.main_container.grid_rowconfigure(0, weight=1)

        # 3. Photo List View Component (Left Pane)
        self.photo_list_view = PhotoListView(
            self.main_container,
            on_photo_selected=self._on_photo_selected
        )
        self.photo_list_view.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        # 4. Preview Panel Component (Right Pane - Live Preview Bự & RGB Histogram)
        self.preview_panel = PreviewPanel(
            self.main_container,
            on_delete_photo=self._on_delete_photo
        )
        self.preview_panel.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)

        # 5. Status Bar
        self._build_statusbar()

        self.after(300, self._load_photos_list)

    def _build_statusbar(self):
        self.status_frame = ctk.CTkFrame(self, height=35, corner_radius=0)
        self.status_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=0, pady=0)
        self.status_frame.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(self.status_frame, text="Sẵn sàng thực thi.", anchor="w")
        self.status_label.grid(row=0, column=0, padx=15, pady=5, sticky="w")

        self.progressbar = ctk.CTkProgressBar(self.status_frame, width=200)
        self.progressbar.grid(row=0, column=1, padx=15, pady=5, sticky="e")
        self.progressbar.set(0)

    def _on_browse_dir(self, new_dir):
        self.selected_dir = new_dir
        self._load_photos_list()

    def _on_filter_change(self, choice):
        self.photo_list_view.populate(self.photos_data, filter_choice=choice)

    def _load_photos_list(self):
        target_dir = self.sidebar.dir_entry.get().strip()
        if not os.path.exists(target_dir):
            return

        folder_name = os.path.basename(target_dir.rstrip("/\\"))
        pairs = scan_photo_pairs(target_dir)

        self.photos_data = []
        for idx, pair in enumerate(pairs):
            status = check_photo_selection_status(pair["baseName"], folder_name)
            self.photos_data.append({
                "stt": idx + 1,
                "baseName": pair["baseName"],
                "status": status,
                "pair": pair,
                "analysis": None
            })

        self.photo_list_view.populate(self.photos_data, filter_choice=self.sidebar.filter_status_val.get())
        self.status_label.configure(text=f"📁 Đã quét {len(pairs)} bộ ảnh trong thư mục '{folder_name}'.")

    def _on_photo_selected(self, base_name):
        """Phản hồi cực nhanh 0.01s khi click chọn ảnh kèm hiệu ứng Loading"""
        photo_record = next((p for p in self.photos_data if p["baseName"] == base_name), None)
        if not photo_record:
            return

        jpg_path = photo_record["pair"]["jpgPath"]
        if not os.path.exists(jpg_path):
            return

        # 1. Hiển thị ảnh Preview BỰ & Histogram RGB ngay lập tức trong 0.01 giây
        self.preview_panel.render_image(jpg_path, base_name=base_name)

        # 2. Nếu đã có kết quả phân tích trong Cache -> Hiển thị text ngay lập tức
        if photo_record["analysis"] is not None:
            self._update_photo_detail_text(photo_record, jpg_path)
        else:
            # 3. Nếu chưa có analysis -> Hiển thị thông báo Loading và chạy phân tích ngầm!
            loading_msg = (
                f"📸 TẬP TIN: {base_name}.JPG (.CR2)\n"
                f"🏷️ TRẠNG THÁI: {photo_record['status']}\n"
                f"--------------------------------------------------\n"
                f"⏳ Đang nạp thông số EXIF & phân tích AI thị giác cho '{base_name}.JPG'...\n"
                f"Vui lòng đợi trong giây lát...\n"
            )
            self.preview_panel.render_details(loading_msg)
            threading.Thread(target=self._async_analyze_selected, args=(photo_record, jpg_path), daemon=True).start()

    def _async_analyze_selected(self, photo_record, jpg_path):
        photo_record["analysis"] = analyze_photo(jpg_path)
        self.after(0, lambda: self._update_photo_detail_text(photo_record, jpg_path))

    def _update_photo_detail_text(self, photo_record, jpg_path):
        critique = generate_dynamic_visual_critique(jpg_path, photo_record["analysis"])
        analysis = photo_record["analysis"]
        tqi = analysis.get("tqi", 70)
        noise = analysis.get("noiseAnalysis", {})
        bokeh = analysis.get("bokehAnalysis", {})
        clip = analysis.get("clippingAnalysis", {})
        color = analysis.get("colorAnalysis", {})

        detail_lines = [
            f"📸 TẬP TIN: {photo_record['baseName']}.JPG (.CR2)",
            f"🏷️ TRẠNG THÁI: {photo_record['status']}",
            f"🌟 ĐIỂM CHẤT LƯỢNG KỸ THUẬT (TQI): {tqi} / 100 điểm",
            f"--------------------------------------------------",
            f"🎯 THỂ LOẠI: {critique.get('category')}",
            f"🤖 CHỦ THỂ (YOLOv8): {critique.get('title')}",
            f"🌸 XÓA PHÔNG (BOKEH/DOF): {bokeh.get('description', 'N/A')}",
            f"🔊 NHIỄU ISO (NOISE): {noise.get('description', 'N/A')}",
            f"☀️ CLIPPING & RANGE: {clip.get('description', 'N/A')}",
            f"🎨 TÔNG MÀU: {color.get('toneStatus', 'N/A')} | Sắc độ: {color.get('satStatus', 'N/A')}",
            f"📐 BỐ CỤC: {critique.get('composition')}",
            f"--------------------------------------------------",
            f"📄 LÝ DO CHỌN: {critique.get('reason')}"
        ]
        self.preview_panel.render_details("\n".join(detail_lines))

    def _on_delete_photo(self, base_name):
        """Xóa an toàn cặp ảnh JPG + CR2 bằng cách chuyển vào TrashQuarantine/"""
        photo_record = next((p for p in self.photos_data if p["baseName"] == base_name), None)
        if not photo_record:
            return

        confirm = messagebox.askyesno(
            "Xác nhận xóa",
            f"Bạn có chắc chắn muốn xóa bức ảnh '{base_name}'?\n(Cặp file JPG và CR2 sẽ được chuyển vào thư mục cách ly TrashQuarantine/ để đảm bảo an toàn)."
        )
        if not confirm:
            return

        trash_dir = r"d:\Canon 5D2\TrashQuarantine"
        trash_jpg = os.path.join(trash_dir, "JPG")
        trash_raw = os.path.join(trash_dir, "RAW")

        os.makedirs(trash_jpg, exist_ok=True)
        os.makedirs(trash_raw, exist_ok=True)

        pair = photo_record["pair"]

        if pair.get("jpgPath") and os.path.exists(pair["jpgPath"]):
            shutil.move(pair["jpgPath"], os.path.join(trash_jpg, os.path.basename(pair["jpgPath"])))

        if pair.get("cr2Path") and os.path.exists(pair["cr2Path"]):
            shutil.move(pair["cr2Path"], os.path.join(trash_raw, os.path.basename(pair["cr2Path"])))

        self.photos_data = [p for p in self.photos_data if p["baseName"] != base_name]
        self.photo_list_view.populate(self.photos_data, filter_choice=self.sidebar.filter_status_val.get())
        self.status_label.configure(text=f"🗑️ Đã di chuyển cặp ảnh '{base_name}' vào thư mục cách ly TrashQuarantine/.")
        self.preview_panel.render_details(f"🗑️ Bức ảnh {base_name} đã được di chuyển vào TrashQuarantine/.\n")

    def _set_ui_processing(self, processing=True, status_msg=""):
        self.is_processing = processing
        self.sidebar.set_processing_state(processing)
        if status_msg:
            self.status_label.configure(text=status_msg)
        if processing:
            self.progressbar.start()
        else:
            self.progressbar.stop()
            self.progressbar.set(1.0)
            self.preview_panel.reset_title()

    def _run_stage1(self):
        if self.is_processing:
            return

        target_dir = self.sidebar.dir_entry.get().strip()
        if not os.path.exists(target_dir):
            messagebox.showerror("Lỗi", f"Thư mục không tồn tại: {target_dir}")
            return

        mode_text = self.sidebar.export_mode_val.get()
        mode = "move" if "Move" in mode_text else "copy"

        self._set_ui_processing(True, f"⏳ Đang chạy Stage 1 ({mode.upper()} Mode) Đa Luồng Song Song...")
        threading.Thread(target=self._worker_stage1, args=(target_dir, mode), daemon=True).start()

    def _worker_stage1(self, input_dir, export_mode):
        try:
            dry_run = self.sidebar.is_dry_run.get()
            thresh = self.sidebar.threshold_val.get()
            out_dir = r"d:\Canon 5D2\ImageSelected"

            pairs = scan_photo_pairs(input_dir)

            if not pairs:
                self.after(0, lambda: self._finish_worker("❌ Không tìm thấy file JPG/CR2 nào!"))
                return

            def real_time_progress(idx, total, path, res_pair):
                critique_rt = generate_dynamic_visual_critique(path, res_pair)
                self.after(0, lambda: self.preview_panel.update_processing_image_realtime(idx, total, path, critique_rt))

            analyzed = analyze_photos_batch_parallel(
                pairs, 
                max_workers=8, 
                progress_callback=real_time_progress, 
                folder_path=input_dir
            )

            dedup = deduplicate_photos(analyzed, threshold_distance=thresh)
            exported = export_organized_photos(out_dir, dedup, is_dry_run=dry_run, export_mode=export_mode)

            folder_name = os.path.basename(input_dir.rstrip("/\\"))
            for photo in self.photos_data:
                matching_res = next((a for a in analyzed if a and a.get("fileName") == f"{photo['baseName']}.JPG"), None)
                if matching_res:
                    photo["analysis"] = matching_res
                photo["status"] = check_photo_selection_status(photo["baseName"], folder_name)

            self.after(0, lambda: self._finish_worker(f"✅ Đã hoàn thành Stage 1 ({export_mode.upper()} Mode)!"))

        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._finish_worker(f"❌ Lỗi Stage 1: {err_msg}"))

    def _run_stage2(self):
        if self.is_processing:
            return

        target_dir = self.sidebar.dir_entry.get().strip()
        folder_name = os.path.basename(target_dir.rstrip("/\\"))

        self._set_ui_processing(True, f"⏳ Đang chạy Stage 2: AI YOLOv8 Nano phân tích '{folder_name}'...")
        threading.Thread(target=self._worker_stage2, args=(folder_name,), daemon=True).start()

    def _worker_stage2(self, folder_name):
        try:
            def real_time_callback(idx, total, file_path, critique):
                self.after(0, lambda: self.preview_panel.update_processing_image_realtime(idx, total, file_path, critique))

            res = process_ai_selection(folder_name, progress_callback=real_time_callback)

            for photo in self.photos_data:
                photo["status"] = check_photo_selection_status(photo["baseName"], folder_name)

            self.after(0, lambda: self._finish_worker("✅ Đã hoàn thành Stage 2 AISelect!"))

        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._finish_worker(f"❌ Lỗi Stage 2: {err_msg}"))

    def _finish_worker(self, status_msg):
        self._set_ui_processing(False, status_msg)
        self.photo_list_view.populate(self.photos_data, filter_choice=self.sidebar.filter_status_val.get())
