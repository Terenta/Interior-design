#!/usr/bin/env python3
"""
Stage 0 — Deep Input Auditor for Interior Design Pipeline.
Safely inspects raw designer folders containing:
  - 2D floor plan PDFs / images
  - 3D wireframe screenshots
  - Giant designer collages (up to 35000px / 200 MB via PIL MAX_IMAGE_PIXELS=None)
  - Furniture specification / BOM PDFs (extracts text + embedded item thumbnails)
Outputs clean preview JPEGs and audit_summary.json ready for visual inspection.
"""
import argparse
import json
import os
from pathlib import Path

from PIL import Image

Image.MAX_IMAGE_PIXELS = None  # Safe handling of huge 2000-DPI Photoshop/Canva collages

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None


def safe_downscale(src_path: Path, dst_path: Path, max_side: int = 2400) -> dict:
    with Image.open(src_path) as im:
        orig_size = im.size
        im = im.convert("RGB")
        if max(im.size) > max_side:
            im.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        im.save(dst_path, quality=92, optimize=True)
        return {
            "source": str(src_path),
            "preview": str(dst_path),
            "original_px": list(orig_size),
            "preview_px": list(im.size),
            "size_mb": round(src_path.stat().st_size / 1048576, 2),
        }


def inspect_pdf(pdf_path: Path, out_dir: Path, slug: str) -> dict:
    info = {
        "source": str(pdf_path),
        "size_mb": round(pdf_path.stat().st_size / 1048576, 2),
        "pages": 0,
        "page_previews": [],
        "extracted_images": [],
        "text_by_page": [],
    }
    if fitz is None:
        info["warning"] = "PyMuPDF (fitz) is not installed; run `pip install pymupdf`."
        return info

    doc = fitz.open(pdf_path)
    info["pages"] = len(doc)
    img_counter = 0
    for idx, page in enumerate(doc, 1):
        txt = page.get_text("text").strip()
        info["text_by_page"].append({"page": idx, "chars": len(txt), "text": txt[:6000]})

        # Render high-res page preview (2.5x zoom for crisp plan dimensions & BOM readability)
        pix = page.get_pixmap(matrix=fitz.Matrix(2.5, 2.5), alpha=False)
        prev_p = out_dir / f"{slug}_page_{idx:02d}.png"
        pix.save(str(prev_p))
        info["page_previews"].append(str(prev_p))

        # Extract embedded raster thumbnails (ideal for BOM/Ведомость furniture photos!)
        seen_xrefs = set()
        for img in page.get_images(full=True):
            xref = img[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            base = doc.extract_image(xref)
            ext = base.get("ext", "jpeg")
            w, h = base.get("width", 0), base.get("height", 0)
            if w < 40 or h < 40:
                continue
            img_counter += 1
            thumb_p = out_dir / f"{slug}_item_{img_counter:02d}.{ext}"
            thumb_p.write_bytes(base["image"])
            info["extracted_images"].append({
                "file": str(thumb_p),
                "page": idx,
                "size": [w, h],
            })
    doc.close()
    return info


def main():
    parser = argparse.ArgumentParser(description="Stage 0: Audit interior design source folder")
    parser.add_argument("--input", required=True, help="Path to raw designer input folder")
    parser.add_argument("--out", required=True, help="Output folder for previews & audit_summary.json")
    parser.add_argument("--max-side", type=int, default=2400, help="Max preview dimension in px")
    args = parser.parse_args()

    in_dir = Path(args.input)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    summary = {"input_dir": str(in_dir), "pdfs": [], "images": [], "other_files": []}

    img_exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
    for idx, fpath in enumerate(sorted(in_dir.iterdir()), 1):
        if not fpath.is_file():
            continue
        ext = fpath.suffix.lower()
        safe_slug = f"{idx:02d}_" + "".join(c if c.isalnum() else "_" for c in fpath.stem)[:40].strip("_")
        if ext == ".pdf":
            print(f"[PDF]   {fpath.name}")
            summary["pdfs"].append(inspect_pdf(fpath, out_dir, safe_slug))
        elif ext in img_exts:
            print(f"[IMAGE] {fpath.name}")
            dst = out_dir / f"{safe_slug}_preview.jpg"
            summary["images"].append(safe_downscale(fpath, dst, max_side=args.max_side))
        else:
            summary["other_files"].append({
                "source": str(fpath),
                "size_mb": round(fpath.stat().st_size / 1048576, 2),
            })

    summary_path = out_dir / "audit_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nAUDIT_OK: {summary_path}")
    print(f"  PDFs: {len(summary['pdfs'])} | Images: {len(summary['images'])} | Other: {len(summary['other_files'])}")


if __name__ == "__main__":
    main()
