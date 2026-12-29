#!/usr/bin/env python3
"""
Stage 2 — Minimalist Architectural Digest PDF Lookbook & Clean Client Delivery Pack Builder.
Driven entirely by a JSON config file (see examples/lookbook_config.example.json).
Outputs:
  <output_root>/
    Изображения/    — all approved photos mastered to 2560x1440 (4:4:4, crisp Lanczos + UnsharpMask)
    Видео/          — clean video folder (copies pure video(s) if provided, never overlays text)
    <pdf_filename>  — 10-page 16:9 minimalist beige/charcoal PDF Lookbook (2400x1350)
"""
import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageFilter, ImageFont

Image.MAX_IMAGE_PIXELS = None

PW, PH = 2400, 1350
# Warm gallery beige palette (matches approved Architectural Digest aesthetic)
BG_LIGHT = (249, 248, 245)    # #F9F8F5 warm gallery paper
BG_DARK  = (26, 28, 32)       # #1A1C20 deep evening gallery charcoal
INK      = (30, 32, 36)       # #1E2024 charcoal ink
MUTED    = (118, 114, 108)    # #76726C warm architectural grey
ACCENT   = (176, 146, 106)    # #B0926A warm oak / brass hairline
LINE     = (224, 220, 212)    # #E0DCD4 subtle hairline rule


