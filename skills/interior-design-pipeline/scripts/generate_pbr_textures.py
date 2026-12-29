#!/usr/bin/env python3
"""
Stage 3 — Generalized ArchViz 2K PBR Texture Pack Generator for Blender 4.5+ Cycles & EEVEE.

Generates 11 studio-grade seamless PBR texture sets (albedo + bump + roughness + alpha)
with customizable RGB palette overrides via JSON config so any interior project instantly
gets tactile European oak, chevron parquet, velvet velour, quilted bedding, chunky knit,
boucle, woven curtains, translucent roller blinds, perforated chair mesh, roller-painted
plaster, hardcover book spines, and minimalist laptop UI.

Usage:
  python generate_pbr_textures.py --out "<PROJECT>/03_blender/textures" [--palette palette.json] [--size 2048]
"""
import argparse
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


DEFAULT_PALETTE = {
    "floor_oak_rgb": [186, 148, 104],
    "furniture_oak_rgb": [238, 184, 124],
    "velour_rgb": [58, 84, 104],
    "bedspread_rgb": [224, 216, 204],
    "throw_knit_rgb": [163, 160, 154],
    "boucle_rgb": [188, 174, 155],
    "curtain_base_rgb": [182, 174, 162],
    "curtain_accent_rgb": [56, 78, 98],
    "curtain_dark_rgb": [50, 58, 68],
    "wall_plaster_rgb": [211, 203, 192],
    "roller_blind_rgb": [204, 202, 199],
}


