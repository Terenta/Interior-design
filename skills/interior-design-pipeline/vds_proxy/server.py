"""
Lightweight MiniMax-H3 Video Generation Proxy Gateway for Team Sharing on VDS.
- Keeps the real MINIMAX_API_KEY strictly on the VDS (.env, never on client laptops).
- Issues per-user revocable Bearer tokens (stored as SHA-256 hashes in SQLite).
- Enforces model allowlist, concurrency limit, and exact USD budget reservation/settlement.
- Optional Telegram notifications on every completed video generation.
"""
import hashlib
import os
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Optional

import httpx
from fastapi import FastAPI, Header, HTTPException, Request

DB_PATH = Path(os.environ.get("PROXY_DB_PATH", "/app/data/proxy.db"))
MINIMAX_API_KEY = os.environ.get("MINIMAX_API_KEY", "").strip()
MINIMAX_BASE = os.environ.get("MINIMAX_API_BASE", "https://api.minimax.io").rstrip("/")
ALLOWED_MODELS = {
    m.strip() for m in os.environ.get("ALLOWED_MODELS", "MiniMax-H3,MiniMax-H3-Highspeed,MiniMax-H3-Lite").split(",")
    if m.strip()
}
MAX_CONCURRENT_PER_USER = int(os.environ.get("MAX_CONCURRENT_PER_USER", "2"))
TG_BOT_TOKEN = os.environ.get("TG_BOT_TOKEN", "").strip()
TG_ADMIN_CHAT_ID = os.environ.get("TG_ADMIN_CHAT_ID", "").strip()

# Official MiniMax-H3 per-second & extra-image pricing (USD)
PRICING = {
    ("MiniMax-H3", "2K"): (0.13, 0.04),
    ("MiniMax-H3", "768P"): (0.08, 0.04),
    ("MiniMax-H3", "480P"): (0.038, 0.04),
    ("MiniMax-H3-Highspeed", "768P"): (0.06, 0.03),
    ("MiniMax-H3-Highspeed", "480P"): (0.04, 0.03),
    ("MiniMax-H3-Lite", "768P"): (0.04, 0.02),
    ("MiniMax-H3-Lite", "480P"): (0.025, 0.02),
}

app = FastAPI(title="MiniMax-H3 Team Proxy Gateway", docs_url=None, redoc_url=None)


