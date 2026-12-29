#!/usr/bin/env python3
"""
Interior Workspace Setup — Zero-Dependency System, GPU, Disk, Skills & Toolchain Auditor.

Uses ONLY Python standard library so it runs reliably on a brand-new machine before
any pip packages are installed. Reads ~/.agents/interior_workspace_config.json with
utf-8-sig (handles Windows PowerShell BOM cleanly with explicit diagnostics) and warns
about tight system drives, high Windows commit usage, missing PATH entries, or missing
companion skill.
"""
import argparse
import glob
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path


def run_cmd(cmd, timeout=8):
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True, timeout=timeout)
        return True, out.strip()
    except Exception as e:
        return False, str(e)


def load_workspace_config():
    cfg_p = Path.home() / ".agents" / "interior_workspace_config.json"
    if not cfg_p.exists():
        return {}, False, ""
    try:
        return json.loads(cfg_p.read_text(encoding="utf-8-sig")), True, ""
    except Exception as exc:
        return {}, True, f"Failed to parse {cfg_p}: {exc}"


def detect_disks():
    disks = []
    if os.name == "nt":
        import string
        for letter in string.ascii_uppercase:
            root = f"{letter}:\\"
            if os.path.exists(root):
                try:
                    u = shutil.disk_usage(root)
                    disks.append({
                        "mount": root,
                        "free_gb": round(u.free / (1024 ** 3), 2),
                        "total_gb": round(u.total / (1024 ** 3), 2),
                    })
                except Exception:
                    pass
    else:
        for mount in [str(Path.home()), "/"]:
            if os.path.exists(mount):
                u = shutil.disk_usage(mount)
                disks.append({
                    "mount": mount,
                    "free_gb": round(u.free / (1024 ** 3), 2),
                    "total_gb": round(u.total / (1024 ** 3), 2),
                })
                break
    disks.sort(key=lambda d: d["free_gb"], reverse=True)
    return disks


def detect_gpus():
    gpus = []
    ok, out = run_cmd([
        "nvidia-smi",
        "--query-gpu=index,name,pci.bus_id,memory.used,memory.free,memory.total",
        "--format=csv,noheader,nounits",
    ])
    if ok and out:
        for line in out.splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) == 6:
                name = parts[1]
                low = name.lower()
                is_rtx = any(k in low for k in ("rtx", "ada", "l40", "a100", "h100", "a6000", "a5000", "a4000"))
                gpus.append({
                    "index": int(parts[0]),
                    "name": name,
                    "pci_bus_id": parts[2],
                    "used_mib": int(float(parts[3])),
                    "free_mib": int(float(parts[4])),
                    "total_mib": int(float(parts[5])),
                    "cycles_backend": "OPTIX" if is_rtx else "CUDA",
                    "native_gpu_oidn": is_rtx,
                })
    elif platform.system() == "Darwin" and platform.machine() == "arm64":
        gpus.append({
            "index": 0,
            "name": f"Apple Silicon ({platform.processor() or 'ARM64'})",
            "pci_bus_id": "metal0",
            "used_mib": 0,
            "free_mib": 8192,
            "total_mib": 16384,
            "cycles_backend": "METAL",
            "native_gpu_oidn": True,
        })
    return gpus


def detect_ram_and_commit():
    info = {"total_ram_gb": None, "free_ram_gb": None, "win_commit_used_pct": None}
    if os.name == "nt":
        ok, out = run_cmd([
            "powershell", "-NoProfile", "-Command",
            "$o=Get-CimInstance Win32_OperatingSystem; "
            "Write-Output ([math]::Round($o.TotalVisibleMemorySize/1MB,2)); "
            "Write-Output ([math]::Round($o.FreePhysicalMemory/1MB,2)); "
            "$c=(Get-Counter '\\Memory\\% Committed Bytes In Use').CounterSamples[0].CookedValue; "
            "Write-Output ([math]::Round($c,1))"
        ], timeout=12)
        if ok:
            lines = [ln.strip().replace(",", ".") for ln in out.splitlines() if ln.strip()]
            if len(lines) >= 2:
                try:
                    info["total_ram_gb"] = float(lines[0])
                    info["free_ram_gb"] = float(lines[1])
                except ValueError:
                    pass
            if len(lines) >= 3:
                try:
                    info["win_commit_used_pct"] = float(lines[2])
                except ValueError:
                    pass
    else:
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            psize = os.sysconf("SC_PAGE_SIZE")
            info["total_ram_gb"] = round((pages * psize) / (1024 ** 3), 2)
        except Exception:
            pass
    return info


