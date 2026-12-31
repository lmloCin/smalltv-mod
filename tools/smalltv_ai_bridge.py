#!/usr/bin/env python3
"""Zero-latency SmallTV activity & usage bridge for BOTH Antigravity and Claude Code.

Modes:
  --hook-agy                 Antigravity hooks.json handler (PreInvocation, PostToolUse, Stop)
  --hook-claude <state>      Claude Code settings.json hook handler (running | done)
  --worker ...               Detached background HTTP pusher (never blocks the AI agent)
  --test <agy|claude>        Live demo push (running -> 4s -> done) to verify on the SmallTV
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_HOST = os.environ.get("SMALLTV_HOST", "192.168.15.83")
STATE_FILE = Path.home() / ".gemini" / "smalltv_ai_usage.json"

# Soft reference budgets for local rolling 5h / 7d prompt activity meter
BUDGET_5H_PROMPTS = 40
BUDGET_7D_PROMPTS = 250
FIVE_HOURS_SEC = 5 * 3600
SEVEN_DAYS_SEC = 7 * 86400


def _load_state() -> dict:
    try:
        if STATE_FILE.exists():
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {"host": DEFAULT_HOST, "prompts": []}


def _save_state(state: dict) -> None:
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = STATE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(state), encoding="utf-8")
        tmp.replace(STATE_FILE)
    except Exception:
        pass


def _compute_rolling_usage(bump: bool, agent: str) -> tuple[str, dict]:
    now = time.time()
    state = _load_state()
    host = str(state.get("host") or DEFAULT_HOST)

    # Keep only last 7 days of timestamps
    prompts = [float(ts) for ts in state.get("prompts", []) if isinstance(ts, (int, float)) and now - float(ts) < SEVEN_DAYS_SEC]
    if bump:
        prompts.append(now)
    state["prompts"] = prompts
    _save_state(state)

    in_5h = [ts for ts in prompts if now - ts < FIVE_HOURS_SEC]
    in_7d = prompts

    pct_5h = min(100, round(len(in_5h) * 100.0 / max(1, BUDGET_5H_PROMPTS)))
    pct_7d = min(100, round(len(in_7d) * 100.0 / max(1, BUDGET_7D_PROMPTS)))
    if bump and pct_5h == 0:
        pct_5h = 2
    if bump and pct_7d == 0:
        pct_7d = 1

    if in_5h:
        sr_min = max(1, int(round((min(in_5h) + FIVE_HOURS_SEC - now) / 60.0)))
    else:
        sr_min = 300

    if in_7d:
        wr_min = max(1, int(round((min(in_7d) + SEVEN_DAYS_SEC - now) / 60.0)))
    else:
        wr_min = 10080

    st = "rejected" if pct_5h >= 100 else ("warning" if pct_5h >= 80 else "normal")
    return host, {
        "s": pct_5h,
        "sr": sr_min,
        "w": pct_7d,
        "wr": wr_min,
        "st": st,
        "ok": True,
        "agent": agent,
    }


def _try_claude_oauth_usage(agent: str) -> dict | None:
    """If Claude Code OAuth credentials exist locally, query Claude's usage endpoint like clawdmeter-daemon."""
    if agent != "claude":
        return None
    cred_path = Path.home() / ".claude" / ".credentials.json"
    if not cred_path.exists():
        return None
    try:
        creds = json.loads(cred_path.read_text(encoding="utf-8"))
        token = (creds.get("claudeAiOauth") or {}).get("accessToken")
        if not token:
            return None
        req = urllib.request.Request(
            "https://api.anthropic.com/api/oauth/usage",
            headers={
                "Authorization": f"Bearer {token}",
                "anthropic-beta": "oauth-2025-04-20",
                "Accept": "application/json",
                "User-Agent": "smalltv-ai-bridge/1.0",
            },
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        fh = data.get("five_hour") or {}
        sd = data.get("seven_day") or {}
        s_pct = round(float(fh.get("utilization") or 0.0))
        w_pct = round(float(sd.get("utilization") or 0.0))

        def mins_until(iso_str: str | None, fallback: int) -> int:
            if not iso_str:
                return fallback
            target = dt.datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
            diff = (target - dt.datetime.now(dt.timezone.utc)).total_seconds() / 60.0
            return max(1, int(round(diff)))

        sr = mins_until(fh.get("resets_at"), 300)
        wr = mins_until(sd.get("resets_at"), 10080)
        st = "rejected" if s_pct >= 100 else ("warning" if s_pct >= 80 else "normal")
        return {"s": s_pct, "sr": sr, "w": w_pct, "wr": wr, "st": st, "ok": True, "agent": "claude"}
    except Exception:
        return None


def _http_post(host: str, path: str, body: bytes = b"", content_type: str = "text/plain") -> None:
    req = urllib.request.Request(
        f"http://{host}{path}",
        data=body,
        headers={
            "Host": host,
            "Content-Type": content_type,
            "Content-Length": str(len(body)),
            "Connection": "close",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=1.8) as resp:
        resp.read()


def _run_worker(agent: str, act_state: str, bump: bool, host_override: str | None = None) -> int:
    host, rolling_payload = _compute_rolling_usage(bump=bump, agent=agent)
    if host_override:
        host = host_override
    oauth_payload = _try_claude_oauth_usage(agent)
    payload = oauth_payload or rolling_payload
    try:
        _http_post(host, "/api/usage", json.dumps(payload).encode("utf-8"), "application/json")
    except Exception:
        pass
    try:
        _http_post(host, f"/api/activity?state={act_state}&agent={agent}")
    except Exception:
        pass
    return 0


def _spawn_detached(agent: str, act_state: str, bump: bool) -> None:
    cmd = [sys.executable, str(Path(__file__).resolve()), "--worker", "--agent", agent, "--state", act_state]
    if bump:
        cmd.append("--bump")
    kwargs: dict = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
    }
    if os.name == "nt":
        kwargs["creationflags"] = 0x00000008 | 0x08000000  # DETACHED_PROCESS | CREATE_NO_WINDOW
    else:
        kwargs["start_new_session"] = True
    try:
        subprocess.Popen(cmd, **kwargs)
    except Exception:
        pass


def _handle_agy_hook() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        payload = {}

    event = str(payload.get("hookEventName") or "")
    if event == "PreInvocation":
        inv_num = int(payload.get("invocationNum", 0) or 0)
        _spawn_detached("agy", "running", bump=(inv_num == 0))
        sys.stdout.write('{"injectSteps":[],"terminationBehavior":""}\n')
    elif event == "PostToolUse":
        _spawn_detached("agy", "running", bump=False)
        sys.stdout.write("{}\n")
    elif event == "Stop":
        _spawn_detached("agy", "done", bump=False)
        sys.stdout.write('{"decision":"allow"}\n')
    else:
        sys.stdout.write("{}\n")
    sys.stdout.flush()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hook-agy", action="store_true")
    parser.add_argument("--hook-claude", choices=["running", "done", "idle"])
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--agent", default="agy")
    parser.add_argument("--state", default="running")
    parser.add_argument("--bump", action="store_true")
    parser.add_argument("--host", default=None)
    parser.add_argument("--test", choices=["agy", "claude"])
    args = parser.parse_args()

    if args.hook_agy:
        return _handle_agy_hook()
    if args.hook_claude:
        _spawn_detached("claude", args.hook_claude, bump=(args.hook_claude == "running"))
        return 0
    if args.worker:
        return _run_worker(args.agent, args.state, args.bump, args.host)
    if args.test:
        host = args.host or DEFAULT_HOST
        print(f"Pushing '{args.test}' RUNNING to {host}...")
        _run_worker(args.test, "running", bump=True, host_override=host)
        time.sleep(4.0)
        print(f"Pushing '{args.test}' DONE to {host} (will flash DONE & return to clock in 12s)...")
        _run_worker(args.test, "done", bump=False, host_override=host)
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
