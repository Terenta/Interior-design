#!/usr/bin/env python3
"""
Admin CLI for MiniMax-H3 Team VDS Proxy.
Run inside Docker container:
  docker compose exec proxy python manage_users.py add-user --name "Anna" --budget 15.0
  docker compose exec proxy python manage_users.py list-users
  docker compose exec proxy python manage_users.py set-budget --name "Anna" --budget 30.0
  docker compose exec proxy python manage_users.py revoke-user --name "Anna"
  docker compose exec proxy python manage_users.py usage-report
"""
import argparse
import hashlib
import os
import secrets
import sqlite3
import time
from datetime import datetime
from pathlib import Path

DB_PATH = Path(os.environ.get("PROXY_DB_PATH", "/app/data/proxy.db"))


def get_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=30)
    conn.row_factory = sqlite3.Row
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
    return conn


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def cmd_add(args):
    slug = "".join(c.lower() for c in args.name if c.isalnum())[:12] or "user"
    raw_token = f"dsgn_{slug}_{secrets.token_urlsafe(24)}"
    conn = get_db()
    conn.execute(
        "INSERT INTO users (name, token_hash, budget_usd, spent_usd, active, created_at) VALUES (?, ?, ?, 0.0, 1, ?)",
        (args.name, hash_token(raw_token), args.budget, int(time.time())),
    )
    conn.commit()
    conn.close()
    print(f"Created user '{args.name}' with budget ${args.budget:.2f}")
    print("Give this token to the user (shown ONCE, stored hashed):")
    print(f"  INTERIOR_USER_TOKEN={raw_token}")


def cmd_list(_args):
    conn = get_db()
    rows = conn.execute("SELECT id, name, budget_usd, spent_usd, active FROM users ORDER BY id").fetchall()
    conn.close()
    print(f"{'ID':>3} | {'Name':<18} | {'Status':<8} | {'Spent':>8} | {'Budget':>8} | {'Remaining':>9}")
    print("-" * 70)
    for r in rows:
        st = "ACTIVE" if r["active"] else "REVOKED"
        rem = max(0.0, r["budget_usd"] - r["spent_usd"])
        print(f"{r['id']:>3} | {r['name']:<18} | {st:<8} | ${r['spent_usd']:>7.2f} | ${r['budget_usd']:>7.2f} | ${rem:>8.2f}")


def cmd_budget(args):
    conn = get_db()
    cur = conn.execute("UPDATE users SET budget_usd = ? WHERE name = ?", (args.budget, args.name))
    conn.commit()
    conn.close()
    print(f"Updated budget for '{args.name}' -> ${args.budget:.2f} (rows={cur.rowcount})")


def cmd_toggle(args, active: int):
    conn = get_db()
    cur = conn.execute("UPDATE users SET active = ? WHERE name = ?", (active, args.name))
    conn.commit()
    conn.close()
    print(f"User '{args.name}' active={active} (rows={cur.rowcount})")


def cmd_usage(args):
    conn = get_db()
    rows = conn.execute("""
        SELECT t.task_id, u.name, t.model, t.resolution, t.duration, t.status, t.actual_cost_usd, t.est_cost_usd, t.created_at
        FROM tasks t JOIN users u ON u.id = t.user_id
        ORDER BY t.created_at DESC LIMIT ?
    """, (args.limit,)).fetchall()
    conn.close()
    print(f"{'Date (UTC)':<16} | {'User':<12} | {'Model':<11} | {'Spec':<8} | {'Status':<10} | {'Cost':>7} | Task ID")
    print("-" * 92)
    for r in rows:
        dt = datetime.utcfromtimestamp(r["created_at"]).strftime("%Y-%m-%d %H:%M")
        cost = r["actual_cost_usd"] if r["actual_cost_usd"] is not None else r["est_cost_usd"]
        print(f"{dt:<16} | {r['name']:<12} | {r['model']:<11} | {r['resolution']} {r['duration']}s | {r['status']:<10} | ${cost:>6.2f} | {r['task_id']}")


def main():
    p = argparse.ArgumentParser(description="Manage MiniMax-H3 VDS Proxy users & quotas")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add-user")
    p_add.add_argument("--name", required=True)
    p_add.add_argument("--budget", type=float, default=15.0)

    sub.add_parser("list-users")

    p_b = sub.add_parser("set-budget")
    p_b.add_argument("--name", required=True)
    p_b.add_argument("--budget", type=float, required=True)

    p_r = sub.add_parser("revoke-user")
    p_r.add_argument("--name", required=True)

    p_e = sub.add_parser("enable-user")
    p_e.add_argument("--name", required=True)

    p_u = sub.add_parser("usage-report")
    p_u.add_argument("--limit", type=int, default=30)

    args = p.parse_args()
    if args.cmd == "add-user":
        cmd_add(args)
    elif args.cmd == "list-users":
        cmd_list(args)
    elif args.cmd == "set-budget":
        cmd_budget(args)
    elif args.cmd == "revoke-user":
        cmd_toggle(args, 0)
    elif args.cmd == "enable-user":
        cmd_toggle(args, 1)
    elif args.cmd == "usage-report":
        cmd_usage(args)


if __name__ == "__main__":
    main()
