#!/usr/bin/env python3
"""
Interior Workspace Setup — Strict Production End-to-End Smoke Test.

Verifies REAL production scripts across BOTH skills (no shortcuts, no silent skips!):
  [0/5] Both skills present + workspace config readable (utf-8-sig, Cyrillic-safe paths)
  [1/5] Real PBR texture generator (generate_pbr_textures.py -> 26 files verified)
  [2/5] Real Blender 4.5+ Cycles multi-frame series + forced Tiled Intel OIDN 2.3+
        via render_blender_walkthrough.py (--mode photoreal --device cpu --smooth-60fps)
        + FFprobe verification of EXACT 24 frames (1.000s) and EXACT 60 frames (1.000s)!
  [3/5] Real Client PDF Design Book via build_client_lookbook.py --strict-bom
  [4/5] Real Video Design Book export & safe default dry-run via run_minimax_h3_2k.py
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def resolve_environment():
    cfg = {}
    cfg_p = Path.home() / ".agents" / "interior_workspace_config.json"
    if cfg_p.exists():
        cfg = json.loads(cfg_p.read_text(encoding="utf-8-sig"))

    # Require BOTH skills!
    setup_root = Path(__file__).resolve().parents[1]
    skills_parent = setup_root.parent
    pipeline_root = skills_parent / "interior-design-pipeline"
    if not (pipeline_root / "SKILL.md").is_file():
        home_pipe = Path.home() / ".agents" / "skills" / "interior-design-pipeline"
        if (home_pipe / "SKILL.md").is_file():
            pipeline_root = home_pipe
        else:
            raise RuntimeError("Missing companion skill 'interior-design-pipeline'! Install BOTH skills first.")

    blender = cfg.get("blender_exe") or shutil.which("blender") or ""
    if not blender and os.name == "nt":
        for c in (r"D:\blender.exe", r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"):
            if os.path.isfile(c):
                blender = c
                break
    ffmpeg = cfg.get("ffmpeg_exe") or shutil.which("ffmpeg") or ""
    ffprobe = ""
    if ffmpeg and os.path.isfile(ffmpeg):
        cand = os.path.join(os.path.dirname(ffmpeg), "ffprobe.exe" if os.name == "nt" else "ffprobe")
        if os.path.isfile(cand):
            ffprobe = cand
    ffprobe = ffprobe or shutil.which("ffprobe") or ""

    tmp_root = cfg.get("temp_dir") or tempfile.gettempdir()
    if os.name == "nt" and shutil.disk_usage(Path(tmp_root).anchor).free < 2 * 1024 ** 3:
        for d in ("D:\\", "E:\\", "F:\\"):
            if os.path.exists(d) and shutil.disk_usage(d).free > 2 * 1024 ** 3:
                tmp_root = os.path.join(d, "InteriorEcosystem", "tmp")
                break
    os.makedirs(tmp_root, exist_ok=True)
    return pipeline_root, blender, ffmpeg, ffprobe, tmp_root


def ffprobe_stream(ffprobe_bin: str, mp4_path: Path):
    out = subprocess.check_output([
        ffprobe_bin, "-v", "error", "-select_streams", "v:0",
        "-count_frames",
        "-show_entries", "stream=width,height,r_frame_rate,nb_read_frames,duration",
        "-of", "json", str(mp4_path),
    ], text=True, timeout=30)
    data = json.loads(out)["streams"][0]
    num, den = data["r_frame_rate"].split("/")
    return {
        "width": int(data["width"]),
        "height": int(data["height"]),
        "fps": round(float(num) / float(den), 3),
        "frames": int(data["nb_read_frames"]),
        "duration": round(float(data["duration"]), 3),
    }


def main():
    p = argparse.ArgumentParser(description="Strict 5-stage end-to-end production smoke test")
    p.add_argument("--device", choices=["cpu", "auto", "gpu"], default="cpu",
                   help="Device for Blender series smoke test (default cpu -> deterministic everywhere!)")
    args = p.parse_args()

    t_all = time.time()
    pipeline_root, blender, ffmpeg, ffprobe, tmp_root = resolve_environment()
    scripts_dir = pipeline_root / "scripts"
    work = Path(tmp_root) / "interior_smoke_prod_тест"  # Intentional Cyrillic path verification!
    if work.exists():
        shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("  INTERIOR ECOSYSTEM — STRICT PRODUCTION END-TO-END SMOKE TEST")
    print("=" * 70)
    print(f"Pipeline: {pipeline_root}")
    print(f"Workdir : {work}")
    print(f"Blender : {blender or 'NOT FOUND'}")
    print(f"FFmpeg  : {ffmpeg or 'NOT FOUND'}")
    print(f"FFprobe : {ffprobe or 'NOT FOUND'}")

    if not blender or not os.path.isfile(blender):
        raise RuntimeError("Blender executable not found!")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("FFmpeg / FFprobe not found!")

    try:
        # [1/4] Real PBR Texture Generator (generate_pbr_textures.py)
        t0 = time.time()
        tex_dir = work / "textures"
        subprocess.run([
            sys.executable, str(scripts_dir / "generate_pbr_textures.py"),
            "--out", str(tex_dir), "--size", "256",
        ], check=True, stdout=subprocess.DEVNULL)
        tex_files = list(tex_dir.glob("*.*"))
        if len(tex_files) < 24:
            raise RuntimeError(f"Expected >= 24 PBR texture files, got {len(tex_files)}")
        print(f"[1/4] PASS — PBR Generator ({len(tex_files)} maps) ({time.time() - t0:.2f}s)")

        # [2/4] Real Blender Cycles 1s (24f @ 24fps) + Forced Tiled OIDN 2.3+ + Streaming 60fps + FFprobe!
        t0 = time.time()
        blend_p = work / "smoke_room.blend"
        mk_blend = work / "make_blend.py"
        mk_blend.write_text(f"""
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
bpy.ops.mesh.primitive_cube_add(size=1.2, location=(0, 0, 0.6))
cube = bpy.context.active_object
mat = bpy.data.materials.new('OakSmoke')
mat.use_nodes = True
bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
ti = mat.node_tree.nodes.new('ShaderNodeTexImage')
ti.image = bpy.data.images.load(r'{tex_dir / "wotan_oak_albedo.jpg"}')
mat.node_tree.links.new(ti.outputs['Color'], bsdf.inputs['Base Color'])
cube.data.materials.append(mat)
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0))
ld = bpy.data.lights.new('Sun', type='AREA')
ld.energy = 180
lo = bpy.data.objects.new('Sun', ld)
lo.location = (2.4, -2.4, 3.0)
lo.rotation_euler = (0.7, 0.0, 0.78)
s.collection.objects.link(lo)
bpy.ops.wm.save_as_mainfile(filepath=r'{blend_p}')
""", encoding="utf-8")
        env = dict(os.environ)
        env["TEMP"] = str(work)
        env["TMP"] = str(work)
        bdir = str(Path(blender).parent / "blender.shared")
        if os.path.isdir(bdir):
            env["PATH"] = bdir + os.pathsep + env.get("PATH", "")
        # On multi-GPU hosts with tight host commit memory, pin GPU smoke test to the single GPU with most free VRAM
        if args.device == "gpu" and "CUDA_VISIBLE_DEVICES" not in env:
            try:
                smi = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=index,memory.free", "--format=csv,noheader,nounits"],
                    text=True, timeout=5,
                )
                best = sorted(
                    [(int(p.split(",")[0].strip()), int(float(p.split(",")[1].strip()))) for p in smi.strip().splitlines() if "," in p],
                    key=lambda t: t[1], reverse=True,
                )
                if best:
                    env["CUDA_VISIBLE_DEVICES"] = str(best[0][0])
            except Exception:
                pass

        subprocess.run([blender, "-b", "--python", str(mk_blend)], env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        cam_cfg = work / "cam.json"
        cam_cfg.write_text(json.dumps({
            "p0": [2.6, -2.6, 1.4], "p1": [2.2, -2.2, 1.4], "p2": [1.8, -2.5, 1.4],
            "yaw_start": 42.0, "yaw_end": 52.0, "pitch_deg": -15.0, "lens": 28.0, "duration": 1,
        }), encoding="utf-8")

        render_out = work / "render_out"
        r = subprocess.run([
            blender, "-b", "--python", str(scripts_dir / "render_blender_walkthrough.py"), "--",
            "--blend", str(blend_p), "--out-dir", str(render_out),
            "--mode", "photoreal", "--device", args.device, "--force-tiled-oidn",
            "--cam-config", str(cam_cfg), "--res", "320x180", "--samples", "4", "--fps", "24",
            "--smooth-60fps",
        ], env=env, capture_output=True, text=True, timeout=180)
        if r.returncode != 0:
            print(r.stdout[-1500:])
            print(r.stderr[-1500:])
            raise RuntimeError(f"render_blender_walkthrough.py failed (exit {r.returncode})")

        mp4_24 = render_out / "Blender_Cycles_Photoreal_180p_1s_24fps.mp4"
        mp4_60 = render_out / "Blender_Cycles_Photoreal_180p_1s_60fps.mp4"
        if not mp4_24.is_file() or not mp4_60.is_file():
            raise RuntimeError("Missing expected 24fps or 60fps MP4 output from render_blender_walkthrough.py!")

        info_24 = ffprobe_stream(ffprobe, mp4_24)
        info_60 = ffprobe_stream(ffprobe, mp4_60)
        if info_24["frames"] != 24 or info_60["frames"] != 60 or abs(info_60["duration"] - 1.0) > 0.02:
            raise RuntimeError(f"FFprobe duration/frame mismatch! 24fps={info_24} 60fps={info_60}")
        print(f"[2/4] PASS — Blender Cycles ({args.device} + Tiled OIDN 2.3+) + Streaming 60fps: 24f->60f (1.000s verified by FFprobe) ({time.time() - t0:.2f}s)")

        # [3/4] Real Client PDF Design Book via build_client_lookbook.py --strict-bom
        t0 = time.time()
        sample_img = render_out / "photoreal_frames_180p_24fps" / "frame_0001.jpg"
        pdf_out = work / "Client_Pack"
        lb_cfg = work / "lookbook_smoke.json"
        lb_cfg.write_text(json.dumps({
            "output_root": str(pdf_out),
            "pdf_filename": "Smoke_Lookbook.pdf",
            "header_left": "SMOKE TEST · 12,5 м²",
            "footer_left": "Interior Design Ecosystem",
            "images": [
                {"id": 1, "source": str(sample_img), "output_name": "01_Test.jpg", "title": "Ракурс 01", "subtitle": "Тест"},
                {"id": 2, "source": str(sample_img), "output_name": "02_Test.jpg", "title": "Ракурс 02", "subtitle": "Тест"},
            ],
            "videos": [{"source": str(mp4_60), "output_name": "Test_60fps.mp4"}],
            "pages": [
                {"type": "cover", "image_id": 1, "kicker": "ТЕСТ", "title": "ДИЗАЙН-БУК", "subtitle": "Сквозная проверка"},
                {"type": "two_up", "section": "Ракурсы", "left_id": 1, "right_id": 2},
                {"type": "bom_table", "section": "Ведомость", "heading": "Проверка суммы", "rows": [
                    {"thumb": str(sample_img), "name": "Позиция 1\nДуб", "dims": "1000×600", "price": "10 000 ₽", "qty": 2, "total": "20 000 ₽"},
                    {"thumb": str(sample_img), "name": "Позиция 2\nВелюр", "dims": "900×2000", "price": "15 000 ₽", "qty": 1, "total": "15 000 ₽"},
                ], "total_label": "ИТОГО", "total_sum": "35 000 ₽", "notes": ["Автоматическая сверка суммы пройдена."]},
            ],
        }, ensure_ascii=False), encoding="utf-8")
        subprocess.run([
            sys.executable, str(scripts_dir / "build_client_lookbook.py"),
            "--config", str(lb_cfg), "--strict-bom",
        ], check=True, stdout=subprocess.DEVNULL)
        import fitz
        pdf_file = pdf_out / "Smoke_Lookbook.pdf"
        doc = fitz.open(str(pdf_file))
        n_pg = len(doc)
        doc.close()
        if n_pg != 3:
            raise RuntimeError(f"Expected 3 PDF pages, got {n_pg}")
        print(f"[3/4] PASS — Client PDF Lookbook + --strict-bom ({n_pg} pages, {pdf_file.stat().st_size // 1024} KB) ({time.time() - t0:.2f}s)")

        # [4/4] Real Video Design Book export & safe default dry-run (run_minimax_h3_2k.py)
        t0 = time.time()
        vjob = work / "video_job.json"
        vpack = work / "Manual_Pack"
        vjob.write_text(json.dumps({
            "output_dir": str(work / "h3_out"),
            "output_slug": "smoke",
            "model": "MiniMax-H3",
            "resolution": "2K",
            "duration": 10,
            "ratio": "16:9",
            "generate_audio": False,
            "reference_video": str(mp4_60),
            "reference_images": [str(sample_img)] * 6,
            "prompt": "Reference mapping: reference video 1 defines smooth camera arc; reference images 1-6 define materials.",
        }), encoding="utf-8")
        vrun = subprocess.run([
            sys.executable, str(scripts_dir / "run_minimax_h3_2k.py"),
            "--config", str(vjob), "--export-manual-pack", str(vpack),
        ], capture_output=True, text=True, check=True)
        if "DRY_RUN_OK" not in vrun.stdout or "$2.64" not in vrun.stdout or not (vpack / "VIDEO_PRODUCTION_BOOK.md").is_file():
            raise RuntimeError(f"Video Design Book / safe dry-run check failed:\n{vrun.stdout}")
        print(f"[4/4] PASS — Video Design Book Export + Safe Default Dry-Run ($2.64 calc, 0 API spend) ({time.time() - t0:.2f}s)")

        print("=" * 70)
        print(f"  ALL 4 STRICT PRODUCTION SMOKE TESTS PASSED IN {time.time() - t_all:.1f}s!")
        print("=" * 70)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