def find_blender(ws_cfg):
    candidates = []
    in_path = shutil.which("blender")
    if in_path:
        candidates.append(in_path)
    if ws_cfg.get("blender_exe") and os.path.exists(ws_cfg["blender_exe"]):
        candidates.append(ws_cfg["blender_exe"])

    if os.name == "nt":
        patterns = [
            r"C:\Program Files\Blender Foundation\Blender*\blender.exe",
            r"D:\blender.exe",
            r"D:\Blender*\blender.exe",
        ]
        for drive in ("C:", "D:", "E:", "F:"):
            if os.path.exists(drive + "\\"):
                patterns.extend([
                    f"{drive}\\InteriorEcosystem\\Blender*\\blender.exe",
                    f"{drive}\\InteriorEcosystem\\Blender*\\*\\blender.exe",
                    f"{drive}\\Program Files\\Blender Foundation\\Blender*\\blender.exe",
                ])
        for pat in patterns:
            for m in glob.glob(pat, recursive=True):
                if os.path.isfile(m):
                    candidates.append(m)
    elif platform.system() == "Darwin":
        candidates.append("/Applications/Blender.app/Contents/MacOS/Blender")
    else:
        candidates.extend([
            str(Path.home() / "InteriorEcosystem" / "Blender4.5" / "blender"),
            "/usr/local/bin/blender",
            "/usr/bin/blender",
            "/snap/bin/blender",
        ])

    for c in candidates:
        if c and os.path.isfile(c):
            ok, out = run_cmd([c, "--version"], timeout=10)
            if ok:
                m = re.search(r"Blender\s+(\d+\.\d+(?:\.\d+)?)", out)
                ver = m.group(1) if m else "unknown"
                bdir = os.path.dirname(os.path.abspath(c))
                oidn = ""
                for sub in ("blender.shared", "lib", os.path.join("..", "Resources", "lib")):
                    d = os.path.normpath(os.path.join(bdir, sub))
                    if os.path.isdir(d) and any("openimagedenoise" in f.lower() for f in os.listdir(d)):
                        oidn = d
                        break
                return {"found": True, "path": c, "version": ver, "oidn_dir": oidn, "in_path": bool(in_path)}
    return {"found": False, "path": "", "version": "", "oidn_dir": "", "in_path": False}


def find_ffmpeg(ws_cfg):
    in_path = shutil.which("ffmpeg")
    ff = in_path or (ws_cfg.get("ffmpeg_exe") if ws_cfg.get("ffmpeg_exe") and os.path.isfile(ws_cfg.get("ffmpeg_exe")) else "")
    fp = shutil.which("ffprobe") or ""
    if not ff and os.name == "nt":
        for drive in ("D:", "C:", "E:", "F:"):
            for m in glob.glob(f"{drive}\\InteriorEcosystem\\ffmpeg**\\bin\\ffmpeg.exe", recursive=True):
                ff = m
                break
            if ff:
                break
    if ff and not fp:
        cand = os.path.join(os.path.dirname(ff), "ffprobe.exe" if os.name == "nt" else "ffprobe")
        if os.path.isfile(cand):
            fp = cand
    ver = ""
    if ff:
        ok, out = run_cmd([ff, "-version"])
        if ok:
            ver = out.splitlines()[0]
    return {"found": bool(ff), "ffmpeg": ff or "", "ffprobe": fp or "", "version": ver, "in_path": bool(in_path)}


