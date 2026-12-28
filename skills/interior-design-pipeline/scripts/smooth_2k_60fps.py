#!/usr/bin/env python3
"""
Stage 4 Post-Processing — Free Local 2K 24fps -> 2K 60fps Bidirectional DIS Optical Flow Smoother.
Eliminates 24fps 3:2 pulldown judder on 60Hz/120Hz displays while keeping straight architectural lines sharp.
"""
import argparse
import os
import subprocess
import sys
import time

import cv2
import numpy as np


def main():
    parser = argparse.ArgumentParser(description="Smooth 2K 24fps video to 60fps via DIS optical flow")
    parser.add_argument("--input", required=True, help="Input 24fps MP4 path")
    parser.add_argument("--output", required=True, help="Output 60fps MP4 path")
    parser.add_argument("--fps", type=float, default=60.0, help="Target FPS (default 60)")
    parser.add_argument("--crf", type=int, default=16, help="x264 CRF quality (default 16)")
    args = parser.parse_args()

    t0 = time.time()
    cap = cv2.VideoCapture(args.input)
    src_fps = cap.get(cv2.CAP_PROP_FPS)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    frames = []
    while True:
        ret, fr = cap.read()
        if not ret:
            break
        frames.append(fr)
    cap.release()

    if len(frames) < 2:
        print("ERROR: Input video has fewer than 2 frames.")
        sys.exit(1)

    n_src = len(frames)
    duration = (n_src - 1) / src_fps
    n_out = int(round(duration * args.fps)) + 1
    print(f"Smoothing {n_src} frames ({w}x{h} @ {src_fps:.3f}fps) -> {n_out} frames @ {args.fps:.0f}fps...", flush=True)

    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))

    ff_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{args.fps:.0f}",
        "-i", "-",
        "-vf", "format=yuv420p",
        "-c:v", "libx264", "-profile:v", "high", "-level", "5.1",
        "-crf", str(args.crf), "-preset", "medium",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-g", str(int(round(args.fps))), "-bf", "2", "-movflags", "+faststart",
        args.output,
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    cached_pair = -1
    flow_fwd = None
    flow_bwd = None

    for k in range(n_out):
        t_src = (k / args.fps) * src_fps
        i0 = int(np.floor(t_src))
        if i0 >= n_src - 1:
            proc.stdin.write(frames[-1].tobytes())
            continue
        alpha = float(t_src - i0)
        if alpha < 1e-4:
            proc.stdin.write(frames[i0].tobytes())
            continue
        if alpha > 1.0 - 1e-4:
            proc.stdin.write(frames[i0 + 1].tobytes())
            continue

        if cached_pair != i0:
            g0 = cv2.resize(cv2.cvtColor(frames[i0], cv2.COLOR_BGR2GRAY), (w // 2, h // 2))
            g1 = cv2.resize(cv2.cvtColor(frames[i0 + 1], cv2.COLOR_BGR2GRAY), (w // 2, h // 2))
            flow_fwd = cv2.resize(dis.calc(g0, g1, None), (w, h), interpolation=cv2.INTER_LINEAR) * 2.0
            flow_bwd = cv2.resize(dis.calc(g1, g0, None), (w, h), interpolation=cv2.INTER_LINEAR) * 2.0
            cached_pair = i0

        w0 = cv2.remap(frames[i0], gx - alpha * flow_fwd[:, :, 0], gy - alpha * flow_fwd[:, :, 1],
                       cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        w1 = cv2.remap(frames[i0 + 1], gx - (1.0 - alpha) * flow_bwd[:, :, 0], gy - (1.0 - alpha) * flow_bwd[:, :, 1],
                       cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        proc.stdin.write(cv2.addWeighted(w0, 1.0 - alpha, w1, alpha, 0).tobytes())

        if (k + 1) % 120 == 0:
            print(f"  Progress: {k+1}/{n_out} frames ({time.time()-t0:.1f}s)", flush=True)

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        print(f"ERROR: FFmpeg exited with {ret}")
        sys.exit(1)

    print(f"SMOOTH_60FPS_DONE: {args.output} ({os.path.getsize(args.output)/1048576:.2f} MB) in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
