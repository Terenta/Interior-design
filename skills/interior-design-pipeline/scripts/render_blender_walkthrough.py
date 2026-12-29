#!/usr/bin/env python3
"""
Stage 3 — Dual-Mode Blender 4.5+ Interior Walkthrough Engine.

Supports BOTH essential Blender production modes on ANY hardware (Windows/macOS/Linux):
  1) --mode schematic  (Fast PBR EEVEE Next, 1080p @ 60fps, ~1-2 min even on CPU laptops!)
     -> Ideal Video-to-Video reference for Higgsfield / Kling O1 / Google Flow / MiniMax-H3.
  2) --mode photoreal  (Full ArchViz Cycles Path Tracing, 2K 2560x1440 or 1080p @ 24/30fps)
     -> Auto-detects OptiX (RTX 20/30/40/50) vs CUDA (GTX 10/16) vs Metal (Apple Silicon) vs CPU.
     -> Auto-selects all GPUs with >= 2200 MiB free VRAM (zero OOM on busy multi-GPU hosts).
     -> On RTX OptiX: uses native Tensor-Core GPU denoiser (~0.3s/frame).
     -> On GTX CUDA / CPU / low-commit Windows: automatically uses tiled Intel OIDN 2.3+
        (maxMemoryMB=384, Combined+Albedo+Normal) + linear HDR Fog Glow + native AgX!
     -> 100% resumable frame-by-frame + optional --smooth-60fps (DIS optical flow to 60fps!).

Usage:
  Schematic 60fps reference (preview or full):
    blender -b --python render_blender_walkthrough.py -- --blend room.blend --out-dir out/ --mode schematic --preview
    blender -b --python render_blender_walkthrough.py -- --blend room.blend --out-dir out/ --mode schematic

  Photoreal ArchViz 2K Cycles cinema walkthrough:
    blender -b --python render_blender_walkthrough.py -- --blend room.blend --out-dir out/ --mode photoreal --res 2560x1440 --samples 32 --fps 24 --preview
    blender -b --python render_blender_walkthrough.py -- --blend room.blend --out-dir out/ --mode photoreal --res 2560x1440 --samples 32 --fps 24 --smooth-60fps
"""
import argparse
import json
import math
import os
import platform
import subprocess
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)


def trap_ease(u: float, ramp: float = 0.12) -> float:
    """Smooth C2 cosine ease-in/out on [0, ramp] and [1-ramp, 1], strictly linear in cruise."""
    if u <= 0.0:
        return 0.0
    if u >= 1.0:
        return 1.0
    r = ramp
    total_area = 1.0 - r
    if u < r:
        area = 0.5 * u - (r / (2.0 * math.pi)) * math.sin(math.pi * u / r)
    elif u <= 1.0 - r:
        area = 0.5 * r + (u - r)
    else:
        t = 1.0 - u
        rem = 0.5 * t - (r / (2.0 * math.pi)) * math.sin(math.pi * t / r)
        area = total_area - rem
    return area / total_area


def query_nvidia_free_vram():
    """Returns dict mapping normalized PCI bus ID (e.g. '0000:01:00') -> (gpu_name, free_mib)."""
    res = {}
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=pci.bus_id,name,memory.free", "--format=csv,noheader,nounits"],
            text=True, timeout=5,
        )
        for line in out.strip().splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) == 3:
                bus_norm = parts[0].lower().split(".")[0][-10:]
                res[bus_norm] = (parts[1], int(float(parts[2])))
    except Exception:
        pass
    return res


