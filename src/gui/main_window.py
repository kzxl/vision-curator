"""
src/gui/main_window.py - Cửa sổ chính Desktop App (Tích Hợp Trọn Bộ 5 Mô Hình Mini-AI Nhiếp Ảnh)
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

def check_photo_selection_status(base_name, folder_name="2026_08_02"):
    root_dir = r"d:\Canon 5D2"
    ai_select_jpg = os.path.join(root_dir, "AISelect", folder_name, "JPG", f"{base_name}.JPG")
    image_selected_jpg = os.path.join(root_dir, "ImageSelected", "JPG", f"{base_name}.JPG")

    if os.path.exists(ai_select_jpg):
        return "🎨 AISelect"
    elif os.path.exists(image_selected_jpg):
        return "✅ ImageSelected"
    else:
        return None

class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("📷 Canon 5D Mark II - AI Photo Studio (5 Mini-AI Photography Suite)")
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
            on_run_full_analysis=self._run_full_analysis,
            on_export_filtered=self._export_filtered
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

        # 4. Preview Panel Component (Right Pane)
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
        db = load_folder_db(target_dir)
        db_records = db.get("records", {})

        self.photos_data = []
        cached_count = 0
        cached_analyzed_list = []

        for idx, pair in enumerate(pairs):
            base_name = pair["baseName"]
            fast_exif = get_exif_info(pair["jpgPath"])
            export_status = check_photo_selection_status(base_name, folder_name)

            if base_name in db_records:
                cached_analysis = db_records[base_name]
                cached_analysis_pair = {**cached_analysis, "pair": pair}
                cached_analyzed_list.append(cached_analysis_pair)
                critique = generate_dynamic_visual_critique(pair["jpgPath"], cached_analysis)
                
                if export_status:
                    status = export_status
                else:
                    status = "⭐ Đề xuất chọn" if critique.get("isRecommended", True) else "⚠️ Chưa đạt"

                self.photos_data.append({
                    "stt": idx + 1,
                    "baseName": base_name,
                    "status": status,
                    "pair": pair,
                    "analysis": cached_analysis,
                    "exif": cached_analysis.get("exif", fast_exif),
                    "category": critique.get("category", "Tất cả"),
                    "isDuplicateDelete": False,
                    "bestDuplicateName": None
                })
                cached_count += 1
            else:
                self.photos_data.append({
                    "stt": idx + 1,
                    "baseName": base_name,
                    "status": export_status or "⏳ Chưa phân tích",
                    "pair": pair,
                    "analysis": None,
                    "exif": fast_exif,
                    "category": "Tất cả",
                    "isDuplicateDelete": False,
                    "bestDuplicateName": None
                })

        if cached_analyzed_list:
            dedup_results = deduplicate_photos(cached_analyzed_list, threshold_distance=self.sidebar.threshold_val.get())
            best_shots = dedup_results.get("bestShots", [])
            best_names = {b["pair"]["baseName"] for b in best_shots if b.get("pair")}

            for photo in self.photos_data:
                if photo["analysis"] is not None:
                    if photo["baseName"] not in best_names and not check_photo_selection_status(photo["baseName"], folder_name):
                        photo["status"] = "🗑️ Đề xuất xóa (Trùng lặp)"
                        photo["isDuplicateDelete"] = True
                        photo["bestDuplicateName"] = best_shots[0]["pair"]["baseName"] if best_shots else "Best Shot"

        self.photo_list_view.populate(self.photos_data, filter_choice="Tất cả")
        
        if cached_count == len(pairs) and len(pairs) > 0:
            self.status_label.configure(text=f"🗄️ DB 5-Mini AI Suite: Đã nạp thành công dữ liệu {len(pairs)} ảnh (0.01s).")
        elif cached_count > 0:
            self.status_label.configure(text=f"🗄️ DB Nội bộ: Đã nạp {cached_count}/{len(pairs)} ảnh. Có {len(pairs) - cached_count} ảnh mới cần phân tích bổ sung.")
        else:
            self.status_label.configure(text=f"📁 Đã quét {len(pairs)} bộ ảnh. Nhấp '⚡ BẮT ĐẦU PHÂN TÍCH' để chạy 5 Mini-AI.")

    def _on_photo_selected(self, base_name):
        photo_record = next((p for p in self.photos_data if p["baseName"] == base_name), None)
        if not photo_record:
            return

        jpg_path = photo_record["pair"]["jpgPath"]
        if not os.path.exists(jpg_path):
            return

        self.preview_panel.render_image(jpg_path, base_name=base_name)

        if photo_record["analysis"] is not None:
            self._update_photo_detail_text(photo_record, jpg_path)
        else:
            loading_msg = (
                f"📸 TẬP TIN: {base_name}.JPG (.CR2)\n"
                f"🏷️ TRẠNG THÁI: {photo_record['status']}\n"
                f"--------------------------------------------------\n"
                f"⏳ Đang nạp thông số EXIF & chạy 5 Mini-AI cho '{base_name}.JPG'...\n"
                f"Vui lòng đợi trong giây lát...\n"
            )
            self.preview_panel.render_details(loading_msg)
            threading.Thread(target=self._async_analyze_selected, args=(photo_record, jpg_path), daemon=True).start()

    def _async_analyze_selected(self, photo_record, jpg_path):
        photo_record["analysis"] = analyze_photo(jpg_path)
        critique = generate_dynamic_visual_critique(jpg_path, photo_record["analysis"])
        if photo_record["status"] == "⏳ Chưa phân tích":
            photo_record["status"] = "⭐ Đề xuất chọn" if critique.get("isRecommended", True) else "⚠️ Chưa đạt"
        self.after(0, lambda: self._update_photo_detail_text(photo_record, jpg_path))
        self.after(0, lambda: self.photo_list_view.update_single_row(photo_record["baseName"], photo_record))

    def _update_photo_detail_text(self, photo_record, jpg_path):
        critique = generate_dynamic_visual_critique(jpg_path, photo_record["analysis"])
        analysis = photo_record["analysis"]
        photo_record["category"] = critique.get("category", "Tất cả")

        tqi = analysis.get("tqi", 70)
        nima = analysis.get("nimaAnalysis", {})
        n_score = nima.get("aestheticScore", 7.0)
        n_label = nima.get("ratingLabel", "Nhiếp ảnh NIMA")

        smart_crop = analysis.get("smartCrop", {})
        crop_desc = smart_crop.get("description", "1:1 | 4:5 | 16:9 Cinema")

        emotion = analysis.get("emotionAnalysis", {})
        emotion_desc = emotion.get("description", "Không có dữ liệu")

        noise = analysis.get("noiseAnalysis", {})
        bokeh = analysis.get("bokehAnalysis", {})
        clip = analysis.get("clippingAnalysis", {})
        color = analysis.get("colorAnalysis", {})
        face = analysis.get("faceAnalysis", {})
        palette = analysis.get("colorPalette", {})
        horizon = analysis.get("horizonAnalysis", {})

        palette_str = " ".join(palette.get("dominantHex", ["#808080"]))
        harmony_score = palette.get("colorHarmonyScore", 80)
        horizon_str = f"Chuẩn (0.0°)" if horizon.get("isStraight", True) else f"Nghiêng {horizon.get('horizonTilt', 0)}°"

        reason_text = critique.get('reason')
        if photo_record.get("isDuplicateDelete"):
            best_name = photo_record.get("bestDuplicateName", "Best Shot")
            reason_text = (
                f"🗑️ ĐỀ XUẤT XÓA (TRÙNG LẶP - NOT RECOMMENDED):\n"
                f"  • Lý do từ chối: Trùng lặp với ảnh chụp liên tiếp nét hơn '{best_name}.JPG'\n"
                f"  • Điểm TQI: {tqi}/100 điểm | NIMA: {n_score}/10.0\n"
                f"  • Hành động đề xuất: Di chuyển vào TrashQuarantine/ để giải phóng bộ nhớ đĩa."
            )

        detail_lines = [
            f"📸 TẬP TIN: {photo_record['baseName']}.JPG (.CR2)",
            f"🏷️ TRẠNG THÁI: {photo_record['status']}",
            f"🌟 ĐIỂM CHẤT LƯỢNG KỸ THUẬT (TQI): {tqi} / 100 điểm",
            f"🏆 ĐIỂM THẨM MỸ NIMA AI: {n_score} / 10.0 điểm ({n_label})",
            f"--------------------------------------------------",
            f"🎯 THỂ LOẠI: {critique.get('category')}",
            f"🤖 CHỦ THỂ (YOLOv8): {critique.get('title')}",
            f"✂️ CẮT CÚP TỶ LỆ VÀNG: {crop_desc}",
            f"😃 NỤ CƯỜI & CẢM XÚC: {emotion_desc}",
            f"🎨 BẢNG MÀU PALETTE: {palette_str} (Color Harmony: {harmony_score}/100)",
            f"👀 CHÂN DỤNG & MẮT: {face.get('description', 'N/A')}",
            f"📐 ĐƯỜNG CHÂN TRỜI: {horizon_str}",
            f"🌸 XÓA PHÔNG (BOKEH/DOF): {bokeh.get('description', 'N/A')}",
            f"🔊 NHIỄU ISO (NOISE): {noise.get('description', 'N/A')}",
            f"☀️ CLIPPING & RANGE: {clip.get('description', 'N/A')}",
            f"🎨 TÔNG MÀU: {color.get('toneStatus', 'N/A')} | Sắc độ: {color.get('satStatus', 'N/A')}",
            f"📐 BỐ CỤC: {critique.get('composition')}",
            f"--------------------------------------------------",
            f"{reason_text}"
        ]
        self.preview_panel.render_details("\n".join(detail_lines))

    def _on_delete_photo(self, base_name):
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
        self.photo_list_view.populate(self.photos_data, filter_choice="Tất cả")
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

    def _run_full_analysis(self):
        if self.is_processing:
            return

        target_dir = self.sidebar.dir_entry.get().strip()
        if not os.path.exists(target_dir):
            messagebox.showerror("Lỗi", f"Thư mục không tồn tại: {target_dir}")
            return

        self._set_ui_processing(True, "⚡ Đang phân tích TỔNG THỂ & Chạy Trọn Bộ 5 Mô Hình Mini-AI (8 Threads CPU)...")
        threading.Thread(target=self._worker_full_analysis, args=(target_dir,), daemon=True).start()

    def _worker_full_analysis(self, input_dir):
        try:
            pairs = scan_photo_pairs(input_dir)
            if not pairs:
                self.after(0, lambda: self._finish_worker("❌ Không tìm thấy file JPG/CR2 nào!"))
                return

            def real_time_progress(idx, total, path, res_pair):
                critique_rt = generate_dynamic_visual_critique(path, res_pair)
                res_pair["category"] = critique_rt.get("category", "Tất cả")
                res_pair["isRecommended"] = critique_rt.get("isRecommended", True)
                
                base_name = res_pair["pair"]["baseName"]
                photo_record = next((p for p in self.photos_data if p["baseName"] == base_name), None)

                if photo_record:
                    photo_record["analysis"] = res_pair
                    photo_record["category"] = critique_rt.get("category", "Tất cả")
                    photo_record["status"] = "⭐ Đề xuất chọn" if critique_rt.get("isRecommended", True) else "⚠️ Chưa đạt"
                    
                    self.after(0, lambda p_rec=photo_record: self.photo_list_view.update_single_row(p_rec["baseName"], p_rec))

                progress_pct = (float(idx) / float(total))
                self.after(0, lambda i=idx, t=total, b=base_name, p_val=progress_pct: (
                    self.status_label.configure(text=f"⏳ Đang phân tích đa luồng ({i}/{t}): {b}.JPG..."),
                    self.progressbar.set(p_val)
                ))

            analyzed = analyze_photos_batch_parallel(
                pairs, 
                max_workers=8, 
                progress_callback=real_time_progress, 
                folder_path=input_dir
            )

            dedup_results = deduplicate_photos(analyzed, threshold_distance=self.sidebar.threshold_val.get())
            best_shots = dedup_results.get("bestShots", [])
            best_names = {b["pair"]["baseName"] for b in best_shots if b.get("pair")}

            for photo in self.photos_data:
                if photo["baseName"] not in best_names:
                    photo["status"] = "🗑️ Đề xuất xóa (Trùng lặp)"
                    photo["isDuplicateDelete"] = True
                    photo["bestDuplicateName"] = best_shots[0]["pair"]["baseName"] if best_shots else "Best Shot"
                    self.after(0, lambda p_rec=photo: self.photo_list_view.update_single_row(p_rec["baseName"], p_rec))

            self.after(0, lambda: self._finish_worker("✅ Đã hoàn thành phân tích TỔNG THỂ & Chạy Trọn Bộ 5 Mini-AI!"))

        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._finish_worker(f"❌ Lỗi phân tích: {err_msg}"))

    def _export_filtered(self):
        if not self.photos_data:
            messagebox.showwarning("Thông báo", "Vui lòng chọn thư mục và phân tích ảnh trước khi xuất!")
            return

        stars_str = self.sidebar.min_stars_val.get()
        min_stars = 3
        if "★5" in stars_str:
            min_stars = 5
        elif "★4" in stars_str:
            min_stars = 4

        tqi_str = self.sidebar.min_tqi_val.get()
        min_tqi = int(tqi_str.replace("TQI >=", "").strip()) if "TQI" in tqi_str else 65

        cat_filter = self.sidebar.category_export_val.get()
        mode_text = self.sidebar.export_mode_val.get()
        export_mode = "move" if "Move" in mode_text else "copy"
        out_dir = r"d:\Canon 5D2\ImageSelected"

        self._set_ui_processing(True, f"📤 Đang xuất ảnh theo bộ lọc & Ghi Metadata Sidecar XMP Adobe Lightroom...")
        
        try:
            res = export_filtered_photos(
                out_dir, 
                self.photos_data, 
                min_stars=min_stars, 
                min_tqi=min_tqi, 
                category_filter=cat_filter, 
                is_dry_run=False, 
                export_mode=export_mode
            )

            for photo in self.photos_data:
                matching_selected = next((p for p in res.get("selectedPhotos", []) if p["baseName"] == photo["baseName"]), None)
                if matching_selected:
                    photo["status"] = "✅ Đã xuất"
                    self.photo_list_view.update_single_row(photo["baseName"], photo)

            count = len(res.get("selectedPhotos", []))
            self._finish_worker(f"✅ Đã xuất {count} bức ảnh + File Metadata XMP vào ImageSelected ({mode_text})!")
            messagebox.showinfo("Xuất ảnh thành công", f"Đã xuất thành công {count} bức ảnh + File XMP đồng bộ Lightroom vào:\n{out_dir}")

        except Exception as e:
            self._finish_worker(f"❌ Lỗi xuất ảnh: {e}")

    def _finish_worker(self, status_msg):
        self._set_ui_processing(False, status_msg)
        self.photo_list_view.populate(self.photos_data, filter_choice="Tất cả")
