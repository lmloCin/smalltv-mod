#!/usr/bin/env python3
"""Spotify "now playing" bridge for the SmallTV (firmware 3.28.0-agy or later).

Reads the Windows media session of the Spotify app (the same data the volume
flyout shows: no Spotify login, no API key) and pushes it to the SmallTV:

  POST /api/np                JSON {"id","t","a","p","d","play"}
  POST /api/np/art?id=<id>&s=240   multipart, 240x240 raw RGB565 (little-endian)

The SmallTV shows the cover full screen with a small clock on top, and the
title, artist and a running timer on a darkened bottom while the music plays,
and goes back to its clock when Spotify pauses or closes.

  python tools/smalltv_spotify.py            run the bridge (Ctrl+C to stop)
  pythonw tools/smalltv_spotify.py           same, without a console window
  python tools/smalltv_spotify.py --test     push a fake track for 20 s
  python tools/smalltv_spotify.py --list     print the media sessions Windows sees

Needs: pip install pillow winrt-runtime winrt-Windows.Media.Control
       winrt-Windows.Storage.Streams winrt-Windows.Foundation
"""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import hashlib
import io
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.request

from PIL import Image

HOST = os.environ.get("SMALLTV_HOST", "192.168.15.83")
ART = 240
POLL_S = 1.0
KEEPALIVE_S = 4.0      # firmware drops the overlay after 12 s without a push
DRIFT_S = 2.0          # re-push when the position jumps (seek) more than this
PLAYING = 4            # GlobalSystemMediaTransportControlsSessionPlaybackStatus.PLAYING


