"""
src/core/xmp_writer.py - Adobe XMP sidecar writer for Lightroom Classic / Photoshop / Capture One.

Syncs star rating (1-5), Lightroom colour label and curation tags next to each exported frame.
"""

import os

from src.core import formats

XMP_TEMPLATE = """<x:xmpmeta xmlns:x="adobe:ns:meta/" x:xmptk="VisionCurator AI - Photo Curation Studio">
 <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
  <rdf:Description rdf:about=""
    xmlns:xmp="http://ns.adobe.com/xap/1.0/"
    xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/"
    xmlns:dc="http://purl.org/dc/elements/1.1/"
   xmp:Rating="{stars}"
   xmp:Label="{label}"
   xmp:CreatorTool="VisionCurator AI - Photo Curation Studio">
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
    Write the .xmp sidecar for an image and mirror it onto its RAW sibling when one exists.
    IMG_9458.JPG -> IMG_9458.xmp (+ IMG_9458.<RAW>.xmp when the negative is present).
    """
    if not image_path:
        return None

    base_path, _ = os.path.splitext(image_path)
    if formats.is_raw(image_path):
        # Lightroom reads a negative's metadata from IMG_1234.CR2.xmp, not from the bare IMG_1234.xmp
        xmp_path = f"{image_path}.xmp"
    else:
        xmp_path = f"{base_path}.xmp"

    if tags is None:
        tags = ["VisionCurator_AI", "AI_Curated"]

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

        # Mirror the rating onto a RAW sibling so Lightroom reads it for the negative too.
        # A RAW path already got its sidecar above, so only a preview needs the mirror.
        raw_path = None if formats.is_raw(image_path) else formats.locate_raw(image_path)
        if raw_path:
            raw_xmp = f"{raw_path}.xmp"
            with open(raw_xmp, "w", encoding="utf-8") as f:
                f.write(xmp_content)
            written_paths.append(raw_xmp)

        return written_paths
    except Exception as e:
        print(f"⚠️ Lỗi ghi file XMP {xmp_path}: {e}")
        return None
