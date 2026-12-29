#!/usr/bin/env python3
"""
Stage 4 — Universal MiniMax-H3 2K/768P Reference-to-Video Runner & Manual Pack Exporter.
Supports BOTH:
  1) Team VDS Proxy mode: set env INTERIOR_PROXY_URL + INTERIOR_USER_TOKEN (no raw MiniMax key!)
  2) Direct MiniMax API mode: set env MINIMAX_API_KEY (or --key-file path)

Always run with --dry-run first to inspect payload size, prompt, balance & exact USD cost!
Also supports --export-manual-pack to produce Pack 1 (Higgsfield / Kling / Hailuo / Flow).
"""
import argparse
import base64
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image


def to_data_uri(path: Path, mime: str) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def api_req(method: str, url: str, token: str, payload=None, timeout: int = 240):
    headers = {"Authorization": f"Bearer {token}"}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(raw)
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {"raw": raw}
        return e.code, parsed


def resolve_connection(key_file: str = ""):
    proxy_url = os.environ.get("INTERIOR_PROXY_URL", "").strip().rstrip("/")
    user_token = os.environ.get("INTERIOR_USER_TOKEN", "").strip()

    # Fallback: read proxy_url saved by interior-workspace-setup (utf-8-sig handles optional BOM!)
    ws_cfg_path = Path.home() / ".agents" / "interior_workspace_config.json"
    if (not proxy_url or not user_token) and ws_cfg_path.exists():
        try:
            ws = json.loads(ws_cfg_path.read_text(encoding="utf-8-sig"))
            proxy_url = proxy_url or str(ws.get("proxy_url", "")).strip().rstrip("/")
            user_token = user_token or str(ws.get("user_token", "")).strip()
        except Exception as exc:
            print(f"WORKSPACE_CONFIG_WARN: Failed reading {ws_cfg_path}: {exc}", flush=True)

    if proxy_url and user_token:
        return "vds_proxy", proxy_url, user_token

    api_key = os.environ.get("MINIMAX_API_KEY", "").strip()
    if not api_key and key_file and os.path.exists(key_file):
        api_key = Path(key_file).read_text(encoding="utf-8").strip()
    if api_key:
        return "direct_minimax", "https://api.minimax.io", api_key

    return "none", "https://api.minimax.io", ""


def prepare_clean_ref_images(raw_paths, dst_dir: Path):
    dst_dir.mkdir(parents=True, exist_ok=True)
    prepared = []
    for idx, p in enumerate(raw_paths, 1):
        src = Path(p)
        dst = dst_dir / f"Ref{idx:02d}_{src.stem[:36]}.jpg"
        with Image.open(src) as im:
            im = im.convert("RGB")
            if max(im.size) > 1920:
                im.thumbnail((1920, 1920), Image.Resampling.LANCZOS)
            im.save(dst, quality=94, subsampling=0)
        prepared.append(dst)
    return prepared


def export_manual_pack(cfg: dict, video_path: Path, ref_imgs: list, pack_dir: Path):
    pack_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(video_path, pack_dir / video_path.name)
    copied_imgs = []
    for p in ref_imgs:
        dst = pack_dir / p.name
        shutil.copy2(p, dst)
        copied_imgs.append(dst.name)

    prompt = cfg["prompt"]
    dur = cfg.get("duration", 10)
    res = cfg.get("resolution", "2K")
    guide = f"""# Видео-дизайн-бук (Video Production Book) & Ручной пакет загрузки

Полный комплект вводных, промптов и настроек для генерации 2K-видеооблёта интерьера в **Higgsfield**, **Kling O1**, **Hailuo AI Web (MiniMax-H3)** и **Google Flow (Veo)**.

## 1. Состав пакета
- **Видео-референс из Blender (точная архитектура и траектория камеры):** `{video_path.name}`
- **Согласованные фотореференсы ({len(copied_imgs)} шт., 1920×1080, без конфликтов декора):**
""" + "\n".join(f"  - `Image {i}`: `{name}`" for i, name in enumerate(copied_imgs, 1)) + f"""

## 2. Выбор пути рендера (сравнение)
| Способ | Стоимость | Срок | Точность архитектуры |
| :--- | :---: | :---: | :--- |
| **Blender Cycles 2K (`--mode photoreal`)** | **$0.00** | 13–74 мин (GPU) | **100%** (ноль галлюцинаций, идеальная чёткость) |
| **MiniMax-H3 2K API / VDS-прокси** | **~$2.64** | ~14 мин (облако) | Очень высокая при PBR-референсе из Blender |
| **Ручная загрузка (Higgsfield / Kling / Flow)** | По тарифу площадки | 3–10 мин | Высокая при загрузке видео + 4–6 фото |

---

## 3. Промпт для Hailuo AI Web / MiniMax-H3 ({res}, {dur}s, Reference-to-Video)
Загрузи сначала фото по порядку (`Image 1`..`Image {len(copied_imgs)}`), затем `{video_path.name}` как `Video 1`, отключи аудио (`generate_audio = false`) и вставь промпт:

```text
{prompt}
```

---

## 4. Промпт для Higgsfield / Kling O1 (Video-to-Video + Elements)
Загрузи `{video_path.name}` в слот Video (`@video1`) и основные 4 фото (`Ref01`–`Ref04`) в слоты Image/Element (`@img1`–`@img4`):

```text
Transform @video1 into a hyper-photorealistic 2K architectural real-estate walkthrough matching @img1, @img2, @img3, and @img4 identically. Preserve 100% of camera movement, framing, straight verticals, and fixed furniture placement from @video1 with zero pop-in, zero morphing, and zero flicker.
```

---

## 5. Промпт для Google Flow (Veo) — режим Start/End Frame
Если генерируешь в Google Flow без V2V, делай 3 связных перехода по 4–5 сек (Start → End):
- Переход 1: `{copied_imgs[0] if len(copied_imgs) > 0 else 'Ref01'}` → `{copied_imgs[1] if len(copied_imgs) > 1 else 'Ref02'}`
- Переход 2: `{copied_imgs[1] if len(copied_imgs) > 1 else 'Ref02'}` → `{copied_imgs[2] if len(copied_imgs) > 2 else 'Ref03'}`
- Переход 3: `{copied_imgs[2] if len(copied_imgs) > 2 else 'Ref03'}` → `{copied_imgs[3] if len(copied_imgs) > 3 else 'Ref04'}`

> **Пост-обработка:** после скачивания 24fps-ролика прогони его локально через `scripts/smooth_2k_60fps.py` для бесплатного и плавного `2K @ 60 fps` без 3:2 строба.
"""
    (pack_dir / "VIDEO_PRODUCTION_BOOK.md").write_text(guide, encoding="utf-8")
    (pack_dir / "PROMPTS_AND_UPLOAD_GUIDE.md").write_text(guide, encoding="utf-8")
    print(f"VIDEO_DESIGN_BOOK_EXPORTED: {pack_dir} ({1 + len(copied_imgs)} media files + VIDEO_PRODUCTION_BOOK.md)")


