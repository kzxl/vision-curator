"""
src/core/xmp_writer.py - Ghi file Metadata Sidecar XMP chuẩn Adobe Lightroom & Photoshop
Giúp tự động đồng bộ Rating (1-5 Sao) và Tag từ khóa AI vào Lightroom / Capture One / Photoshop.
"""

import os

XMP_TEMPLATE = """<x:xmpmeta xmlns:x="adobe:ns:meta/" x:xmptk="Antigravity AI Curation Studio">
 <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
  <rdf:Description rdf:about=""
    xmlns:xmp="http://ns.adobe.com/xap/1.0/"
    xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/"
    xmlns:dc="http://purl.org/dc/elements/1.1/"
   xmp:Rating="{stars}"
   xmp:CreatorTool="Canon 5D M2 AI Studio">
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

def write_adobe_xmp_sidecar(image_path, stars=5, tags=None, description=""):
    """
    Tạo hoặc cập nhật file .xmp sidecar tương ứng với file ảnh
    Ví dụ: IMG_9458.JPG -> IMG_9458.xmp
    """
    if not image_path:
        return None

    base_path, _ = os.path.splitext(image_path)
    xmp_path = f"{base_path}.xmp"

    if tags is None:
        tags = ["AI_Selected", "Canon5D2"]

    tags_rdf_lines = [f"     <rdf:li>{tag}</rdf:li>" for tag in tags]
    tags_rdf_str = "\n".join(tags_rdf_lines)

    xmp_content = XMP_TEMPLATE.format(
        stars=max(1, min(5, int(stars))),
        tags_rdf=tags_rdf_str,
        description=description.replace("<", "&lt;").replace(">", "&gt;")
    )

    try:
        with open(xmp_path, "w", encoding="utf-8") as f:
            f.write(xmp_content)
        return xmp_path
    except Exception as e:
        print(f"⚠️ Lỗi ghi file XMP {xmp_path}: {e}")
        return None