def check_skills_presence():
    here_skills = Path(__file__).resolve().parents[2]
    home_skills = Path.home() / ".agents" / "skills"
    found = {}
    for name in ("interior-workspace-setup", "interior-design-pipeline"):
        p1 = here_skills / name / "SKILL.md"
        p2 = home_skills / name / "SKILL.md"
        if p1.is_file():
            found[name] = str(p1.parent)
        elif p2.is_file():
            found[name] = str(p2.parent)
        else:
            found[name] = ""
    return found


def check_python_packages():
    pkgs = {"PIL": "pillow", "fitz": "pymupdf", "cv2": "opencv-python", "numpy": "numpy", "requests": "requests"}
    return {pip_name: (importlib.util.find_spec(mod) is not None) for mod, pip_name in pkgs.items()}


def estimate_render_profile(gpus):
    if not gpus:
        return {
            "tier": "CPU_ONLY",
            "recommended_mode": "schematic (EEVEE Next 1-2 min) + Cloud MiniMax-H3 2K",
            "est_2k_cycles_10s_min": "180-360 min (too slow on CPU; use Schematic + MiniMax-H3)",
        }
    names = " ".join(g["name"].lower() for g in gpus)
    n = len(gpus)
    if "4090" in names or "5090" in names:
        est = f"{max(7, 14 // n)}-{max(9, 16 // n)} min"
        tier = "FLAGSHIP_RTX_OPTIX"
    elif "4080" in names or "5080" in names or "3090" in names:
        est = f"{max(10, 20 // n)}-{max(13, 24 // n)} min"
        tier = "HIGH_RTX_OPTIX"
    elif "4070" in names or "3080" in names:
        est = f"{max(14, 27 // n)}-{max(18, 32 // n)} min"
        tier = "MID_HIGH_RTX_OPTIX"
    elif "4060" in names or "3070" in names or "3060" in names or "rtx" in names:
        est = f"{max(20, 44 // n)}-{max(24, 52 // n)} min"
        tier = "RTX_OPTIX"
    elif "apple" in names:
        est = "45-90 min (Apple Metal)"
        tier = "APPLE_METAL"
    else:
        est = f"{max(35, 148 // n)}-{max(45, 160 // n)} min (CUDA + Tiled OIDN)"
        tier = "LEGACY_GTX_CUDA"
    return {
        "tier": tier,
        "recommended_mode": "BOTH supported: Schematic (1-2 min) AND Photoreal Cycles 2K ($0.00)",
        "est_2k_cycles_10s_min": est,
    }


