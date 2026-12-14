"""
src/gui/main_window.py - Main Window Desktop Application (English UI - Lazy Load, Async Inspection & Interactive Nav)
"""

import os
import sys
import shutil
import threading
import tkinter as tk
from tkinter import messagebox, filedialog
import customtkinter as ctk

from src.core import categories
from src.core import config
from src.core import formats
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

# Appearance Theme
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("dark-blue")

def check_photo_selection_status(base_name, folder_name=None):
    folder_name = folder_name or config.get_default_folder_name()

    if formats.locate_preview(os.path.join(config.ai_select_dir(folder_name), "JPG", base_name)):
        return "🎨 AISelect"
    elif formats.locate_preview(os.path.join(config.image_selected_dir(), "JPG", base_name)):
        return "✅ ImageSelected"
    else:
        return "⚪ Unselected"

class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("⚡ VisionCurator AI - Photo Curation Studio")
        self.geometry("1400 x 880")
        self.minsize(1080, 720)
        self.configure(fg_color="#0F172A")

        self.selected_dir = config.default_source_dir()
        self.is_processing = False
        self.photos_data = []
        self.active_selection_base_name = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # 1. Sidebar Component
        self.sidebar = SidebarFrame(
            self,
            on_browse_dir=self._on_browse_dir,
            on_filter_change=self._on_filter_change,
            on_run_full_analysis=self._run_full_analysis,
            on_export_filtered=self._export_filtered,
            on_nav_section=self._on_nav_section
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        # 2. Main Container Frame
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
            on_delete_photo=self._on_delete_photo,
            on_promote_ai_select=self._on_promote_ai_select
        )
        self.preview_panel.grid(row=0, column=1, sticky="nsew", padx=8, pady=8)

        # 5. Status Bar
        self._build_statusbar()

        # 6. Bind Keyboard Shortcuts
        self.bind("<Up>", lambda e: self._navigate_photo(-1))
        self.bind("<Down>", lambda e: self._navigate_photo(1))
        self.bind("<Left>", lambda e: self._navigate_photo(-1))
        self.bind("<Right>", lambda e: self._navigate_photo(1))
        self.bind("<Delete>", lambda e: self._on_delete_photo(self.active_selection_base_name))
        self.bind("<space>", lambda e: self.preview_panel.open_zoom_viewer())

        self.after(300, self._load_photos_list)

    def _navigate_photo(self, step):
        filtered = self.photo_list_view.get_current_filtered_photos()
        if not filtered:
            return
        if not self.active_selection_base_name:
            self.photo_list_view._select_photo_card(filtered[0]["baseName"])
            return

        current_idx = -1
        for idx, p in enumerate(filtered):
            if p["baseName"] == self.active_selection_base_name:
                current_idx = idx
                break

        if current_idx != -1:
            target_idx = max(0, min(len(filtered) - 1, current_idx + step))
            target_base_name = filtered[target_idx]["baseName"]
            self.photo_list_view._select_photo_card(target_base_name)

    def _build_statusbar(self):
        self.status_frame = ctk.CTkFrame(self, height=36, corner_radius=0, fg_color="#0B1120")
        self.status_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=0, pady=0)
        self.status_frame.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(self.status_frame, text="⚡ VisionCurator AI Ready.", anchor="w", text_color="#94A3B8")
        self.status_label.grid(row=0, column=0, padx=16, pady=5, sticky="w")

        self.progressbar = ctk.CTkProgressBar(self.status_frame, width=220, progress_color="#06B6D4", fg_color="#1E293B")
        self.progressbar.grid(row=0, column=1, padx=16, pady=5, sticky="e")
        self.progressbar.set(0)

    def _on_browse_dir(self, selected_dir):
        self.selected_dir = selected_dir
        self._load_photos_list()

    def _on_filter_change(self, *args):
        criteria = self.sidebar.get_filter_criteria()
        self.photo_list_view.populate(self.photos_data, filter_choice=criteria)

    def _on_nav_section(self, section_name):
        folder_name = os.path.basename(self.selected_dir)

        if section_name == "dashboard":
            self.sidebar.filter_status_val.set("All Photos")
            self._on_filter_change()
        elif section_name == "stage1":
            self.sidebar.filter_status_val.set("ImageSelected")
            self._on_filter_change()
        elif section_name == "stage2":
            self.sidebar.filter_status_val.set("AISelect")
            self._on_filter_change()
        elif section_name == "imageselected":
            target = config.image_selected_dir()
            if os.path.exists(target):
                self.sidebar.set_directory_path(target)
                self._on_browse_dir(target)
            else:
                self.sidebar.filter_status_val.set("ImageSelected")
                self._on_filter_change()
        elif section_name == "aiselect":
            target = config.ai_select_dir(folder_name)
            if os.path.exists(target):
                self.sidebar.set_directory_path(target)
                self._on_browse_dir(target)
            else:
                self.sidebar.filter_status_val.set("AISelect")
                self._on_filter_change()
        elif section_name == "trash":
            target = config.trash_dir(folder_name)
            if os.path.exists(target):
                self.sidebar.set_directory_path(target)
                self._on_browse_dir(target)
            else:
                messagebox.showinfo("TrashQuarantine", f"No quarantined photos yet in TrashQuarantine/{folder_name}")

    def _on_promote_ai_select(self, base_name):
        photo = next((p for p in self.photos_data if p["baseName"] == base_name), None)
        if not photo:
            return

        folder_name = os.path.basename(self.selected_dir)
        ai_selection = [{
            "baseName": base_name,
            "title": f"Masterpiece {base_name}",
            "category": categories.OTHER,
            "categoryLabel": "Curated Selection",
            "composition": "Rule of Thirds & Balanced Subject",
            "lighting": "Natural Light",
            "reason": "Promoted to AISelect directly by Photographer"
        }]

        process_ai_selection(folder_name, ai_selection)
        photo["status"] = "🎨 AISelect"
        if photo["analysis"]:
            photo["analysis"]["stars"] = max(4, photo["analysis"].get("stars", 3))
        
        self.status_label.configure(text=f"✨ Promoted {base_name} to AISelect/{folder_name}!")
        self.photo_list_view.update_photo_row(base_name, photo["analysis"], photo["exif"], "🎨 AISelect")
        messagebox.showinfo("AISelect", f"Successfully promoted {base_name} to AISelect/{folder_name}!")

    def _load_photos_list(self):
        if not os.path.exists(self.selected_dir):
            self.status_label.configure(text=f"❌ Directory not found: {self.selected_dir}")
            return

        pairs = scan_photo_pairs(self.selected_dir)
        folder_name = os.path.basename(self.selected_dir)

        db_data = load_folder_db(self.selected_dir)
        db_cache = db_data.get("records", {}) if isinstance(db_data, dict) else {}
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

            preview_path = pair["previewPath"] if pair["previewPath"] else pair["rawPath"]
            self.photos_data.append({
                "stt": idx,
                "baseName": base_name,
                "previewPath": preview_path,
                "rawPath": pair["rawPath"],
                "status": status,
                "analysis": analysis,
                "exif": exif
            })

        self.photo_list_view.populate(self.photos_data, filter_choice=self.sidebar.get_filter_criteria())
        self.status_label.configure(text=f"📁 Loaded {len(self.photos_data)} photo pairs from '{folder_name}'.")

        if self.photos_data:
            first_photo = self.photos_data[0]
            self._on_photo_selected(first_photo["baseName"])

    def _on_photo_selected(self, base_name):
        """Instant image preview & Lazy Load asynchronous AI inspection"""
        photo = next((p for p in self.photos_data if p["baseName"] == base_name), None)
        if not photo:
            return

        image_path = photo["previewPath"]
        self.active_selection_base_name = base_name

        # 1. INSTANT PREVIEW (0ms delay on main UI thread)
        self.preview_panel.render_image(image_path, base_name=base_name, analysis=photo.get("analysis"))

        # 2. CHECK CACHE: If analysis is already in memory, display immediately!
        if photo["analysis"] and photo["exif"]:
            self._display_photo_details(photo)
            return

        # 3. LAZY LOADING STATE: Display loading placeholder while background thread runs
        self.preview_panel.set_analyzing_state(base_name)

        # 4. ASYNC BACKGROUND WORKER THREAD (Non-blocking)
        def async_worker():
            if not photo["analysis"]:
                photo["analysis"] = analyze_photo(image_path)
                photo["exif"] = get_exif_info(image_path)

            critique_res = generate_dynamic_visual_critique(image_path)

            # Ensure user hasn't selected another photo in the meantime
            if self.active_selection_base_name == base_name:
                self.after(0, lambda: self._display_photo_details(photo, critique_res))

        threading.Thread(target=async_worker, daemon=True).start()

    def _display_photo_details(self, photo, critique_res=None):
        base_name = photo["baseName"]
        image_path = photo["previewPath"]
        analysis = photo["analysis"]
        exif = photo["exif"]

        tqi = analysis.get("tqi", 70)
        sharpness = analysis.get("effectiveSharpness", analysis.get("sharpnessScore", 0))
        stars = "★" * analysis.get("stars", 3)
        status = photo["status"]

        if critique_res is None:
            critique_res = generate_dynamic_visual_critique(image_path)
        critique_reason = critique_res.get("reason", "") if isinstance(critique_res, dict) else str(critique_res)

        details_text = f"📸 FILE: {formats.display_name(base_name, image_path)}\n"
        details_text += f"--------------------------------------------------\n"
        details_text += f"🌟 Technical TQI Score: {tqi}/100 | Rating: {stars}\n"
        details_text += f"🎯 Focal Sharpness: {sharpness} | Exposure: {analysis.get('exposureStatus')}\n"
        details_text += f"📊 EXIF Meter: {exif.get('aperture', 'N/A')} | {exif.get('shutterSpeed', 'N/A')} | ISO {exif.get('iso', 'N/A')}\n"
        details_text += f"📌 Selection Status: {status}\n"
        details_text += f"--------------------------------------------------\n"
        details_text += f"👁️ AI VISION CRITIQUE & COMPOSITION:\n{critique_reason}\n"

        exif_str = f"{exif.get('aperture', 'f/5.6')}   {exif.get('shutterSpeed', '1/320s')}   ISO {exif.get('iso', '400')}   {exif.get('focalLength', '24mm')}"

        self.preview_panel.update_details(details_text, exif_text=exif_str, analysis=analysis)
        self.photo_list_view.update_photo_row(base_name, analysis, exif, status)

    def _run_full_analysis(self, target_dir):
        if self.is_processing:
            messagebox.showwarning("Warning", "AI Analysis process is currently running!")
            return

        self.selected_dir = target_dir
        self.is_processing = True
        self.sidebar.btn_analyze.configure(state="disabled", text="⏳ Running AI Vision Analysis...")

        def thread_target():
            pairs = scan_photo_pairs(self.selected_dir)
            total = len(pairs)

            def progress_callback(idx, count, preview_path, analysis):
                base_name = os.path.basename(preview_path).split('.')[0]
                critique_res = generate_dynamic_visual_critique(preview_path)
                critique_text = critique_res.get("reason", "") if isinstance(critique_res, dict) else str(critique_res)

                self.after(0, lambda: self.progressbar.set(idx / count))
                self.after(0, lambda: self.status_label.configure(text=f"⚡ AI Vision Inspecting: {formats.display_name(base_name, preview_path)} ({idx}/{count})"))
                self.after(0, lambda: self.preview_panel.update_processing_image_realtime(idx, count, preview_path, critique_text))

            analyzed = analyze_photos_batch_parallel(self.selected_dir, progress_callback=progress_callback)
            dedup_res = deduplicate_photos(analyzed)

            folder_name = os.path.basename(self.selected_dir)

            ai_selections = [
                {
                    "baseName": p["baseName"],
                    "title": f"Masterpiece {p['baseName']}",
                    "category": categories.OTHER,
                    "categoryLabel": "Photography",
                    "composition": p.get("composition", {}).get("description", "Natural Composition"),
                    "lighting": f"Lighting {p.get('exposureStatus')}",
                    "reason": "Top curated selection by AI Vision."
                }
                for p in dedup_res["bestShots"][:5]
            ]

            process_ai_selection(folder_name, ai_selections)

            for p in analyzed:
                sidecar_path = p.get("filePath") or (p.get("pair") or {}).get("previewPath")
                if sidecar_path:
                    write_adobe_xmp_sidecar(sidecar_path, stars=p.get("stars", 3), description=p.get("composition", {}).get("description"))

            self.after(0, self._on_analysis_complete)

        threading.Thread(target=thread_target, daemon=True).start()

    def _on_analysis_complete(self):
        self.is_processing = False
        self.sidebar.btn_analyze.configure(state="normal", text="⚡ START FULL AI ANALYSIS\n(Laplacian, EXIF, TQI & AI Vision)")
        self.progressbar.set(1.0)
        self.status_label.configure(text="✅ AI Vision Analysis Complete & Exported to AISelect!")
        messagebox.showinfo("Success", "Completed 2-Stage AI Vision Analysis and exported top picks to AISelect!")
        self._load_photos_list()

    def _export_filtered(self):
        dest_dir = filedialog.askdirectory(title="Select Destination Export Directory")
        if not dest_dir:
            return

        analyzed = analyze_photos_batch_parallel(self.selected_dir)
        photos_data = [{"analysis": p, "pair": p.get("pair")} for p in analyzed]

        res = export_filtered_photos(
            dest_dir,
            photos_data,
            min_stars=4,
            min_tqi=65,
            export_mode="copy"
        )

        messagebox.showinfo("Export Successful", f"Successfully exported {res['copiedFilesCount']} photo pairs to '{dest_dir}'!")

    def _on_delete_photo(self, base_name):
        if not messagebox.askyesno("Confirm Quarantine", f"Are you sure you want to move pair {base_name} to TrashQuarantine?"):
            return

        folder_name = os.path.basename(self.selected_dir)
        trash_dir = config.trash_dir(folder_name)
        os.makedirs(trash_dir, exist_ok=True)

        preview_src = formats.locate_preview(os.path.join(self.selected_dir, base_name))
        raw_src = formats.locate_raw(os.path.join(self.selected_dir, base_name))

        # Both members of the pair move together, whatever extensions they actually use
        for src in (preview_src, raw_src):
            if src:
                shutil.move(src, os.path.join(trash_dir, os.path.basename(src)))

        self.status_label.configure(text=f"🗑️ Moved photo pair {base_name} to TrashQuarantine/{folder_name}")
        self._load_photos_list()

if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()