def configure_cycles_devices(min_free_mib=2200):
    """
    Auto-configure Cycles backend:
      - RTX 20/30/40/50 -> OPTIX (RT Cores + native Tensor-Core GPU denoiser)
      - GTX 10/16       -> CUDA  (tiled CPU OIDN 384MB to avoid Windows commit OOM)
      - Apple Silicon   -> METAL (native GPU/OIDN)
      - No GPU          -> CPU   (tiled CPU OIDN 384MB)
    Returns (backend_name, enabled_gpu_count, has_rtx_tensor_cores).
    """
    prefs = bpy.context.preferences.addons["cycles"].preferences
    vram_map = query_nvidia_free_vram()
    has_rtx = any("rtx" in name.lower() or "ada" in name.lower() or "l40" in name.lower() or "a100" in name.lower() or "h100" in name.lower()
                  for (name, _) in vram_map.values())

    candidates = []
    if vram_map:
        candidates = ["OPTIX", "CUDA"] if has_rtx else ["CUDA"]
    elif platform.system() == "Darwin":
        candidates = ["METAL"]
    else:
        candidates = ["OPTIX", "CUDA", "HIP", "ONEAPI"]

    for backend in candidates:
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
        except Exception:
            continue
        enabled = 0
        for dev in prefs.devices:
            if dev.type == backend:
                matched_free = None
                dev_low = dev.id.lower()
                for bus_key, (_, free_mb) in vram_map.items():
                    if bus_key in dev_low:
                        matched_free = free_mb
                        break
                if matched_free is None or matched_free >= min_free_mib:
                    dev.use = True
                    enabled += 1
                    print(f"CYCLES_DEVICE_ENABLED: {backend} | {dev.id} (free={matched_free} MiB)")
                else:
                    dev.use = False
                    print(f"CYCLES_DEVICE_SKIPPED_LOW_VRAM: {dev.id} (free={matched_free} MiB < {min_free_mib} MiB)")
            else:
                dev.use = False
        if enabled > 0:
            bpy.context.scene.cycles.device = "GPU"
            return backend, enabled, has_rtx

    prefs.compute_device_type = "NONE"
    bpy.context.scene.cycles.device = "CPU"
    print("CYCLES_DEVICE_FALLBACK: CPU (no eligible GPU detected)")
    return "CPU", 0, False


def setup_camera_rig(scene, cam_cfg, fps, duration, shutter):
    n_frames = fps * duration
    for obj in list(bpy.data.objects):
        if obj.type == "CAMERA":
            bpy.data.objects.remove(obj, do_unlink=True)

    cdata = bpy.data.cameras.new("Cam_ArchViz_Walkthrough")
    cdata.lens = float(cam_cfg.get("lens", 17.5))
    cdata.sensor_width = 36.0
    if cam_cfg.get("use_dof", False):
        cdata.dof.use_dof = True
        cdata.dof.focus_distance = float(cam_cfg.get("focus_distance", 2.4))
        cdata.dof.aperture_fstop = float(cam_cfg.get("fstop", 5.6))

    cobj = bpy.data.objects.new("Cam_ArchViz_Walkthrough", cdata)
    scene.collection.objects.link(cobj)

    p0 = Vector(cam_cfg["p0"])
    p1 = Vector(cam_cfg["p1"])
    p2 = Vector(cam_cfg["p2"])
    yaw_start = float(cam_cfg["yaw_start"])
    yaw_end = float(cam_cfg["yaw_end"])
    pitch_rad = math.radians(float(cam_cfg.get("pitch_deg", -0.5)))
    ramp = float(cam_cfg.get("ramp", 0.12))

    max_dyaw = 0.0
    prev_yaw = None
    for f in range(1, n_frames + 1):
        u = (f - 1) / max(n_frames - 1, 1)
        s = trap_ease(u, ramp=ramp)
        om = 1.0 - s
        pos = (om * om) * p0 + (2.0 * om * s) * p1 + (s * s) * p2
        yaw_deg = yaw_start + s * (yaw_end - yaw_start)
        if prev_yaw is not None:
            max_dyaw = max(max_dyaw, abs(yaw_deg - prev_yaw))
        prev_yaw = yaw_deg

        cobj.location = pos
        cobj.rotation_mode = "XYZ"
        cobj.rotation_euler = (math.pi * 0.5 + pitch_rad, 0.0, math.radians(yaw_deg) - math.pi * 0.5)
        cobj.keyframe_insert(data_path="location", frame=f)
        cobj.keyframe_insert(data_path="rotation_euler", frame=f)

    if cobj.animation_data and cobj.animation_data.action:
        for fc in cobj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

    scene.camera = cobj
    scene.render.fps = fps
    scene.render.motion_blur_shutter = shutter
    print(f"CAMERA_RIG_READY: {n_frames}f @ {fps}fps | peak yaw={max_dyaw:.3f} deg/f ({max_dyaw * fps:.1f} deg/s)")
    return n_frames