def smooth_noise(h, w, gh, gw, seed_offset=0):
    r = np.random.default_rng(100 + seed_offset)
    grid = r.random((gh, gw), dtype=np.float32)
    pad = np.pad(grid, 2, mode="wrap")
    pim = Image.fromarray((pad * 255).astype(np.uint8), mode="L")
    scale_h = h / gh
    scale_w = w / gw
    full = np.array(
        pim.resize((int(round((gw + 4) * scale_w)), int(round((gh + 4) * scale_h))), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0
    oy = int(round(2 * scale_h))
    ox = int(round(2 * scale_w))
    return full[oy:oy + h, ox:ox + w]


def fbm(h, w, octaves=((8, 0.5), (16, 0.25), (32, 0.15), (64, 0.10)), base_seed=0):
    acc = np.zeros((h, w), dtype=np.float32)
    wsum = 0.0
    for idx, (freq, amp) in enumerate(octaves):
        acc += smooth_noise(h, w, freq, freq, base_seed + idx * 17) * amp
        wsum += amp
    return np.clip(acc / max(wsum, 1e-6), 0.0, 1.0)


def save_rgb(out_dir, arr, name, q=95):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(
        os.path.join(out_dir, name), quality=q, subsampling=0
    )


def save_gray(out_dir, arr, name, q=93):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="L").save(
        os.path.join(out_dir, name), quality=q
    )


def build_all(out_dir, pal, size=2048):
    os.makedirs(out_dir, exist_ok=True)
    S = int(size)
    half = max(512, S // 2)

    # 1. French Chevron Oak Parquet (individual plank tones + crisp V-grooves + satin roughness)
    print(f"[1/11] French Chevron Oak Parquet ({S}px)...")
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    n_cols, n_rows = 4, 12
    col_f = xx * n_cols
    col_id = np.floor(col_f).astype(np.int32)
    col_u = col_f - col_id
    sign = np.where((col_id % 2) == 0, 1.0, -1.0)
    v_slant = yy * n_rows + np.where(sign > 0, col_u, 1.0 - col_u) * 2.0
    row_id = np.floor(v_slant).astype(np.int32)
    row_u = v_slant - row_id
    plank_hash = ((col_id * 73856093) ^ (row_id * 19349663)) & 0xFFFF
    plank_tone = (plank_hash % 1000) / 1000.0 - 0.5
    plank_shift = (plank_hash * 31 % 1000) / 1000.0
    n_fine = fbm(S, S, ((16, 0.45), (48, 0.35), (128, 0.20)), base_seed=11)
    n_broad = fbm(S, S, ((6, 0.6), (16, 0.4)), base_seed=29)
    grain_wave = np.sin(((row_u + plank_shift * 5.1) * 14.0 + n_fine * 2.8 + np.sin((col_u + plank_shift * 3.7) * 4.5) * 0.7) * math.pi)
    grain = np.power(0.5 + 0.5 * grain_wave, 0.75) * 0.65 + n_fine * 0.35
    bevel = np.minimum(np.clip(np.minimum(col_u, 1.0 - col_u) / 0.014, 0, 1),
                       np.clip(np.minimum(row_u, 1.0 - row_u) / 0.032, 0, 1))
    fr, fg, fb = pal["floor_oak_rgb"]
    ao = 0.56 + 0.44 * np.power(bevel, 0.55)
    albedo = np.stack([
        (fr + plank_tone * 28 + (grain - 0.5) * 30 + (n_broad - 0.5) * 14) * ao,
        (fg + plank_tone * 23 + (grain - 0.5) * 26 + (n_broad - 0.5) * 11) * ao,
        (fb + plank_tone * 18 + (grain - 0.5) * 22 + (n_broad - 0.5) * 8) * ao,
    ], axis=-1)
    save_rgb(out_dir, albedo, "oak_chevron_albedo.jpg")
    save_gray(out_dir, bevel * 215.0 + grain * 32.0 + n_fine * 8.0, "oak_chevron_bump.jpg")
    save_gray(out_dir, (0.31 + plank_tone * 0.07 + (1.0 - grain) * 0.09 + (1.0 - bevel) * 0.35) * 255.0, "oak_chevron_rough.jpg")

    # 2. Straight-Grained Scandinavian Wotan Oak (fine linear fibers + delicate open oak pores, zero blotches!)
    print(f"[2/11] Straight-Grained Scandinavian Oak ({S}px)...")
    rng = np.random.default_rng(42)
    y = np.linspace(0, 1, S, dtype=np.float32)[:, None]

    def resize_noise(gh, gw, mode=Image.Resampling.BICUBIC):
        arr = rng.standard_normal((gh, gw)).astype(np.float32)
        arr = np.clip((arr * 0.22 + 0.5) * 255.0, 0, 255).astype(np.uint8)
        up = np.array(Image.fromarray(arr, mode="L").resize((S, S), mode), dtype=np.float32) / 255.0
        return (up - 0.5) / 0.22

    n_low = resize_noise(16, 4)
    n_med = resize_noise(128, 16)
    n_fib = resize_noise(512, 32)
    n_pore = resize_noise(1024, 128, Image.Resampling.BILINEAR)
    rings = np.power(np.sin((y * 26.0 + n_low * 0.45 + n_med * 0.08) * 2.0 * math.pi) * 0.5 + 0.5, 0.72)
    fine_g = np.clip(0.5 + 0.28 * n_fib + 0.14 * n_med, 0.0, 1.0)
    pores_im = Image.fromarray(((n_pore < -1.75).astype(np.uint8) * 255), mode="L").filter(ImageFilter.BoxBlur(2))
    pores = np.array(pores_im, dtype=np.float32) / 255.0
    stave_tone = np.array([0.96, 1.03, 0.98, 1.01], dtype=np.float32)[np.clip(np.floor(y * 4.0).astype(int), 0, 3)]
    val = np.clip(0.52 + 0.18 * (rings - 0.5) + 0.16 * (fine_g - 0.5) - 0.22 * pores, 0.22, 0.88) * stave_tone
    or_, og_, ob_ = pal["furniture_oak_rgb"]
    save_rgb(out_dir, np.stack([val * or_, val * og_, val * ob_], axis=-1), "wotan_oak_albedo.jpg")
    save_gray(out_dir, (0.55 + 0.22 * (fine_g - 0.5) - 0.48 * pores) * 255.0, "wotan_oak_bump.jpg")
    save_gray(out_dir, (0.40 + 0.14 * (1.0 - rings) + 0.28 * pores) * 255.0, "wotan_oak_rough.jpg")

    # 3. Mottled Brushed Velour Upholstery
    print(f"[3/11] Mottled Brushed Velour ({S}px)...")
    c1 = fbm(S, S, ((4, 0.45), (10, 0.35), (24, 0.20)), base_seed=71)
    c2 = fbm(S, S, ((12, 0.5), (36, 0.3), (96, 0.2)), base_seed=83)
    mic = smooth_noise(S, S, 256, 256, seed_offset=97)
    mottle = (c1 - 0.5) * 1.15 + (c2 - 0.5) * 0.55
    vr, vg, vb = pal["velour_rgb"]
    save_rgb(out_dir, np.stack([
        vr + mottle * 24 + (mic - 0.5) * 6,
        vg + mottle * 28 + (mic - 0.5) * 6,
        vb + mottle * 30 + (mic - 0.5) * 6,
    ], axis=-1), "velour_blue_albedo.jpg")
    save_gray(out_dir, (0.68 + mottle * 0.16 + (mic - 0.5) * 0.08) * 255.0, "velour_blue_rough.jpg")
    save_gray(out_dir, 128.0 + (c2 - 0.5) * 45.0 + (mic - 0.5) * 55.0, "velour_blue_bump.jpg")

    # 4. Quilted Bedspread
    print(f"[4/11] Quilted Bedspread ({S}px)...")
    qy, qx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    cu, cv = (qx * 10.0) % 1.0, (qy * 10.0) % 1.0
    puff = np.power(np.sin(cu * math.pi) * np.sin(cv * math.pi), 0.38)
    wr = fbm(S, S, ((5, 0.55), (12, 0.30), (28, 0.15)), base_seed=111)
    weave = 0.5 + 0.25 * np.sin(qx * 640 * math.pi) + 0.25 * np.sin(qy * 640 * math.pi)
    stitch = ((cu < 0.015) | (cu > 0.985) | (cv < 0.015) | (cv > 0.985)).astype(np.float32)
    shade = 0.89 + 0.11 * puff + (wr - 0.5) * 0.06 - stitch * 0.06
    br, bg_, bb = pal["bedspread_rgb"]
    save_rgb(out_dir, np.stack([br * shade + (weave - 0.5) * 4, bg_ * shade + (weave - 0.5) * 4, bb * shade + (weave - 0.5) * 4], axis=-1), "bedspread_quilted_albedo.jpg")
    save_gray(out_dir, puff * 180.0 + wr * 45.0 + weave * 18.0 - stitch * 45.0, "bedspread_quilted_bump.jpg")

    # 5. Chunky Ribbed Knit Throw
    print(f"[5/11] Chunky Knit Throw ({S}px)...")
    ky, kx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    yarn = 0.55 * (0.5 + 0.5 * np.sin(kx * 72.0 * math.pi)) + 0.45 * (0.5 + 0.5 * np.sin((ky * 140.0 + np.abs((kx * 36.0) % 1.0 - 0.5) * 2.2) * math.pi))
    kv = fbm(S, S, ((8, 0.5), (24, 0.5)), base_seed=131)
    tr, tg, tb = pal["throw_knit_rgb"]
    delta = (yarn - 0.5) * 42.0 + (kv - 0.5) * 16.0
    save_rgb(out_dir, np.stack([tr + delta, tg + delta, tb + delta], axis=-1), "throw_knit_albedo.jpg")
    save_gray(out_dir, yarn * 215.0 + kv * 35.0, "throw_knit_bump.jpg")

    # 6. Boucle Accent Pillow
    print(f"[6/11] Boucle Accent Fabric ({half}px)...")
    by, bx = np.mgrid[0:half, 0:half].astype(np.float32) / half
    bn = fbm(half, half, ((32, 0.4), (64, 0.35), (128, 0.25)), base_seed=151)
    bw = 0.5 + 0.25 * np.sin(bx * 96 * math.pi) + 0.25 * np.sin(by * 96 * math.pi)
    bval = 0.6 * bn + 0.4 * bw
    pr, pg, pb = pal["boucle_rgb"]
    save_rgb(out_dir, np.stack([pr + (bval - 0.5) * 38, pg + (bval - 0.5) * 36, pb + (bval - 0.5) * 34], axis=-1), "boucle_pillow_albedo.jpg")
    save_gray(out_dir, bval * 240.0, "boucle_pillow_bump.jpg")

    # 7. Heavy Linen Striped Curtain
    print(f"[7/11] Heavy Linen Curtain ({S}px)...")
    cy, cx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    v_bot = 1.0 - cy
    lx, ly = np.sin(cx * 420.0 * math.pi), np.sin(cy * 420.0 * math.pi)
    ln = fbm(S, S, ((12, 0.5), (48, 0.3), (128, 0.2)), base_seed=173)
    wc = (lx * 0.25 + ly * 0.25) * 6.0 + (ln - 0.5) * 14.0
    cbr, cbg, cbb = pal["curtain_base_rgb"]
    car, cag, cab = pal["curtain_accent_rgb"]
    cdr, cdg, cdb = pal["curtain_dark_rgb"]
    cr, cg, cb = np.full((S, S), cbr, np.float32) + wc, np.full((S, S), cbg, np.float32) + wc, np.full((S, S), cbb, np.float32) + wc
    pin = (v_bot < 0.115) & (((v_bot * 220.0) % 1.0) > 0.52)
    cr, cg, cb = np.where(pin, 214 + wc * 0.5, cr), np.where(pin, 209 + wc * 0.5, cg), np.where(pin, 200 + wc * 0.5, cb)
    for v0, v1, col_t in [
        (0.115, 0.128, (cdr, cdg, cdb)),
        (0.128, 0.146, (car, cag, cab)),
        (0.146, 0.156, (226, 222, 214)),
        (0.156, 0.180, (car, cag, cab)),
        (0.180, 0.188, (226, 222, 214)),
        (0.188, 0.198, (cdr, cdg, cdb)),
    ]:
        m = (v_bot >= v0) & (v_bot < v1)
        cr, cg, cb = np.where(m, col_t[0] + wc * 0.6, cr), np.where(m, col_t[1] + wc * 0.6, cg), np.where(m, col_t[2] + wc * 0.6, cb)
    save_rgb(out_dir, np.stack([cr, cg, cb], axis=-1), "curtain_striped_albedo.jpg")
    save_gray(out_dir, 128.0 + (lx + ly) * 42.0 + (ln - 0.5) * 40.0, "curtain_striped_bump.jpg")

    # 8. Translucent Woven Roller Blind
    print(f"[8/11] Woven Roller Blind ({half}px)...")
    ry, rx = np.mgrid[0:half, 0:half].astype(np.float32) / half
    rw = 0.5 + 0.25 * np.sin(rx * 280 * math.pi) + 0.25 * np.sin(ry * 280 * math.pi)
    rn = fbm(half, half, ((16, 0.5), (64, 0.5)), base_seed=191)
    rbr, rbg, rbb = pal["roller_blind_rgb"]
    rd = (rw - 0.5) * 16.0 + (rn - 0.5) * 10.0
    save_rgb(out_dir, np.stack([rbr + rd, rbg + rd, rbb + rd], axis=-1), "roller_blind_albedo.jpg")
    save_gray(out_dir, rw * 180.0 + rn * 50.0, "roller_blind_bump.jpg")

    # 9. Perforated Breathable Chair Mesh
    print("[9/11] Perforated Chair Mesh Alpha (512px)...")
    M = 512
    my, mx = np.mgrid[0:M, 0:M].astype(np.float32) / M
    u, v = (mx * 24.0) % 1.0, (my * 24.0) % 1.0
    dist_h = np.sqrt(((u - 0.5) * 2.0) ** 2 + ((v - 0.5) * 2.0) ** 2)
    alpha = np.where(dist_h > 0.58, 255.0, 28.0)
    alpha = np.array(Image.fromarray(alpha.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), dtype=np.float32)
    Image.fromarray(np.clip(alpha, 0, 255).astype(np.uint8), mode="L").save(os.path.join(out_dir, "chair_mesh_alpha.png"))
    mc = 42.0 + (alpha / 255.0) * 32.0
    save_rgb(out_dir, np.stack([mc, mc + 2, mc + 5], axis=-1), "chair_mesh_albedo.jpg")
    save_gray(out_dir, alpha, "chair_mesh_bump.jpg")

    # 10. Roller-Painted Matte Plaster Wall
    print(f"[10/11] Matte Wall Plaster ({half}px)...")
    pb_n = fbm(half, half, ((4, 0.6), (12, 0.4)), base_seed=211)
    ps_n = smooth_noise(half, half, 384, 384, seed_offset=223)
    wr_, wg_, wb_ = pal["wall_plaster_rgb"]
    save_rgb(out_dir, np.stack([
        wr_ + (pb_n - 0.5) * 7 + (ps_n - 0.5) * 3,
        wg_ + (pb_n - 0.5) * 7 + (ps_n - 0.5) * 3,
        wb_ + (pb_n - 0.5) * 6 + (ps_n - 0.5) * 3,
    ], axis=-1), "wall_greige_albedo.jpg")
    save_gray(out_dir, 128.0 + (ps_n - 0.5) * 90.0 + (pb_n - 0.5) * 35.0, "wall_greige_bump.jpg")

    # 11. Hardcover Book Spines Atlas + Minimalist Laptop UI
    print("[11/11] Book Spines Atlas & Laptop UI...")
    atlas = Image.new("RGB", (1024, 1024), (240, 236, 228))
    draw = ImageDraw.Draw(atlas)
    book_cols = [
        ((34, 46, 66), (218, 200, 165)),
        ((42, 43, 46), (225, 222, 216)),
        ((142, 58, 44), (235, 224, 206)),
        ((218, 212, 202), (48, 46, 44)),
        ((58, 72, 62), (222, 206, 174)),
        ((96, 86, 76), (236, 232, 224)),
        ((46, 62, 78), (210, 214, 218)),
        ((186, 168, 144), (42, 40, 38)),
    ]
    sw = 128
    for idx, (bgc, fgc) in enumerate(book_cols):
        x0 = idx * sw
        draw.rectangle([x0, 0, x0 + sw - 1, 1023], fill=bgc)
        draw.rectangle([x0 + 10, 140, x0 + sw - 11, 152], fill=fgc)
        draw.rectangle([x0 + 10, 860, x0 + sw - 11, 872], fill=fgc)
        for k in range(18):
            y0 = 260 + k * 24
            w_bar = 22 + ((idx * 17 + k * 13) % 44)
            cx0 = x0 + (sw - w_bar) // 2
            draw.rectangle([cx0, y0, cx0 + w_bar, y0 + 7], fill=fgc)
    atlas.save(os.path.join(out_dir, "book_spines_atlas.jpg"), quality=94)

    ui = Image.new("RGB", (1024, 640), (34, 44, 62))
    du = ImageDraw.Draw(ui)
    for y_row in range(640):
        t = y_row / 640.0
        du.line([(0, y_row), (1024, y_row)], fill=(int(28 + 38 * t), int(42 + 44 * t), int(64 + 50 * t)))
    du.rounded_rectangle([96, 78, 928, 558], radius=18, fill=(246, 245, 242))
    du.rectangle([96, 78, 276, 558], fill=(235, 233, 228))
    for k in range(8):
        du.rounded_rectangle([320, 130 + k * 44, 860 - (k % 3) * 90, 152 + k * 44], radius=6, fill=(214, 216, 220))
    ui.save(os.path.join(out_dir, "laptop_screen_ui.jpg"), quality=94)
    print(f"PBR_PACK_READY: 11 texture sets written to {out_dir}")


def main():
    p = argparse.ArgumentParser(description="Generate 2K ArchViz PBR textures for Blender Cycles/EEVEE")
    p.add_argument("--out", required=True, help="Output textures directory")
    p.add_argument("--palette", help="Optional JSON file overriding RGB palette colors")
    p.add_argument("--size", type=int, default=2048, help="Base texture resolution (default 2048)")
    args = p.parse_args()
    pal = dict(DEFAULT_PALETTE)
    if args.palette and os.path.exists(args.palette):
        with open(args.palette, "r", encoding="utf-8") as f:
            pal.update(json.load(f))
    build_all(args.out, pal, size=args.size)


if __name__ == "__main__":
    main()