def main():
    parser = argparse.ArgumentParser(
        description="Stage 4: Video Design Book exporter & MiniMax-H3 2K API runner (safe dry-run by default!)"
    )
    parser.add_argument("--config", required=True, help="Path to video_job_config.json")
    parser.add_argument("--dry-run", action="store_true", help="Pre-flight preview only (DEFAULT behavior)")
    parser.add_argument("--execute", action="store_true", help="REQUIRED to actually submit paid generation to API")
    parser.add_argument("--confirm-max-usd", type=float, default=None,
                        help="Optional spend guard: abort if estimated USD exceeds this ceiling")
    parser.add_argument("--export-manual-pack", nargs="?", const="AUTO", default=None,
                        help="Export Video Design Book + Manual Upload Pack (optional folder path; defaults to <output_dir>/01_Manual_Upload_Pack)")
    parser.add_argument("--key-file", default="", help="Optional fallback path to local MiniMax API key file")
    args = parser.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8-sig"))
    out_dir = Path(cfg["output_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    video_path = Path(cfg["reference_video"])
    ref_imgs = prepare_clean_ref_images(cfg["reference_images"], out_dir / "refs_prepared")

    if args.export_manual_pack is not None:
        pack_target = (out_dir / "01_Manual_Upload_Pack") if args.export_manual_pack == "AUTO" else Path(args.export_manual_pack)
        export_manual_pack(cfg, video_path, ref_imgs, pack_target)

    model = cfg.get("model", "MiniMax-H3")
    resolution = cfg.get("resolution", "2K")
    duration = int(cfg.get("duration", 10))
    ratio = cfg.get("ratio", "16:9")
    generate_audio = bool(cfg.get("generate_audio", False))
    prompt = cfg["prompt"]

    if len(ref_imgs) > 9:
        print("ERROR: MiniMax-H3 supports at most 9 reference images.")
        sys.exit(1)
    if len(prompt) > 7000:
        print(f"ERROR: Prompt is {len(prompt)} chars (limit 7000 for MiniMax-H3).")
        sys.exit(1)

    # Official order: text -> reference_image 1..N -> reference_video 1
    content = [{"type": "text", "text": prompt}]
    for p in ref_imgs:
        content.append({
            "type": "image_url",
            "image_url": {"url": to_data_uri(p, "image/jpeg")},
            "role": "reference_image",
        })
    content.append({
        "type": "video_url",
        "video_url": {"url": to_data_uri(video_path, "video/mp4")},
        "role": "reference_video",
    })

    payload = {
        "model": model,
        "content": content,
        "resolution": resolution,
        "duration": duration,
        "ratio": ratio,
        "generate_audio": generate_audio,
    }

    payload_mb = len(json.dumps(payload).encode("utf-8")) / 1048576
    rate = 0.13 if resolution == "2K" else (0.08 if resolution == "768P" else 0.04)
    extra_imgs = max(0, len(ref_imgs) - 5)
    est_cost = (duration * 2) * rate + extra_imgs * 0.04

    mode, base_url, token = resolve_connection(args.key_file)
    masked = (token[:8] + "..." + token[-4:]) if len(token) > 14 else ("SET" if token else "MISSING")

    print("=== MINIMAX-H3 PRE-FLIGHT SUMMARY ===")
    print(f"Connection : {mode} ({base_url}) | token={masked}")
    print(f"Model      : {model} | Resolution={resolution} | Duration={duration}s | Ratio={ratio} | Audio={generate_audio}")
    print(f"Prompt     : {len(prompt)} chars (limit 7000)")
    print("--- PROMPT TEXT ---")
    print(prompt)
    print("--- END PROMPT ---")
    print(f"Video      : {video_path} ({video_path.stat().st_size/1048576:.2f} MB)")
    print(f"Images ({len(ref_imgs)}) : " + ", ".join(p.name for p in ref_imgs))
    print(f"Payload    : {payload_mb:.2f} MB (API limit: 64.00 MB)")
    print(f"Est. Cost  : ({duration}s in + {duration}s out) x ${rate:.2f} + {extra_imgs} extra img x $0.04 = ${est_cost:.2f}")

    if mode == "vds_proxy":
        bcode, bresp = api_req("GET", f"{base_url}/me/balance", token, timeout=15)
        if bcode == 200:
            print(f"Proxy Quota: user={bresp.get('user')} | spent=${bresp.get('spent_usd',0):.2f} / budget=${bresp.get('budget_usd',0):.2f} | remaining=${bresp.get('remaining_usd',0):.2f}")
        else:
            print(f"Proxy Quota Check Warning: HTTP {bcode} {bresp}")

    if payload_mb > 62.0:
        print("ERROR: Payload exceeds safe 62 MB threshold (API hard cap 64 MB). Compress video or images.")
        sys.exit(1)

    if args.dry_run or not args.execute:
        print("DRY_RUN_OK: Safe preview mode (default). Pass --execute --confirm-max-usd <USD> after explicit user approval to submit.")
        return

    if args.confirm_max_usd is not None and est_cost > args.confirm_max_usd + 1e-6:
        print(f"ERROR: Estimated cost ${est_cost:.2f} exceeds --confirm-max-usd ${args.confirm_max_usd:.2f}. Aborting.")
        sys.exit(1)

    if not token:
        print("ERROR: Neither INTERIOR_PROXY_URL+INTERIOR_USER_TOKEN nor MINIMAX_API_KEY is configured.")
        sys.exit(1)

    slug = cfg.get("output_slug", "interior")
    out_mp4 = out_dir / f"minimax_h3_{slug}_{resolution.lower()}_{duration}s.mp4"
    log_json = out_dir / f"minimax_task_log_{slug}_{resolution.lower()}_{duration}s.json"

    print("Submitting video generation task...", flush=True)
    code, resp = api_req("POST", f"{base_url}/v2/video_generation", token, payload)
    print(f"CREATE HTTP {code}: {json.dumps(resp, ensure_ascii=False)}", flush=True)
    log_json.write_text(json.dumps({"create_code": code, "create_resp": resp}, ensure_ascii=False, indent=2), encoding="utf-8")

    task_id = resp.get("task_id") or resp.get("id") or (resp.get("data") or {}).get("task_id")
    if code != 200 or not task_id:
        print("STOPPING: task creation failed.", flush=True)
        sys.exit(1)

    t0 = time.time()
    final_task = None
    while time.time() - t0 < 1800:
        time.sleep(15)
        qcode, qresp = api_req("GET", f"{base_url}/v2/query/video_generation/{task_id}", token, timeout=30)
        task = qresp.get("task") if isinstance(qresp.get("task"), dict) else qresp
        status = str(task.get("status", "")).lower()
        print(f"[{int(time.time()-t0):4d}s] HTTP {qcode} status={status}", flush=True)
        if status in ("succeeded", "success", "completed"):
            final_task = task
            break
        if status in ("failed", "fail", "cancelled", "canceled", "error"):
            log_json.write_text(json.dumps(qresp, ensure_ascii=False, indent=2), encoding="utf-8")
            print("TASK_FAILED:", json.dumps(qresp, ensure_ascii=False), flush=True)
            sys.exit(2)

    if not final_task:
        print("TIMEOUT waiting for generation task.", flush=True)
        sys.exit(3)

    log_json.write_text(json.dumps({"task": final_task}, ensure_ascii=False, indent=2), encoding="utf-8")
    dl_url = (final_task.get("content") or {}).get("url")
    if not dl_url:
        print("NO_DOWNLOAD_URL:", json.dumps(final_task, ensure_ascii=False), flush=True)
        sys.exit(4)

    print(f"Downloading -> {out_mp4} ...", flush=True)
    urllib.request.urlretrieve(dl_url, str(out_mp4))
    print(f"DOWNLOADED_OK: {out_mp4} ({out_mp4.stat().st_size/1048576:.2f} MB)", flush=True)
    print("USAGE:", json.dumps(final_task.get("usage"), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
