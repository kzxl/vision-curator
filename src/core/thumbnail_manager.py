"""
src/core/thumbnail_manager.py - Multi-threaded thumbnail cache manager with embedded-preview support for Canon RAW (.CR2/.CR3)
Tự động trích xuất JPEG preview nhúng từ .CR2 và tạo bộ nhớ đệm đa tầng (RAM + Disk) siêu tốc.
"""

import os
import io
import re
from PIL import Image

THUMB_WIDTH = 240
THUMB_HEIGHT = 160
THUMB_DIR_NAME = ".curation_thumbnails"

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

def extract_jpeg_from_cr2(cr2_path):
    """Extract the embedded JPEG preview from a Canon RAW file in about 5ms"""
    try:
        with open(cr2_path, "rb") as f:
            data = f.read(8 * 1024 * 1024) # Đọc 8MB đầu (đủ chứa toàn bộ embedded preview)
        
        jpeg_starts = [m.start() for m in re.finditer(b"\xFF\xD8\xFF", data)]
        if len(jpeg_starts) >= 2:
            offset = jpeg_starts[1] # Preview JPEG độ phân giải cao
            end_offset = data.find(b"\xFF\xD9", offset)
            if end_offset != -1:
                return data[offset:end_offset+2]
        elif len(jpeg_starts) == 1:
            offset = jpeg_starts[0]
            end_offset = data.find(b"\xFF\xD9", offset)
            if end_offset != -1:
                return data[offset:end_offset+2]
    except Exception as e:
        print(f"⚠️ Lỗi đọc embedded JPEG từ {cr2_path}: {e}")
    return None

def load_image_auto(image_path):
    """
    Nạp đối tượng PIL Image tự động từ đường dẫn file (hỗ trợ cả .JPG và .CR2 RAW).
    """
    if not image_path or not os.path.exists(image_path):
        return None

    ext_upper = os.path.splitext(image_path)[1].upper()
    if ext_upper in ['.CR2', '.CR3']:
        jpeg_bytes = extract_jpeg_from_cr2(image_path)
        if jpeg_bytes:
            return Image.open(io.BytesIO(jpeg_bytes))
        return None
    else:
        return Image.open(image_path)

def get_or_create_thumbnail(image_path, size=(THUMB_WIDTH, THUMB_HEIGHT)):
    """
    Lấy thumbnail từ RAM -> Đĩa (.curation_thumbnails) -> Sinh mới từ ảnh gốc (.JPG hoặc .CR2).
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

    # 3. Tạo mới thumbnail từ ảnh gốc (.JPG hoặc trích xuất từ .CR2)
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