def main():
    p = argparse.ArgumentParser(description="Audit system hardware, disks, skills & tools for Interior Design Pipeline")
    p.add_argument("--json-out", help="Optional path to write full JSON audit report")
    args = p.parse_args()

    ws_cfg, cfg_exists, cfg_err = load_workspace_config()
    disks = detect_disks()
    gpus = detect_gpus()
    ram = detect_ram_and_commit()
    blender = find_blender(ws_cfg)
    ffmpeg = find_ffmpeg(ws_cfg)
    pkgs = check_python_packages()
    skills = check_skills_presence()
    profile = estimate_render_profile(gpus)

    best_drive = disks[0]["mount"] if disks else str(Path.home())
    rec_workspace = os.path.join(best_drive, "InteriorEcosystem") if os.name == "nt" else str(Path.home() / "InteriorEcosystem")

    warnings = []
    if cfg_err:
        warnings.append(cfg_err)
    elif not cfg_exists:
        warnings.append("~/.agents/interior_workspace_config.json not found (run install_ecosystem to create it).")
    if not skills.get("interior-design-pipeline"):
        warnings.append("Companion skill 'interior-design-pipeline' is missing!")
    if blender["found"] and not blender["in_path"]:
        warnings.append(f"Blender found at {blender['path']}, but is not on current shell PATH.")
    if os.name == "nt":
        c_disk = next((d for d in disks if d["mount"].upper().startswith("C:")), None)
        if c_disk and c_disk["free_gb"] < 2.0:
            warnings.append(f"System drive C:\\ has only {c_disk['free_gb']} GB free! Direct TEMP & renders to {best_drive}.")
        if ram["win_commit_used_pct"] is not None and ram["win_commit_used_pct"] >= 90.0:
            warnings.append(f"Windows commit memory is {ram['win_commit_used_pct']}% used! Use tiled OIDN (maxMemoryMB=384) and free C: space.")

    proxy_url = os.environ.get("INTERIOR_PROXY_URL", "").strip() or str(ws_cfg.get("proxy_url", "")).strip()
    proxy_tok = os.environ.get("INTERIOR_USER_TOKEN", "").strip()
    minimax_key = os.environ.get("MINIMAX_API_KEY", "").strip()

    core_ok = bool(
        blender["found"]
        and ffmpeg["found"]
        and not any(not v for v in pkgs.values())
        and all(bool(v) for v in skills.values())
    )

    report = {
        "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "python": {"executable": sys.executable, "version": platform.python_version()},
        "cpu_cores": os.cpu_count(),
        "ram": ram,
        "disks": disks,
        "recommended_workspace_root": rec_workspace,
        "workspace_config_present": cfg_exists,
        "workspace_config_error": cfg_err,
        "skills": skills,
        "gpus": gpus,
        "render_profile": profile,
        "blender": blender,
        "ffmpeg": ffmpeg,
        "python_packages": pkgs,
        "missing_packages": [k for k, v in pkgs.items() if not v],
        "api_connection": {
            "vds_proxy_configured": bool(proxy_url and proxy_tok),
            "proxy_url": proxy_url,
            "direct_minimax_key_configured": bool(minimax_key),
        },
        "warnings": warnings,
        "ready_for_pipeline": core_ok,
    }

    if args.json_out:
        out_p = Path(args.json_out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=" * 70)
    print("  INTERIOR DESIGN ECOSYSTEM — HARDWARE & ENVIRONMENT AUDIT")
    print("=" * 70)
    print(f"OS / CPU   : {report['os']} | {report['cpu_cores']} logical cores")
    print(f"RAM        : total={ram['total_ram_gb']} GB | free={ram['free_ram_gb']} GB | Win commit={ram['win_commit_used_pct']}%")
    print("Disks      : " + ", ".join(f"{d['mount']} ({d['free_gb']} GB free / {d['total_gb']} GB)" for d in disks))
    print(f"Best Root  : {rec_workspace}")
    print("Skills     : " + ", ".join(f"{k}={'OK' if v else 'MISSING'}" for k, v in skills.items()))
    if gpus:
        for g in gpus:
            print(f"GPU [{g['index']}]    : {g['name']} | free={g['free_mib']}/{g['total_mib']} MiB | {g['cycles_backend']}")
    else:
        print("GPU        : None detected (CPU fallback)")
    print(f"GPU Tier   : {profile['tier']} -> 2K Cycles 10s ETA: {profile['est_2k_cycles_10s_min']}")
    print(f"Blender    : {'OK ' + blender['version'] + ' (' + blender['path'] + ')' if blender['found'] else 'MISSING (needs Blender 4.5 LTS)'}")
    print(f"OIDN Lib   : {blender['oidn_dir'] or 'not found'}")
    print(f"FFmpeg     : {'OK (' + ffmpeg['ffmpeg'] + ')' if ffmpeg['found'] else 'MISSING'}")
    print("Python Pkgs: " + ", ".join(f"{k}={'OK' if v else 'MISSING'}" for k, v in pkgs.items()))
    print(f"VDS Proxy  : {'CONFIGURED (' + proxy_url + ')' if report['api_connection']['vds_proxy_configured'] else 'not set (optional)'}")
    if warnings:
        print("WARNINGS   :")
        for w in warnings:
            print(f"  - {w}")
    status_lbl = "YES - READY (WITH WARNINGS ABOVE)" if (core_ok and warnings) else ("YES - READY TO RUN" if core_ok else "SETUP REQUIRED (run install_ecosystem)")
    print(f"READY?     : {status_lbl}")
    print("=" * 70)


if __name__ == "__main__":
    main()
