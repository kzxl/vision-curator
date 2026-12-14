"""
src/core/thumbnail_manager.py - Two-tier (RAM + disk) thumbnail cache with embedded-preview reading for RAW files.
"""

import os
import io
from PIL import Image

from src.core import formats

THUMB_WIDTH = 240
THUMB_HEIGHT = 160
THUMB_DIR_NAME = ".curation_thumbnails"

# A TIFF-based negative carries its previews as JPEG segments near the start of the file. How many there are,
# and which one comes first, differs between bodies, so only the head of the file is read and the largest
# complete segment wins. A segment that starts inside the window but does not finish is skipped, not truncated.
EMBEDDED_JPEG_SCAN_BYTES = 8 * 1024 * 1024

JPEG_SOI = b"\xFF\xD8\xFF"
JPEG_EOI = b"\xFF\xD9"

# Cache trong bộ nhớ RAM (In-Memory Cache)
_MEM_CACHE = {}
_MAX_MEM_CACHE_SIZE = 1000

def get_thumbnail_dir(folder_path):
    """Lấy hoặc tạo thư mục chứa thumbnail trong thư mục ảnh nguồn"""
    thumb_dir = os.path.join(folder_path, THUMB_DIR_NAME)
    try:
        os.makedirs(thumb_dir, exist_ok=True)
    except Exception:
        pass
    return thumb_dir

def get_thumbnail_file_path(image_path):
    """Tính đường dẫn file thumbnail trên đĩa"""
    folder_path = os.path.dirname(image_path)
    file_name = os.path.basename(image_path)
    base_name, _ = os.path.splitext(file_name)
    
    thumb_dir = get_thumbnail_dir(folder_path)
    thumb_filename = f"thumb_{base_name}.jpg"
    return os.path.join(thumb_dir, thumb_filename)

def _complete_jpegs(data):
    """Non-overlapping JPEG slices fully contained in `data`, in file order."""
    segments = []
    cursor = 0
    while True:
        start = data.find(JPEG_SOI, cursor)
        if start == -1:
            return segments
        end = data.find(JPEG_EOI, start)
        if end == -1:
            return segments  # the rest of the file is outside the window; anything cut off is undecodable
        segments.append(data[start:end + 2])
        cursor = end + 2

def extract_embedded_jpeg(raw_path, limit=EMBEDDED_JPEG_SCAN_BYTES):
    """
    The largest complete embedded JPEG inside the first `limit` bytes of a RAW file (byte scan, no decoder).

    The preview is picked by size rather than by position: the IFD thumbnail is always the smaller JPEG, but
    which one a vendor writes first differs between Canon, Nikon and Sony bodies.
    """
    try:
        with open(raw_path, "rb") as f:
            data = f.read(limit)
    except Exception as e:
        print(f"⚠️ Failed to read embedded JPEG from {raw_path}: {e}")
        return None

    candidates = _complete_jpegs(data)
    if not candidates:
        print(f"⚠️ No complete embedded JPEG within {limit} bytes of {raw_path}")
        return None
    return max(candidates, key=len)

def load_image_auto(image_path):
    """
    Open a PIL Image from any supported path: a plain preview, or the embedded JPEG of a RAW file.
    """
    if not image_path or not os.path.exists(image_path):
        return None

    if formats.is_raw(image_path):
        jpeg_bytes = extract_embedded_jpeg(image_path)
        if jpeg_bytes:
            return Image.open(io.BytesIO(jpeg_bytes))
        return None
    else:
        return Image.open(image_path)

def get_or_create_thumbnail(image_path, size=(THUMB_WIDTH, THUMB_HEIGHT)):
    """
    Lấy thumbnail từ RAM -> Đĩa (.curation_thumbnails) -> Sinh mới từ file nguồn (preview hoặc embedded JPEG của RAW).
    """
    if not image_path or not os.path.exists(image_path):
        return None

    # 1. Kiểm tra RAM Cache
    if image_path in _MEM_CACHE:
        return _MEM_CACHE[image_path]

    thumb_path = get_thumbnail_file_path(image_path)

    # 2. Kiểm tra Disk Cache
    if os.path.exists(thumb_path):
        try:
            pil_thumb = Image.open(thumb_path)
            pil_thumb.load() # Load bytes vào RAM
            if len(_MEM_CACHE) < _MAX_MEM_CACHE_SIZE:
                _MEM_CACHE[image_path] = pil_thumb
            return pil_thumb
        except Exception:
            pass

    # 3. Tạo mới thumbnail từ file nguồn (đọc trực tiếp hoặc trích embedded JPEG từ RAW)
    try:
        img = load_image_auto(image_path)
        if img is None:
            return None

        # Pillow draft mode / resize thumbnail
        img.thumbnail(size, Image.Resampling.LANCZOS)
        pil_thumb = img.convert("RGB")
        
        # Lưu ra file đĩa để tái sử dụng
        try:
            pil_thumb.save(thumb_path, "JPEG", quality=85, optimize=True)
        except Exception:
            pass

        # Lưu vào RAM cache
        if len(_MEM_CACHE) < _MAX_MEM_CACHE_SIZE:
            _MEM_CACHE[image_path] = pil_thumb
        return pil_thumb
    except Exception as e:
        print(f"⚠️ Không thể tạo thumbnail cho {image_path}: {e}")
        return None

def clear_thumbnail_cache():
    """Xóa sạch bộ nhớ đệm RAM"""
    global _MEM_CACHE
    _MEM_CACHE.clear()