def get_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            token_hash TEXT UNIQUE NOT NULL,
            budget_usd REAL NOT NULL DEFAULT 10.0,
            spent_usd REAL NOT NULL DEFAULT 0.0,
            active INTEGER NOT NULL DEFAULT 1,
            created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tasks (
            task_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            model TEXT NOT NULL,
            resolution TEXT NOT NULL,
            duration INTEGER NOT NULL,
            est_cost_usd REAL NOT NULL,
            actual_cost_usd REAL,
            status TEXT NOT NULL DEFAULT 'running',
            settled INTEGER NOT NULL DEFAULT 0,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
    """)
    conn.commit()
    conn.close()


@app.on_event("startup")
def on_startup():
    init_db()


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def auth_user(authorization: Optional[str]) -> sqlite3.Row:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")
    raw = authorization.split(" ", 1)[1].strip()
    th = hash_token(raw)
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE token_hash = ?", (th,)).fetchone()
    conn.close()
    if not row or not row["active"]:
        raise HTTPException(status_code=401, detail="Invalid or revoked user token")
    return row


def calc_reserved_and_running(conn: sqlite3.Connection, user_id: int):
    r = conn.execute(
        "SELECT COALESCE(SUM(est_cost_usd), 0.0) AS res, COUNT(*) AS cnt "
        "FROM tasks WHERE user_id = ? AND settled = 0",
        (user_id,),
    ).fetchone()
    return float(r["res"]), int(r["cnt"])


def estimate_cost(body: dict) -> float:
    model = str(body.get("model", "MiniMax-H3"))
    resolution = str(body.get("resolution", "768P"))
    duration = int(body.get("duration", 10))
    sec_rate, img_rate = PRICING.get((model, resolution), (0.13, 0.04))

    content = body.get("content") or []
    img_cnt = sum(1 for item in content if isinstance(item, dict) and item.get("type") == "image_url")
    vid_cnt = sum(1 for item in content if isinstance(item, dict) and item.get("type") == "video_url")
    # Conservative input video estimate: assume input duration == output duration when reference_video present
    total_sec = duration * (2 if vid_cnt > 0 else 1)
    extra_imgs = max(0, img_cnt - 5)
    return round(total_sec * sec_rate + extra_imgs * img_rate, 4)


def compute_actual_cost(model: str, resolution: str, usage: dict, fallback: float) -> float:
    if not isinstance(usage, dict):
        return fallback
    sec_rate, img_rate = PRICING.get((model, resolution), (0.13, 0.04))
    total_sec = float(usage.get("total_seconds", 0))
    img_cnt = int(usage.get("input_image_count", 0))
    if total_sec <= 0:
        return fallback
    return round(total_sec * sec_rate + max(0, img_cnt - 5) * img_rate, 4)


async def notify_telegram(msg: str):
    if not TG_BOT_TOKEN or not TG_ADMIN_CHAT_ID:
        return
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(
                f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage",
                json={"chat_id": TG_ADMIN_CHAT_ID, "text": msg},
            )
    except Exception:
        pass


@app.get("/health")
async def health():
    return {"status": "ok", "key_configured": bool(MINIMAX_API_KEY), "allowed_models": sorted(ALLOWED_MODELS)}


@app.get("/me/balance")
async def me_balance(authorization: Optional[str] = Header(default=None)):
    user = auth_user(authorization)
    conn = get_db()
    reserved, running = calc_reserved_and_running(conn, user["id"])
    conn.close()
    remaining = max(0.0, round(user["budget_usd"] - user["spent_usd"] - reserved, 4))
    return {
        "user": user["name"],
        "budget_usd": round(user["budget_usd"], 4),
        "spent_usd": round(user["spent_usd"], 4),
        "reserved_usd": round(reserved, 4),
        "remaining_usd": remaining,
        "running_tasks": running,
        "max_concurrent": MAX_CONCURRENT_PER_USER,
    }


@app.post("/v2/video_generation")
async def proxy_create_video(request: Request, authorization: Optional[str] = Header(default=None)):
    if not MINIMAX_API_KEY:
        raise HTTPException(status_code=500, detail="Server MINIMAX_API_KEY not configured")
    user = auth_user(authorization)
    body = await request.json()

    model = str(body.get("model", ""))
    if model not in ALLOWED_MODELS:
        raise HTTPException(status_code=403, detail=f"Model '{model}' is not allowed. Allowed: {sorted(ALLOWED_MODELS)}")

    resolution = str(body.get("resolution", "768P"))
    duration = int(body.get("duration", 10))
    est_cost = estimate_cost(body)

    # Atomic pre-flight reservation BEFORE calling upstream MiniMax (prevents parallel overspend!)
    pending_id = f"pending_{uuid.uuid4().hex}"
    now = int(time.time())
    conn = get_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        u_fresh = conn.execute("SELECT budget_usd, spent_usd, active FROM users WHERE id = ?", (user["id"],)).fetchone()
        if not u_fresh or not u_fresh["active"]:
            conn.rollback()
            raise HTTPException(status_code=401, detail="User token revoked")
        reserved, running = calc_reserved_and_running(conn, user["id"])
        remaining = u_fresh["budget_usd"] - u_fresh["spent_usd"] - reserved
        if running >= MAX_CONCURRENT_PER_USER:
            conn.rollback()
            raise HTTPException(status_code=429, detail=f"Max concurrent tasks ({MAX_CONCURRENT_PER_USER}) reached.")
        if est_cost > remaining + 1e-6:
            conn.rollback()
            raise HTTPException(
                status_code=402,
                detail=f"Insufficient user quota: need ~${est_cost:.2f}, remaining ${max(0.0, remaining):.2f}.",
            )
        conn.execute(
            "INSERT INTO tasks (task_id, user_id, model, resolution, duration, est_cost_usd, status, settled, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, 'pending', 0, ?, ?)",
            (pending_id, user["id"], model, resolution, duration, est_cost, now, now),
        )
        conn.commit()
    except HTTPException:
        conn.close()
        raise
    except Exception:
        conn.rollback()
        conn.close()
        raise
    conn.close()

    def release_pending(reason: str = "failed"):
        c_rel = get_db()
        c_rel.execute(
            "UPDATE tasks SET status=?, settled=1, updated_at=? WHERE task_id=?",
            (reason, int(time.time()), pending_id),
        )
        c_rel.commit()
        c_rel.close()

    try:
        async with httpx.AsyncClient(timeout=240) as client:
            upstream = await client.post(
                f"{MINIMAX_BASE}/v2/video_generation",
                headers={"Authorization": f"Bearer {MINIMAX_API_KEY}", "Content-Type": "application/json"},
                json=body,
            )
    except Exception as exc:
        release_pending("upstream_error")
        raise HTTPException(status_code=502, detail=f"Upstream MiniMax request failed: {exc}")

    try:
        resp_json = upstream.json()
    except Exception:
        release_pending("upstream_bad_json")
        raise HTTPException(status_code=upstream.status_code, detail=upstream.text[:500])

    if upstream.status_code != 200:
        release_pending("upstream_rejected")
        raise HTTPException(status_code=upstream.status_code, detail=resp_json)

    task_id = resp_json.get("task_id") or resp_json.get("id")
    if task_id:
        conn = get_db()
        conn.execute(
            "UPDATE tasks SET task_id=?, status='running', updated_at=? WHERE task_id=?",
            (str(task_id), int(time.time()), pending_id),
        )
        conn.commit()
        conn.close()
    else:
        release_pending("missing_task_id")
    return resp_json


@app.get("/v2/query/video_generation/{task_id}")
async def proxy_query_video(task_id: str, authorization: Optional[str] = Header(default=None)):
    if not MINIMAX_API_KEY:
        raise HTTPException(status_code=500, detail="Server MINIMAX_API_KEY not configured")
    user = auth_user(authorization)

    conn = get_db()
    trow = conn.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
    conn.close()
    if not trow or trow["user_id"] != user["id"]:
        raise HTTPException(status_code=404, detail="Task not found for this user")

    async with httpx.AsyncClient(timeout=30) as client:
        upstream = await client.get(
            f"{MINIMAX_BASE}/v2/query/video_generation/{task_id}",
            headers={"Authorization": f"Bearer {MINIMAX_API_KEY}"},
        )

    try:
        resp_json = upstream.json()
    except Exception:
        raise HTTPException(status_code=upstream.status_code, detail=upstream.text[:500])

    if upstream.status_code != 200:
        raise HTTPException(status_code=upstream.status_code, detail=resp_json)

    task_obj = resp_json.get("task") if isinstance(resp_json.get("task"), dict) else resp_json
    status = str(task_obj.get("status", "")).lower()

    if not trow["settled"] and status in ("succeeded", "success", "completed", "failed", "fail", "cancelled", "canceled"):
        now = int(time.time())
        conn = get_db()
        # Atomic idempotent settlement
        cur = conn.execute("SELECT settled FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
        if cur and not cur["settled"]:
            if status in ("succeeded", "success", "completed"):
                actual = compute_actual_cost(trow["model"], trow["resolution"], task_obj.get("usage"), trow["est_cost_usd"])
                conn.execute(
                    "UPDATE tasks SET status='succeeded', actual_cost_usd=?, settled=1, updated_at=? WHERE task_id=?",
                    (actual, now, task_id),
                )
                conn.execute("UPDATE users SET spent_usd = spent_usd + ? WHERE id = ?", (actual, user["id"]))
                new_u = conn.execute("SELECT spent_usd, budget_usd FROM users WHERE id = ?", (user["id"],)).fetchone()
                conn.commit()
                conn.close()
                rem = max(0.0, new_u["budget_usd"] - new_u["spent_usd"])
                await notify_telegram(
                    f"MiniMax-H3 OK | {user['name']} | {trow['model']} {trow['resolution']} {trow['duration']}s | "
                    f"Cost: ${actual:.2f} | Remaining: ${rem:.2f}/${new_u['budget_usd']:.2f} | task={task_id}"
                )
            else:
                conn.execute(
                    "UPDATE tasks SET status=?, actual_cost_usd=0.0, settled=1, updated_at=? WHERE task_id=?",
                    (status, now, task_id),
                )
                conn.commit()
                conn.close()
        else:
            conn.close()

    return resp_json