def encode_mp4(frames_dir, out_mp4, fps, width, height, crf=15):
    level = "5.1" if width > 1920 else "4.2"
    subprocess.run([
        "ffmpeg", "-y", "-framerate", str(fps),
        "-i", os.path.join(frames_dir, "frame_%04d.jpg"),
        "-c:v", "libx264", "-preset", "slow" if crf <= 16 else "medium",
        "-crf", str(crf), "-profile:v", "high", "-level:v", level,
        "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-g", str(fps), "-bf", "2", "-movflags", "+faststart",
        out_mp4,
    ], check=True)
    print(f"MP4_ENCODED: {out_mp4} ({os.path.getsize(out_mp4) / 1048576:.2f} MB)")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Dual-Mode Blender 4.5+ Interior Walkthrough Renderer")
    p.add_argument("--blend", required=True, help="Input .blend scene file")
    p.add_argument("--out-dir", required=True, help="Output directory (pick a drive with ample free space!)")
    p.add_argument("--mode", choices=["schematic", "photoreal"], default="schematic",
                   help="schematic = fast EEVEE Next 60fps ref; photoreal = full Cycles ArchViz cinema")
    p.add_argument("--cam-config", help="Optional JSON file with p0, p1, p2, yaw_start, yaw_end, pitch_deg, lens, duration")
    p.add_argument("--res", default="", help="Override resolution WxH (defaults: 1920x1080 schematic, 2560x1440 photoreal)")
    p.add_argument("--samples", type=int, default=0, help="Override render samples (defaults: 12 schematic, 32 photoreal)")
    p.add_argument("--fps", type=int, default=0, help="Override FPS (defaults: 60 schematic, 24 photoreal)")
    p.add_argument("--preview", action="store_true", help="Render 4-6 checkpoint stills only")
    p.add_argument("--smooth-60fps", action="store_true", help="After photoreal 24/30fps render, also build 60fps DIS smooth MP4")
    p.add_argument("--force-tiled-oidn", action="store_true", help="Force 384MB tiled Intel OIDN 2.3+ even on RTX")
    p.add_argument("--start-frame", type=int, default=1)
    p.add_argument("--end-frame", type=int, default=0)
    return p.parse_args(argv)


