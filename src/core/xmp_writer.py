"""
src/core/xmp_writer.py - Ghi file Metadata Sidecar XMP chuẩn Adobe Lightroom & Photoshop
Hỗ trợ đồng bộ Rating (1-5 Sao), Nhãn màu Lightroom (Purple/Green/Red) và Tags AI vào Lightroom Classic / Capture One.
"""

import os

XMP_TEMPLATE = """<x:xmpmeta xmlns:x="adobe:ns:meta/" x:xmptk="Antigravity AI Curation Studio">
 <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
  <rdf:Description rdf:about=""
    xmlns:xmp="http://ns.adobe.com/xap/1.0/"
    xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/"
    xmlns:dc="http://purl.org/dc/elements/1.1/"
   xmp:Rating="{stars}"
   xmp:Label="{label}"
   xmp:CreatorTool="VisionCurator AI - Canon 5D Mark II Studio">
   <dc:subject>
    <rdf:Bag>
{tags_rdf}
    </rdf:Bag>
   </dc:subject>
   <dc:description>
    <rdf:Alt>
     <rdf:li xml:lang="x-default">{description}</rdf:li>
    </rdf:Alt>
   </dc:description>
  </rdf:Description>
 </rdf:RDF>
</x:xmpmeta>"""

def write_adobe_xmp_sidecar(image_path, stars=5, tags=None, description="", label="Purple"):
    """
    Tạo hoặc cập nhật file .xmp sidecar tương ứng với file ảnh (.JPG và .CR2).
    Ví dụ: IMG_9458.JPG -> IMG_9458.xmp (và IMG_9458.CR2.xmp nếu có)
    """
    if not image_path:
        return None

    base_path, ext = os.path.splitext(image_path)
    xmp_path = f"{base_path}.xmp"

    if tags is None:
        tags = ["VisionCurator_AI", "Canon_5D_Mark_II"]

    tags_rdf_lines = [f"     <rdf:li>{tag}</rdf:li>" for tag in tags]
    tags_rdf_str = "\n".join(tags_rdf_lines)

    xmp_content = XMP_TEMPLATE.format(
        stars=max(1, min(5, int(stars))),
        label=label,
        tags_rdf=tags_rdf_str,
        description=str(description).replace("<", "&lt;").replace(">", "&gt;")
    )

    written_paths = []
    try:
        with open(xmp_path, "w", encoding="utf-8") as f:
            f.write(xmp_content)
        written_paths.append(xmp_path)

        # Nếu có file RAW .CR2 cùng tên, tạo luôn .CR2.xmp cho Lightroom
        raw_path = f"{base_path}.CR2"
        if os.path.exists(raw_path):
            raw_xmp = f"{base_path}.CR2.xmp"
            with open(raw_xmp, "w", encoding="utf-8") as f:
                f.write(xmp_content)
            written_paths.append(raw_xmp)

        return written_paths
    except Exception as e:
        print(f"⚠️ Lỗi ghi file XMP {xmp_path}: {e}")
        return None
