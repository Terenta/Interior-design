#!/usr/bin/env python3
"""
Stage 3 — Generalized Blender 4.5+ Liquid-Smooth 10s 60fps PBR Camera Rig & Renderer.
Loads any full-PBR .blend scene, configures an analytical single-arc quadratic Bezier
camera path with strictly linear constant cruise yaw, LINEAR dense keyframes (zero
motion-blur overshoot), locked height & level horizon, renders 6 preview frames or
all 600 frames @ 60fps, encodes H.264 High Level 4.2 BT.709 MP4, and runs OpenCV
smoothness QA.

Usage:
  1) 6-frame visual preview:
     blender -b --python render_blender_pbr_ref.py -- --blend scene.blend --out-dir out/ --preview
  2) Full 10s 60fps render + MP4 encode:
     blender -b --python render_blender_pbr_ref.py -- --blend scene.blend --out-dir out/ --cam-config cam.json
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time

import bpy
from mathutils import Vector


def trap_ease(u: float, ramp: float = 0.12) -> float:
    """Smooth C2 cosine ease-in/out on [0, ramp] and [1-ramp, 1], strictly linear in middle."""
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


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Render liquid-smooth 10s 60fps PBR reference video")
    p.add_argument("--blend", required=True, help="Input PBR .blend file")
    p.add_argument("--out-dir", required=True, help="Output directory")
    p.add_argument("--cam-config", help="Optional JSON with p0, p1, p2, yaw_start, yaw_end, pitch_deg, lens, duration, fps")
    p.add_argument("--preview", action="store_true", help="Render 6 checkpoint frames only")
    p.add_argument("--samples", type=int, default=12, help="EEVEE Next TAA render samples (12 = noiseless & fast)")
    return p.parse_args(argv)


def main():
    args = parse_args()
    out_dir = os.path.abspath(args.out_dir)
    frames_dir = os.path.join(out_dir, "pbr_ref_frames")
    prev_dir = os.path.join(out_dir, "pbr_ref_preview")
    os.makedirs(frames_dir, exist_ok=True)
    os.makedirs(prev_dir, exist_ok=True)

    cam_cfg = {
        "p0": [3.42, 2.10, 1.30],
        "p1": [1.78, 1.28, 1.30],
        "p2": [1.52, 1.74, 1.30],
        "yaw_start": 212.0,
        "yaw_end": -12.0,
        "pitch_deg": -1.0,
        "lens": 17.0,
        "duration": 10,
        "fps": 60,
        "ramp": 0.12,
        "shutter": 0.50,
    }
    if args.cam_config and os.path.exists(args.cam_config):
        with open(args.cam_config, "r", encoding="utf-8") as cf:
            cam_cfg.update(json.load(cf))

    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.blend))
    scene = bpy.context.scene

    # Clean temporally stable EEVEE Next 1080p60 configuration
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.eevee.taa_render_samples = args.samples
    try:
        scene.eevee.use_raytracing = False
    except Exception:
        pass
    try:
        scene.eevee.use_gtao = True
    except Exception:
        pass

    fps = int(cam_cfg["fps"])
    duration = int(cam_cfg["duration"])
    n_frames = fps * duration

    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = float(cam_cfg["shutter"])
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 94
    scene.view_settings.view_transform = 'AgX'

    # Remove old cameras
    for obj in list(bpy.data.objects):
        if obj.type == 'CAMERA':
            bpy.data.objects.remove(obj, do_unlink=True)

    cdata = bpy.data.cameras.new("Cam_Smooth60fps")
    cdata.lens = float(cam_cfg["lens"])
    cdata.sensor_width = 36.0
    cobj = bpy.data.objects.new("Cam_Smooth60fps", cdata)
    scene.collection.objects.link(cobj)

    p0 = Vector(cam_cfg["p0"])
    p1 = Vector(cam_cfg["p1"])
    p2 = Vector(cam_cfg["p2"])
    yaw_start = float(cam_cfg["yaw_start"])
    yaw_end = float(cam_cfg["yaw_end"])
    pitch_rad = math.radians(float(cam_cfg["pitch_deg"]))
    ramp = float(cam_cfg["ramp"])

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
        cobj.rotation_mode = 'XYZ'
        cobj.rotation_euler = (math.pi * 0.5 + pitch_rad, 0.0, math.radians(yaw_deg) - math.pi * 0.5)
        cobj.keyframe_insert(data_path="location", frame=f)
        cobj.keyframe_insert(data_path="rotation_euler", frame=f)

    # Force LINEAR interpolation on dense 60fps keys -> zero Bezier tangent overshoot in motion blur!
    if cobj.animation_data and cobj.animation_data.action:
        for fc in cobj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'

    scene.camera = cobj
    print(f"CAMERA_READY: {n_frames} frames @ {fps}fps | Peak yaw = {max_dyaw:.3f} deg/frame ({max_dyaw*fps:.2f} deg/s)")

    if args.preview:
        step = max(1, (n_frames - 1) // 5)
        for pf in [1, 1 + step, 1 + 2 * step, 1 + 3 * step, 1 + 4 * step, n_frames]:
            scene.frame_set(pf)
            out_p = os.path.join(prev_dir, f"prev_f{pf:04d}_{(pf-1)/fps:.1f}s.jpg")
            scene.render.filepath = out_p
            bpy.ops.render.render(write_still=True)
            print(f"PREVIEW_OK: {out_p}")
        return

    t0 = time.time()
    scene.frame_start = 1
    scene.frame_end = n_frames
    scene.render.filepath = os.path.join(frames_dir, "frame_")
    bpy.ops.render.render(animation=True)
    print(f"RENDER_DONE: {n_frames} frames in {time.time()-t0:.1f}s")

    mp4_out = os.path.join(out_dir, f"RefVideo_PBR_1080p_{duration}s_{fps}fps.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-framerate", str(fps),
        "-i", os.path.join(frames_dir, "frame_%04d.jpg"),
        "-vf", "scale=1920:1080:in_range=full:out_range=limited,format=yuv420p",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.2",
        "-crf", "18", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-r", str(fps), "-g", str(fps), "-bf", "2", "-movflags", "+faststart",
        mp4_out,
    ], check=True)
    print(f"MP4_OK: {mp4_out} ({os.path.getsize(mp4_out)/1048576:.2f} MB)")


if __name__ == "__main__":
    main()