def main():
    args = parse_args()
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)

    cam_cfg = {
        "p0": [3.46, 2.16, 1.32],
        "p1": [1.78, 1.28, 1.32],
        "p2": [1.52, 1.74, 1.32],
        "yaw_start": 212.0,
        "yaw_end": -12.0,
        "pitch_deg": -0.5,
        "lens": 17.5,
        "duration": 10,
        "ramp": 0.12,
        "use_dof": (args.mode == "photoreal"),
    }
    if args.cam_config and os.path.exists(args.cam_config):
        with open(args.cam_config, "r", encoding="utf-8") as cf:
            cam_cfg.update(json.load(cf))

    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.blend))
    scene = bpy.context.scene
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast" if args.mode == "photoreal" else "None"
    except Exception:
        pass
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95

    duration = int(cam_cfg.get("duration", 10))

    if args.mode == "schematic":
        res_str = args.res or "1920x1080"
        res_w, res_h = [int(x) for x in res_str.lower().split("x")]
        fps = args.fps or 60
        samples = args.samples or 12

        scene.render.engine = "BLENDER_EEVEE_NEXT"
        scene.eevee.taa_render_samples = samples
        try:
            scene.eevee.use_raytracing = False
            scene.eevee.use_gtao = True
        except Exception:
            pass
        scene.render.resolution_x = res_w
        scene.render.resolution_y = res_h
        scene.render.resolution_percentage = 100
        scene.render.use_motion_blur = not args.preview
        n_frames = setup_camera_rig(scene, cam_cfg, fps, duration, shutter=0.50)

        if args.preview:
            prev_dir = os.path.join(out_dir, "schematic_preview")
            os.makedirs(prev_dir, exist_ok=True)
            step = max(1, (n_frames - 1) // 5)
            for pf in [1, 1 + step, 1 + 2 * step, 1 + 3 * step, 1 + 4 * step, n_frames]:
                scene.frame_set(pf)
                out_p = os.path.join(prev_dir, f"schematic_f{pf:04d}_{(pf-1)/fps:.1f}s.jpg")
                scene.render.filepath = out_p
                bpy.ops.render.render(write_still=True)
                print(f"SCHEMATIC_PREVIEW_OK: {out_p}")
            return

        frames_dir = os.path.join(out_dir, f"schematic_frames_{fps}fps")
        os.makedirs(frames_dir, exist_ok=True)
        t0 = time.time()
        scene.frame_start = args.start_frame
        scene.frame_end = args.end_frame if args.end_frame > 0 else n_frames
        scene.render.filepath = os.path.join(frames_dir, "frame_")
        bpy.ops.render.render(animation=True)
        print(f"SCHEMATIC_RENDER_DONE: {scene.frame_end - scene.frame_start + 1}f in {time.time() - t0:.1f}s")
        mp4_out = os.path.join(out_dir, f"RefVideo_Schematic_{res_h}p_{duration}s_{fps}fps.mp4")
        encode_mp4(frames_dir, mp4_out, fps, res_w, res_h, crf=18)
        return

    # -----------------------------------------------------------------------
    # MODE B: PHOTOREAL ARCHVIZ CYCLES CINEMA
    # -----------------------------------------------------------------------
    res_str = args.res or "2560x1440"
    res_w, res_h = [int(x) for x in res_str.lower().split("x")]
    fps = args.fps or 24
    samples = args.samples or 32

    scene.render.engine = "CYCLES"
    backend, gpu_cnt, has_rtx = configure_cycles_devices(min_free_mib=2200)
    use_native_gpu_denoise = (backend == "OPTIX" and has_rtx and not args.force_tiled_oidn) or (backend == "METAL" and not args.force_tiled_oidn)

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.030
    scene.cycles.adaptive_min_samples = min(16, samples)
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_direct = 10.0
    scene.cycles.sample_clamp_indirect = 4.5
    try:
        scene.cycles.use_auto_scrambling_distance = False
        scene.cycles.scrambling_distance = 0.25
    except Exception:
        pass
    scene.cycles.use_auto_tile = False
    scene.render.use_persistent_data = True
    scene.render.resolution_x = res_w
    scene.render.resolution_y = res_h
    scene.render.resolution_percentage = 100
    scene.render.use_motion_blur = not args.preview
    n_frames = setup_camera_rig(scene, cam_cfg, fps, duration, shutter=0.22)

    oidn_eng = None
    pass_tmp = os.path.join(out_dir, "_tmp_oidn_passes")

    if use_native_gpu_denoise:
        print(f"DENOISER_MODE: Native {backend} GPU denoiser (fast Tensor-Core / Apple Silicon path)")
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = "OPTIX" if backend == "OPTIX" else "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        try:
            scene.cycles.denoising_use_gpu = True
        except Exception:
            pass
    else:
        print("DENOISER_MODE: Tiled Intel OIDN 2.3+ (maxMemoryMB=384, zero OOM, Combined+Albedo+Normal)")
        from oidn_tiled_helper import TiledOIDN, apply_linear_fog_glow
        oidn_eng = TiledOIDN(max_memory_mb=384)
        scene.cycles.use_denoising = False
        scene.view_layers[0].cycles.denoising_store_passes = True
        os.makedirs(pass_tmp, exist_ok=True)
        scene.use_nodes = True
        ct = scene.node_tree
        ct.nodes.clear()
        c_rl = ct.nodes.new("CompositorNodeRLayers")
        c_out = ct.nodes.new("CompositorNodeComposite")
        ct.links.new(c_rl.outputs["Image"], c_out.inputs["Image"])
        c_fout = ct.nodes.new("CompositorNodeOutputFile")
        c_fout.base_path = pass_tmp
        c_fout.format.file_format = "OPEN_EXR"
        c_fout.format.color_mode = "RGB"
        c_fout.format.color_depth = "32"
        c_fout.format.exr_codec = "NONE"
        c_fout.file_slots.clear()
        c_fout.file_slots.new("col_")
        c_fout.file_slots.new("alb_")
        c_fout.file_slots.new("nrm_")
        ct.links.new(c_rl.outputs["Image"], c_fout.inputs[0])
        ct.links.new(c_rl.outputs["Denoising Albedo"], c_fout.inputs[1])
        ct.links.new(c_rl.outputs["Denoising Normal"], c_fout.inputs[2])

    def read_exr_del(path):
        img = bpy.data.images.load(path, check_existing=False)
        try:
            buf = np.empty(res_w * res_h * 4, dtype=np.float32)
            img.pixels.foreach_get(buf)
            return np.ascontiguousarray(buf.reshape(res_h, res_w, 4)[:, :, :3])
        finally:
            bpy.data.images.remove(img)
            try:
                os.remove(path)
            except OSError:
                pass

    def render_one(frame_num, out_jpg):
        scene.frame_set(frame_num)
        if use_native_gpu_denoise:
            scene.render.filepath = out_jpg
            bpy.ops.render.render(write_still=True)
            return
        scene.render.filepath = os.path.join(pass_tmp, "dummy.jpg")
        bpy.ops.render.render(write_still=False)
        col = read_exr_del(os.path.join(pass_tmp, f"col_{frame_num:04d}.exr"))
        alb = read_exr_del(os.path.join(pass_tmp, f"alb_{frame_num:04d}.exr"))
        nrm = read_exr_del(os.path.join(pass_tmp, f"nrm_{frame_num:04d}.exr"))
        col = oidn_eng.denoise_hdr(col, albedo_rgb=alb, normal_rgb=nrm, prefilter_aux=False)
        col = apply_linear_fog_glow(col, threshold=1.8, strength=0.075, radius=20)
        rgba = np.empty((res_h, res_w, 4), dtype=np.float32)
        rgba[:, :, :3] = col
        rgba[:, :, 3] = 1.0
        out_img = bpy.data.images.new("_OIDN_Out", width=res_w, height=res_h, alpha=False, float_buffer=True)
        try:
            out_img.colorspace_settings.name = "Linear Rec.709"
        except Exception:
            pass
        out_img.pixels.foreach_set(rgba.ravel())
        out_img.save_render(filepath=out_jpg, scene=scene)
        bpy.data.images.remove(out_img)

    try:
        if args.preview:
            prev_dir = os.path.join(out_dir, "photoreal_preview")
            os.makedirs(prev_dir, exist_ok=True)
            checks = [1, int(n_frames * 0.25), int(n_frames * 0.52), n_frames]
            times = []
            for pf in checks:
                t0 = time.time()
                out_p = os.path.join(prev_dir, f"cycles_f{pf:04d}_{(pf-1)/fps:.1f}s.jpg")
                render_one(pf, out_p)
                dt = time.time() - t0
                times.append(dt)
                print(f"PHOTOREAL_PREVIEW_OK: {out_p} ({dt:.2f}s)")
            if len(times) > 1:
                avg = sum(times[1:]) / len(times[1:])
                print(f"ESTIMATE_FULL_ANIM: {avg:.2f}s/f x {n_frames}f = {avg * n_frames / 60:.1f} min ({backend}, {gpu_cnt} GPU)")
            return

        frames_dir = os.path.join(out_dir, f"photoreal_frames_{res_h}p_{fps}fps")
        os.makedirs(frames_dir, exist_ok=True)
        f_start = args.start_frame
        f_end = args.end_frame if args.end_frame > 0 else n_frames
        total = f_end - f_start + 1
        t0 = time.time()
        rendered = 0
        for idx, fnum in enumerate(range(f_start, f_end + 1), 1):
            out_p = os.path.join(frames_dir, f"frame_{fnum:04d}.jpg")
            if os.path.exists(out_p) and os.path.getsize(out_p) > 20000:
                continue
            ft0 = time.time()
            render_one(fnum, out_p)
            rendered += 1
            fdt = time.time() - ft0
            if rendered <= 3 or idx % 15 == 0 or fnum == f_end:
                avg = (time.time() - t0) / max(rendered, 1)
                eta_m = avg * (f_end - fnum) / 60.0
                print(f"ANIM_PROGRESS: {fnum}/{f_end} ({fdt:.2f}s) | avg={avg:.2f}s/f | ETA={eta_m:.1f}m", flush=True)

        tag = "2K" if res_w >= 2500 else f"{res_h}p"
        mp4_raw = os.path.join(out_dir, f"Blender_Cycles_Photoreal_{tag}_{duration}s_{fps}fps.mp4")
        encode_mp4(frames_dir, mp4_raw, fps, res_w, res_h, crf=15)

        if args.smooth_60fps and fps < 60:
            smooth_py = os.path.join(SCRIPT_DIR, "smooth_2k_60fps.py")
            mp4_60 = os.path.join(out_dir, f"Blender_Cycles_Photoreal_{tag}_{duration}s_60fps.mp4")
            py_exe = "python" if os.name == "nt" else "python3"
            subprocess.run([py_exe, smooth_py, "--input", mp4_raw, "--output", mp4_60, "--fps", "60", "--crf", "15"], check=True)
    finally:
        if oidn_eng:
            oidn_eng.close()


if __name__ == "__main__":
    main()