def resolve_fonts():
    candidates = [
        (r"C:\Windows\Fonts\segoeuil.ttf", r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\seguisb.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-ExtraLight.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
    ]
    for light, reg, semi in candidates:
        if os.path.exists(reg):
            return (light if os.path.exists(light) else reg, reg, semi if os.path.exists(semi) else reg)
    return None, None, None


FONT_LIGHT, FONT_REG, FONT_SEMI = resolve_fonts()


def fnt(path, sz):
    if path and os.path.exists(path):
        return ImageFont.truetype(path, sz)
    return ImageFont.load_default()


def paste_fit(canvas, img_path, box, fit="cover"):
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    with Image.open(img_path) as im:
        im = im.convert("RGB")
        if fit == "cover":
            scale = max(bw / im.width, bh / im.height)
            nw, nh = int(im.width * scale), int(im.height * scale)
            im_r = im.resize((nw, nh), Image.Resampling.LANCZOS)
            cx = (nw - bw) // 2
            cy = (nh - bh) // 2
            canvas.paste(im_r.crop((cx, cy, cx + bw, cy + bh)), (x0, y0))
        else:
            im.thumbnail((bw, bh), Image.Resampling.LANCZOS)
            ox = x0 + (bw - im.width) // 2
            oy = y0 + (bh - im.height) // 2
            canvas.paste(im, (ox, oy))


def draw_header_footer(draw, header_left, section_title, footer_left, page_num, total_pages, dark=False):
    c_left = (168, 164, 158) if dark else MUTED
    c_acc  = (214, 182, 138) if dark else ACCENT
    c_line = (58, 60, 66) if dark else LINE
    c_foot = (150, 146, 140) if dark else MUTED

    draw.text((96, 54), header_left.upper(), font=fnt(FONT_SEMI, 22), fill=c_left)
    st = section_title.upper()
    st_w = draw.textbbox((0, 0), st, font=fnt(FONT_SEMI, 22))[2]
    draw.text((PW - 96 - st_w, 54), st, font=fnt(FONT_SEMI, 22), fill=c_acc)
    draw.line([(96, 96), (PW - 96, 96)], fill=c_line, width=2)

    pg_txt = f"{page_num:02d} / {total_pages:02d}"
    pw_txt = draw.textbbox((0, 0), pg_txt, font=fnt(FONT_REG, 20))[2]
    draw.text((PW - 96 - pw_txt, PH - 58), pg_txt, font=fnt(FONT_REG, 20), fill=c_foot)
    draw.text((96, PH - 58), footer_left, font=fnt(FONT_REG, 20), fill=c_foot)


def parse_money(val) -> float:
    s = str(val or "").replace("\xa0", "").replace(" ", "").replace(",", ".")
    m = re.search(r"(\d+(?:\.\d+)?)", s)
    return float(m.group(1)) if m else 0.0


def format_rub(amount: float) -> str:
    n = int(round(amount))
    return f"{n:,}".replace(",", " ") + " ₽"


def main():
    parser = argparse.ArgumentParser(description="Stage 2: Build minimalist PDF lookbook + clean client folder")
    parser.add_argument("--config", required=True, help="Path to lookbook_config.json")
    parser.add_argument("--strict-bom", action="store_true", help="Exit non-zero if provided total_sum disagrees with row totals")
    args = parser.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8-sig"))
    out_root = Path(cfg["output_root"])
    out_img = out_root / "Изображения"
    out_vid = out_root / "Видео"
    out_img.mkdir(parents=True, exist_ok=True)
    out_vid.mkdir(parents=True, exist_ok=True)
    out_pdf = out_root / cfg.get("pdf_filename", "Бук_Дизайн_проект.pdf")

    header_left = cfg.get("header_left", "ДИЗАЙН-ПРОЕКТ ИНТЕРЬЕРА")
    footer_left = cfg.get("footer_left", "Дизайн-концепция и визуализация интерьера")

    # 1. Master all images to 2560x1440 (4:4:4 crisp JPG)
    mastered = {}
    for item in cfg["images"]:
        idx = int(item["id"])
        src = Path(item["source"])
        dst = out_img / item["output_name"]
        with Image.open(src) as im:
            im = im.convert("RGB").resize((2560, 1440), Image.Resampling.LANCZOS)
            im = im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=40, threshold=2))
            im.save(dst, quality=96, subsampling=0, optimize=True)
        mastered[idx] = {
            "path": str(dst),
            "title": item.get("title", ""),
            "subtitle": item.get("subtitle", ""),
        }
    print(f"MASTERED {len(mastered)} photos -> {out_img}")

    # Copy any pure videos listed in config
    for v in cfg.get("videos", []):
        vsrc = Path(v["source"])
        if vsrc.exists():
            shutil.copy2(vsrc, out_vid / v["output_name"])
            print(f"COPIED VIDEO -> {out_vid / v['output_name']}")

    pages = []
    page_defs = cfg["pages"]
    total_pages = len(page_defs)

    for pg_idx, pdef in enumerate(page_defs, 1):
        ptype = pdef["type"]

        if ptype == "cover":
            p = Image.new("RGB", (PW, PH), (24, 26, 30))
            paste_fit(p, mastered[pdef["image_id"]]["path"], (0, 0, PW, PH), fit="cover")
            ov = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            for y in range(int(PH * 0.56), PH):
                frac = max(0.0, min(1.0, (y - PH * 0.56) / (PH * 0.44)))
                od.line([(0, y), (PW, y)], fill=(18, 20, 24, int(205 * (frac ** 1.35))))
            p = Image.alpha_composite(p.convert("RGBA"), ov).convert("RGB")
            d = ImageDraw.Draw(p)
            kicker = "  ".join(list(pdef.get("kicker", "ДИЗАЙН-ПРОЕКТ ИНТЕРЬЕРА").upper()))
            d.text((110, PH - 340), kicker, font=fnt(FONT_SEMI, 26), fill=(218, 198, 168))
            d.text((110, PH - 292), pdef["title"].upper(), font=fnt(FONT_LIGHT, 82), fill=(255, 255, 255))
            d.rectangle([110, PH - 178, 340, PH - 175], fill=(210, 178, 134))
            d.text((110, PH - 150), pdef.get("subtitle", ""), font=fnt(FONT_REG, 28), fill=(232, 229, 224))
            pages.append(p)

        elif ptype == "plan_spread":
            p = Image.new("RGB", (PW, PH), BG_LIGHT)
            d = ImageDraw.Draw(p)
            draw_header_footer(d, header_left, pdef.get("section", "Планировочное решение"), footer_left, pg_idx, total_pages)
            d.rectangle([96, 150, 1170, 950], fill=(255, 255, 255), outline=LINE, width=2)
            paste_fit(p, pdef["plan_2d_image"], (126, 180, 1140, 920), fit="contain")
            d.text((96, 972), pdef.get("left_caption", "01 · Обмерный план расстановки мебели"), font=fnt(FONT_SEMI, 24), fill=INK)

            d.rectangle([1230, 150, 2304, 950], fill=(242, 240, 236), outline=LINE, width=2)
            paste_fit(p, mastered[pdef["plan_3d_image_id"]]["path"], (1232, 152, 2302, 948), fit="cover")
            d.text((1230, 972), pdef.get("right_caption", "02 · Фотореалистичный 3D-план сверху"), font=fnt(FONT_SEMI, 24), fill=INK)

            specs = pdef.get("specs", [])
            if specs:
                d.line([(96, 1055), (2304, 1055)], fill=LINE, width=2)
                col_w = (2304 - 96) // len(specs)
                for i, sp in enumerate(specs):
                    cx = 96 + i * col_w
                    d.text((cx, 1082), sp["label"].upper(), font=fnt(FONT_SEMI, 19), fill=ACCENT)
                    d.text((cx, 1114), sp["value"], font=fnt(FONT_REG, 23), fill=INK)
            pages.append(p)

        elif ptype == "two_up":
            dark = bool(pdef.get("dark", False))
            p = Image.new("RGB", (PW, PH), BG_DARK if dark else BG_LIGHT)
            d = ImageDraw.Draw(p)
            draw_header_footer(d, header_left, pdef.get("section", ""), footer_left, pg_idx, total_pages, dark=dark)
            c_title = (248, 246, 242) if dark else INK
            c_sub   = (176, 172, 166) if dark else MUTED
            y0, y1 = 230, 834
            for x0, x1, key in [(96, 1170, "left_id"), (1230, 2304, "right_id")]:
                m = mastered[pdef[key]]
                paste_fit(p, m["path"], (x0, y0, x1, y1), fit="cover")
                if not dark:
                    d.rectangle([x0, y0, x1, y1], outline=LINE, width=2)
                d.text((x0, y1 + 26), m["title"], font=fnt(FONT_SEMI, 26), fill=c_title)
                d.text((x0, y1 + 64), m["subtitle"], font=fnt(FONT_REG, 22), fill=c_sub)
            pages.append(p)

        elif ptype == "hero_full":
            dark = bool(pdef.get("dark", True))
            p = Image.new("RGB", (PW, PH), BG_DARK if dark else BG_LIGHT)
            d = ImageDraw.Draw(p)
            draw_header_footer(d, header_left, pdef.get("section", ""), footer_left, pg_idx, total_pages, dark=dark)
            m = mastered[pdef["image_id"]]
            paste_fit(p, m["path"], (210, 128, PW - 210, 1236), fit="cover")
            d.text((210, 1258), f"{m['title']} — {m['subtitle']}" if m["subtitle"] else m["title"],
                   font=fnt(FONT_REG, 24), fill=(224, 220, 214) if dark else INK)
            pages.append(p)

        elif ptype == "details_triptych":
            p = Image.new("RGB", (PW, PH), BG_LIGHT)
            d = ImageDraw.Draw(p)
            draw_header_footer(d, header_left, pdef.get("section", "Материалы, фактуры и детали"), footer_left, pg_idx, total_pages)
            m1 = mastered[pdef["main_id"]]
            m2 = mastered[pdef["top_right_id"]]
            m3 = mastered[pdef["bottom_right_id"]]
            paste_fit(p, m1["path"], (96, 150, 1380, 1140), fit="cover")
            d.rectangle([96, 150, 1380, 1140], outline=LINE, width=2)
            d.text((96, 1164), m1["title"], font=fnt(FONT_SEMI, 23), fill=INK)

            paste_fit(p, m2["path"], (1430, 150, 2304, 622), fit="cover")
            d.rectangle([1430, 150, 2304, 622], outline=LINE, width=2)
            d.text((1430, 636), m2["title"], font=fnt(FONT_SEMI, 21), fill=INK)

            paste_fit(p, m3["path"], (1430, 690, 2304, 1140), fit="cover")
            d.rectangle([1430, 690, 2304, 1140], outline=LINE, width=2)
            d.text((1430, 1164), m3["title"], font=fnt(FONT_SEMI, 21), fill=INK)
            pages.append(p)

        elif ptype == "bom_table":
            p = Image.new("RGB", (PW, PH), BG_LIGHT)
            d = ImageDraw.Draw(p)
            draw_header_footer(d, header_left, pdef.get("section", "Ведомость комплектации"), footer_left, pg_idx, total_pages)
            d.text((96, 134), pdef.get("heading", "Сводная ведомость мебели и декора"), font=fnt(FONT_SEMI, 32), fill=INK)

            ty = 200
            cols = [96, 160, 330, 1260, 1570, 1790, 1980, 2304]
            headers = ["№", "Фото", "Наименование и материалы", "Размеры", "Цена", "Кол-во", "Сумма"]
            d.rectangle([96, ty, 2304, ty + 56], fill=(34, 37, 42))
            for i, htxt in enumerate(headers):
                d.text((cols[i] + 14, ty + 14), htxt, font=fnt(FONT_SEMI, 22), fill=(255, 255, 255))

            rows = pdef.get("rows", [])
            ry = ty + 56
            row_h = min(128, max(82, int(770 / max(len(rows), 1))))
            for idx_r, r in enumerate(rows):
                bg_r = (255, 255, 255) if idx_r % 2 == 0 else (245, 243, 239)
                d.rectangle([96, ry, 2304, ry + row_h], fill=bg_r, outline=LINE, width=1)
                d.text((cols[0] + 22, ry + row_h // 2 - 14), str(idx_r + 1), font=fnt(FONT_SEMI, 24), fill=ACCENT)
                tpath = r.get("thumb", "")
                if tpath and os.path.exists(tpath):
                    paste_fit(p, tpath, (cols[1] + 12, ry + 10, cols[2] - 16, ry + row_h - 10), fit="contain")
                lns = r["name"].split("\n")
                d.text((cols[2] + 14, ry + 20), lns[0], font=fnt(FONT_SEMI, 22), fill=INK)
                if len(lns) > 1:
                    d.text((cols[2] + 14, ry + 56), lns[1], font=fnt(FONT_REG, 19), fill=MUTED)
                d.text((cols[3] + 14, ry + row_h // 2 - 12), r.get("dims", ""), font=fnt(FONT_REG, 21), fill=INK)
                d.text((cols[4] + 14, ry + row_h // 2 - 12), r.get("price", ""), font=fnt(FONT_REG, 21), fill=INK)
                d.text((cols[5] + 44, ry + row_h // 2 - 12), str(r.get("qty", "")), font=fnt(FONT_REG, 21), fill=INK)
                d.text((cols[6] + 14, ry + row_h // 2 - 14), r.get("total", ""), font=fnt(FONT_SEMI, 23), fill=INK)
                ry += row_h

            d.rectangle([96, ry + 12, 2304, ry + 84], fill=(240, 236, 228), outline=ACCENT, width=2)
            d.text((126, ry + 32), pdef.get("total_label", "ИТОГО ПО ВЕДОМОСТИ"), font=fnt(FONT_SEMI, 26), fill=INK)

            calc_sum = sum(parse_money(r.get("total")) or (parse_money(r.get("price")) * float(r.get("qty") or 1)) for r in rows)
            tot_str = str(pdef.get("total_sum", "")).strip()
            if not tot_str and calc_sum > 0:
                tot_str = format_rub(calc_sum)
            elif tot_str and calc_sum > 0:
                given_sum = parse_money(tot_str)
                if abs(given_sum - calc_sum) > 1.0:
                    msg = f"BOM_TOTAL_MISMATCH_WARNING: provided total_sum='{tot_str}' ({given_sum:.0f}) != sum of rows ({calc_sum:.0f})"
                    print(msg, flush=True)
                    if args.strict_bom:
                        sys.exit(2)

            tw_tot = d.textbbox((0, 0), tot_str, font=fnt(FONT_SEMI, 32))[2]
            d.text((2274 - tw_tot, ry + 28), tot_str, font=fnt(FONT_SEMI, 32), fill=INK)

            for ni, note_ln in enumerate(pdef.get("notes", [])):
                d.text((96, ry + 108 + ni * 30), note_ln, font=fnt(FONT_REG, 20), fill=MUTED)
            pages.append(p)

    # Save crisp 16:9 landscape PDF
    tmp_dir = out_root / "_tmp_pdf_pages"
    tmp_dir.mkdir(exist_ok=True)
    pdf_doc = fitz.open()
    for i, pim in enumerate(pages, 1):
        jp = tmp_dir / f"page_{i:02d}.jpg"
        pim.save(jp, quality=94, subsampling=0)
        page = pdf_doc.new_page(width=841.89, height=473.56)
        page.insert_image(page.rect, filename=str(jp))
    pdf_doc.save(str(out_pdf), garbage=4, deflate=True)
    pdf_doc.close()
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"PDF_BOOK_SAVED: {out_pdf} ({out_pdf.stat().st_size / 1048576:.2f} MB, {len(pages)} pages)")


if __name__ == "__main__":
    main()