def _post(path: str, body: bytes, ctype: str, timeout: float = 4.0) -> dict:
    req = urllib.request.Request(f"http://{HOST}{path}", data=body, method="POST",
                                 headers={"Content-Type": ctype, "Connection": "close"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        txt = r.read().decode("utf-8", "replace")
    try:
        return json.loads(txt)
    except ValueError:
        return {}


def push_state(track_id: str, title: str, artist: str, pos: float, dur: float, playing: bool) -> dict:
    body = json.dumps({"id": track_id, "t": title[:90], "a": artist[:60], "p": round(pos, 1),
                       "d": round(dur, 1), "play": playing}, ensure_ascii=False).encode("utf-8")
    return _post("/api/np", body, "application/json")


def square(img: Image.Image) -> Image.Image:
    img = img.convert("RGB")
    w, h = img.size
    side = min(w, h)
    return img.crop(((w - side) // 2, (h - side) // 2, (w + side) // 2, (h + side) // 2))


def to_rgb565(img: Image.Image, side: int = ART) -> bytes:
    img = square(img).resize((side, side), Image.LANCZOS)
    px = img.tobytes()
    out = bytearray(side * side * 2)
    for i in range(side * side):
        r, g, b = px[3 * i], px[3 * i + 1], px[3 * i + 2]
        v = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
        out[2 * i] = v & 0xFF
        out[2 * i + 1] = v >> 8
    return bytes(out)


def push_art(track_id: str, img: Image.Image) -> bool:
    raw = to_rgb565(img)
    boundary = "smalltvnp" + hashlib.md5(raw).hexdigest()[:12]
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"art.raw\"\r\n"
            f"Content-Type: application/octet-stream\r\n\r\n").encode() + raw + f"\r\n--{boundary}--\r\n".encode()
    q = urllib.request.quote(track_id, safe="")
    res = _post(f"/api/np/art?id={q}&s={ART}", body, f"multipart/form-data; boundary={boundary}", timeout=15.0)
    return bool(res.get("ok"))


def track_key(title: str, artist: str, album: str) -> str:
    return hashlib.sha1(f"{title}\x1f{artist}\x1f{album}".encode("utf-8")).hexdigest()[:16]


# ---- Windows media session ----------------------------------------------------
async def _read_thumbnail(ref) -> bytes | None:
    if ref is None:
        return None
    from winrt.windows.storage.streams import Buffer, DataReader, InputStreamOptions
    stream = await ref.open_read_async()
    size = int(stream.size)
    if size <= 0 or size > 4 * 1024 * 1024:
        return None
    buf = Buffer(size)
    buf = await stream.read_async(buf, size, InputStreamOptions.READ_AHEAD)
    try:
        return bytes(memoryview(buf))
    except TypeError:
        reader = DataReader.from_buffer(buf)
        data = bytearray(buf.length)
        reader.read_bytes(data)
        return bytes(data)


def _seconds(v) -> float:
    if isinstance(v, dt.timedelta):
        return v.total_seconds()
    try:
        return int(getattr(v, "duration", v)) / 1e7  # TimeSpan in 100 ns ticks
    except (TypeError, ValueError):
        return 0.0


async def _manager():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as M
    return await M.request_async()


def _spotify_session(mgr):
    for s in mgr.get_sessions():
        if "spotify" in (s.source_app_user_model_id or "").lower():
            return s
    return None


async def read_spotify(mgr) -> dict | None:
    s = _spotify_session(mgr)
    if s is None:
        return None
    props = await s.try_get_media_properties_async()
    pb = s.get_playback_info()
    tl = s.get_timeline_properties()
    playing = int(pb.playback_status) == PLAYING
    pos = _seconds(tl.position)
    dur = _seconds(tl.end_time) - _seconds(tl.start_time)
    # Spotify updates the timeline only now and then: run it on from its timestamp.
    updated = getattr(tl, "last_updated_time", None)
    if playing and isinstance(updated, dt.datetime):
        now = dt.datetime.now(updated.tzinfo or dt.timezone.utc)
        ahead = (now - updated).total_seconds()
        if 0 < ahead < 600:
            pos += ahead
    if dur > 0:
        pos = min(max(pos, 0.0), dur)
    return {"title": props.title or "", "artist": props.artist or "", "album": props.album_title or "",
            "pos": pos, "dur": max(dur, 0.0), "playing": playing, "thumb": props.thumbnail}


async def run_bridge() -> None:
    mgr = await _manager()
    last_key, last_play, last_push, last_pos = None, False, 0.0, 0.0
    art_sent_for = None
    while True:
        try:
            info = await read_spotify(mgr)
        except Exception as e:  # session vanished mid-read, etc.
            info = None
            print("read error:", e)
        now = time.monotonic()
        playing = bool(info and info["playing"] and info["title"])
        if playing:
            key = track_key(info["title"], info["artist"], info["album"])
            predicted = last_pos + (now - last_push)
            due = (key != last_key or not last_play or now - last_push >= KEEPALIVE_S
                   or abs(info["pos"] - predicted) > DRIFT_S)
            if due:
                try:
                    res = push_state(key, info["title"], info["artist"], info["pos"], info["dur"], True)
                    if key != last_key:
                        print(f"> {info['artist']} - {info['title']}")
                    last_key, last_play, last_push, last_pos = key, True, now, info["pos"]
                    if res.get("needArt") and art_sent_for != key:
                        data = await _read_thumbnail(info["thumb"])
                        if data and push_art(key, Image.open(io.BytesIO(data))):
                            art_sent_for = key
                except (urllib.error.URLError, OSError) as e:
                    print("SmallTV unreachable:", e)
        elif last_play:
            try:
                push_state(last_key or "", "", "", 0, 0, False)
            except (urllib.error.URLError, OSError):
                pass
            last_play = False
            print("| paused / closed: back to the clock")
        await asyncio.sleep(POLL_S)


async def list_sessions() -> None:
    mgr = await _manager()
    sessions = list(mgr.get_sessions())
    if not sessions:
        print("No media sessions. Start playing something in Spotify.")
    for s in sessions:
        p = await s.try_get_media_properties_async()
        print(f"{s.source_app_user_model_id}: {p.artist} - {p.title} "
              f"(status {int(s.get_playback_info().playback_status)})")


def test_cover() -> Image.Image:
    """Abstract sample cover: a sun over hills."""
    from PIL import ImageDraw
    img = Image.new("RGB", (256, 256))
    d = ImageDraw.Draw(img)
    for y in range(256):
        d.line([(0, y), (255, y)], fill=(240 - y // 2, 90 + y // 3, 60 + y // 2))
    d.ellipse([40, 30, 200, 190], fill=(255, 205, 80))
    d.polygon([(0, 256), (0, 170), (90, 120), (170, 180), (256, 130), (256, 256)], fill=(20, 110, 90))
    d.polygon([(0, 256), (0, 215), (120, 175), (256, 220), (256, 256)], fill=(10, 60, 70))
    return img


def run_test(secs: float = 20.0) -> None:
    title, artist, dur = "Aquarela do Brasil (Canção de Teste)", "SmallTV Ultra", 200.0
    key = track_key(title, artist, "test")
    res = push_state(key, title, artist, 42.0, dur, True)
    print("push:", res)
    if res.get("needArt"):
        print("art:", push_art(key, test_cover()))
    t0 = time.monotonic()
    while time.monotonic() - t0 < secs:
        time.sleep(KEEPALIVE_S)
        push_state(key, title, artist, 42.0 + time.monotonic() - t0, dur, True)
    push_state(key, "", "", 0, 0, False)
    print("done: back to the clock")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--seconds", type=float, default=20.0, help="length of --test")
    args = ap.parse_args()
    if args.test:
        run_test(args.seconds)
    elif args.list:
        asyncio.run(list_sessions())
    else:
        if sys.stdout is None:  # pythonw: no console, write to a log instead
            log = open(os.path.join(tempfile.gettempdir(), "smalltv_spotify.log"), "a",
                       encoding="utf-8", buffering=1)
            sys.stdout = sys.stderr = log
        print(time.strftime("%Y-%m-%d %H:%M:%S"), "bridge started, SmallTV at", HOST)
        while True:
            try:
                asyncio.run(run_bridge())
            except KeyboardInterrupt:
                break
            except Exception as e:  # keep the bridge alive across Windows media hiccups
                print("bridge error, restarting in 10 s:", repr(e))
                time.sleep(10)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
