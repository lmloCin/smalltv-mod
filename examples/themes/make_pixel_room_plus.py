#!/usr/bin/env python3
"""Generate pixel-room-plus source folder: 6 time-of-day windows, day/night lamp, and 6 animated animals (black cat, two Lhasa Apsos, leopard gecko, rainbow boa, carcara, capybara) and a pixel girl who plays with them."""

from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).parent / "pixel-room-plus"


def lerp_color(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def draw_gradient(img: Image.Image, stops: list[tuple[float, tuple[int, int, int]]]) -> None:
    w, h = img.size
    draw = ImageDraw.Draw(img)
    for y in range(h):
        pos = y / max(1, h - 1)
        color = stops[-1][1]
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= pos <= p1:
                local_t = (pos - p0) / max(1e-6, p1 - p0)
                color = lerp_color(c0, c1, local_t)
                break
        draw.line((0, y, w - 1, y), fill=color)


def draw_cloud(d: ImageDraw.ImageDraw, x: int, y: int, color: str, shade: str) -> None:
    d.rectangle((x + 3, y + 2, x + 15, y + 6), fill=color)
    d.rectangle((x + 6, y, x + 12, y + 3), fill=color)
    d.rectangle((x + 1, y + 4, x + 17, y + 6), fill=color)
    d.rectangle((x + 2, y + 6, x + 16, y + 7), fill=shade)


def draw_hills(d: ImageDraw.ImageDraw, w: int, h: int, back_col: str, front_col: str, tree_col: str) -> None:
    d.polygon([(0, h - 12), (16, h - 20), (36, h - 13), (54, h - 19), (w - 1, h - 11), (w - 1, h - 1), (0, h - 1)], fill=back_col)
    d.polygon([(0, h - 7), (22, h - 13), (46, h - 8), (w - 1, h - 12), (w - 1, h - 1), (0, h - 1)], fill=front_col)
    for tx, ty in [(10, h - 14), (49, h - 13), (58, h - 15)]:
        d.polygon([(tx, ty - 6), (tx - 3, ty), (tx + 3, ty)], fill=tree_col)
        d.polygon([(tx, ty - 9), (tx - 2, ty - 4), (tx + 2, ty - 4)], fill=tree_col)


def build_window_frames() -> None:
    out_dir = ROOT / "animations" / "window"
    out_dir.mkdir(parents=True, exist_ok=True)
    w, h = 68, 58

    # 0: Madrugada (00:00-04:59) - deep midnight stars & crescent moon
    img = Image.new("RGB", (w, h))
    draw_gradient(img, [(0.0, (7, 11, 28)), (1.0, (18, 27, 56))])
    d = ImageDraw.Draw(img)
    for sx, sy in [(10, 9), (24, 15), (42, 8), (57, 14), (16, 28), (51, 27), (33, 21)]:
        d.point((sx, sy), fill="#fff3b0")
    d.rectangle((45, 10, 46, 11), fill="#ffe680")
    # Crescent moon
    d.ellipse((13, 9, 23, 19), fill="#fff1b8")
    d.ellipse((16, 8, 25, 17), fill=(10, 15, 35))
    draw_hills(d, w, h, "#111a33", "#0b1224", "#080d1c")
    img.save(out_dir / "000.png")

    # 1: Amanhecer (05:00-06:59) - dawn violet -> rose -> golden horizon
    img = Image.new("RGB", (w, h))
    draw_gradient(img, [(0.0, (44, 38, 94)), (0.45, (148, 78, 130)), (0.8, (242, 148, 114)), (1.0, (255, 214, 140))])
    d = ImageDraw.Draw(img)
    d.ellipse((25, 31, 41, 47), fill="#ffe28a")
    d.ellipse((27, 33, 39, 45), fill="#fff6cc")
    draw_cloud(d, 7, 13, "#f7b2ad", "#d48496")
    draw_cloud(d, 42, 18, "#fcd5b5", "#e09f99")
    draw_hills(d, w, h, "#3f3359", "#28223d", "#1e1930")
    img.save(out_dir / "001.png")

    # 2: Manha (07:00-11:59) - crisp morning sky
    img = Image.new("RGB", (w, h))
    draw_gradient(img, [(0.0, (66, 158, 235)), (1.0, (162, 222, 255))])
    d = ImageDraw.Draw(img)
    d.ellipse((10, 9, 22, 21), fill="#fff394")
    d.ellipse((12, 11, 20, 19), fill="#ffffff")
    draw_cloud(d, 38, 11, "#ffffff", "#d4ecff")
    draw_cloud(d, 14, 24, "#ffffff", "#d4ecff")
    draw_hills(d, w, h, "#4ea865", "#388a4e", "#246638")
    img.save(out_dir / "002.png")

    # 3: Tarde (12:00-16:59) - bright sunny afternoon + tiny flying birds
    img = Image.new("RGB", (w, h))
    draw_gradient(img, [(0.0, (32, 124, 224)), (1.0, (124, 198, 252))])
    d = ImageDraw.Draw(img)
    d.ellipse((43, 7, 57, 21), fill="#ffe875")
    d.ellipse((45, 9, 55, 19), fill="#fffbe0")
    draw_cloud(d, 6, 13, "#ffffff", "#cde5fa")
    draw_cloud(d, 35, 25, "#ffffff", "#cde5fa")
    # Tiny pixel birds
    for bx, by in [(27, 17), (32, 14)]:
        d.point([(bx - 1, by), (bx, by + 1), (bx + 1, by)], fill="#1b4978")
    draw_hills(d, w, h, "#459e54", "#2f7d3d", "#1e5929")
    img.save(out_dir / "003.png")

    # 4: Por do Sol (17:00-18:59) - fiery sunset
    img = Image.new("RGB", (w, h))
    draw_gradient(img, [(0.0, (52, 26, 86)), (0.4, (176, 56, 94)), (0.75, (242, 118, 56)), (1.0, (255, 198, 88))])
    d = ImageDraw.Draw(img)
    d.ellipse((24, 28, 44, 48), fill="#ff6b35")
    d.ellipse((27, 31, 41, 45), fill="#ffd166")
    draw_cloud(d, 6, 15, "#ff9e6d", "#c75268")
    draw_cloud(d, 43, 12, "#f78379", "#a83e6c")
    draw_hills(d, w, h, "#3b1f3b", "#241229", "#170b1c")
    img.save(out_dir / "004.png")

    # 5: Noite (19:00-23:59) - night sky with glowing city skyline & moon
    img = Image.new("RGB", (w, h))
    draw_gradient(img, [(0.0, (12, 19, 46)), (1.0, (29, 43, 83))])
    d = ImageDraw.Draw(img)
    for sx, sy in [(8, 8), (22, 12), (35, 7), (59, 10), (13, 23), (40, 20)]:
        d.point((sx, sy), fill="#fff3b0")
    d.ellipse((46, 9, 56, 19), fill="#fff3c4")
    d.ellipse((48, 11, 51, 14), fill="#e3d298")
    # City skyline with warm lit windows
    buildings = [(2, 39, 13, 57), (14, 33, 26, 57), (27, 41, 38, 57), (39, 30, 52, 57), (53, 37, 66, 57)]
    for bx1, by1, bx2, by2 in buildings:
        d.rectangle((bx1, by1, bx2, by2), fill="#121a30")
        for wy in range(by1 + 3, by2 - 4, 5):
            for wx in range(bx1 + 2, bx2 - 2, 4):
                if (wx + wy) % 3 != 0:
                    d.rectangle((wx, wy, wx + 1, wy + 2), fill="#ffd166")
    img.save(out_dir / "005.png")


def build_room_overlay() -> None:
    img_dir = ROOT / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    room = Image.new("RGBA", (240, 240), (21, 34, 56, 255))
    d = ImageDraw.Draw(room)

    # Subtle cozy wallpaper stripes
    for x in range(0, 240, 16):
        d.line((x, 0, x, 199), fill=(25, 39, 64, 255))

    # Top header backing card subtle dark panel for crisp clock readability
    d.rounded_rectangle((28, 16, 212, 98), radius=10, fill=(16, 26, 44, 255), outline=(38, 57, 86, 255), width=2)

    # Floor & floorboards
    d.rectangle((0, 200, 239, 239), fill=(40, 54, 74, 255))
    d.line((0, 200, 239, 200), fill=(62, 80, 105, 255))
    for x in range(0, 260, 28):
        d.line((x, 201, x - 18, 239), fill=(54, 68, 90, 255))

    # Window outer frame (22..97, 112..177), glass cutout at (26..93, 116..173) => 68x58
    d.rectangle((21, 111, 98, 178), fill=(53, 73, 97, 255), outline=(134, 158, 181, 255), width=3)
    # Punch transparent hole for the 68x58 dynamic sky layer underneath
    d.rectangle((26, 116, 93, 173), fill=(0, 0, 0, 0))
    # Draw window crossbars (muntins) on top of transparent glass!
    d.rectangle((58, 114, 61, 175), fill=(134, 158, 181, 255))
    d.rectangle((24, 143, 95, 146), fill=(134, 158, 181, 255))
    # Window sill
    d.rectangle((17, 177, 102, 181), fill=(154, 176, 196, 255))

    # Small wall picture / shelf on the right wall
    d.rectangle((198, 118, 224, 144), fill=(32, 48, 72, 255), outline=(120, 142, 166, 255), width=2)
    d.polygon([(202, 140), (209, 129), (215, 136), (219, 131), (221, 140)], fill=(92, 158, 132, 255))
    d.ellipse((214, 123, 218, 127), fill=(255, 222, 138, 255))

    # Wooden desk (y = 192..199) + desk legs
    d.rectangle((16, 192, 224, 198), fill=(183, 131, 85, 255))
    d.line((16, 192, 224, 192), fill=(214, 164, 114, 255))
    d.rectangle((26, 199, 33, 234), fill=(135, 92, 56, 255))
    d.rectangle((207, 199, 214, 234), fill=(135, 92, 56, 255))

    # Cute potted pixel plant on far-left of desk (x=24..42, y=174..191)
    d.polygon([(26, 183), (38, 183), (36, 191), (28, 191)], fill=(196, 104, 72, 255))
    d.rectangle((25, 181, 39, 183), fill=(214, 120, 86, 255))
    d.ellipse((28, 172, 36, 181), fill=(72, 176, 104, 255))
    d.ellipse((24, 175, 31, 181), fill=(56, 150, 86, 255))
    d.ellipse((33, 175, 40, 181), fill=(92, 196, 120, 255))

    room.save(img_dir / "room.png")


def build_lamp_frames() -> None:
    out_dir = ROOT / "animations" / "lamp"
    out_dir.mkdir(parents=True, exist_ok=True)
    # 30x40 at x=202, y=152 (right end of the desk, under the wall picture)
    for idx, is_on in enumerate([True, False]):
        img = Image.new("RGBA", (30, 40), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if is_on:
            # Soft warm light cone
            d.polygon([(14, 14), (2, 39), (27, 39)], fill=(255, 218, 120, 70))
            d.polygon([(14, 15), (6, 39), (23, 39)], fill=(255, 230, 150, 95))
        # Base & arm
        d.rectangle((9, 36, 21, 39), fill="#d4a359")
        d.line([(15, 36), (19, 22), (14, 12)], fill="#b0823e", width=2)
        # Shade
        shade_col = "#f2c14e" if is_on else "#6c7d94"
        d.polygon([(7, 15), (21, 15), (17, 7), (11, 7)], fill=shade_col)
        if is_on:
            d.ellipse((11, 13, 17, 18), fill="#fff6bd")
        img.save(out_dir / f"{idx:03d}.png")


def draw_black_cat(frame: int) -> Image.Image:
    # Black cat with yellow-green eyes, tail swishing
    img = Image.new("RGBA", (64, 56), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fur, fur_hi, fur_sh = "#25222c", "#3b3746", "#17151c"
    blink = frame == 2
    tail_y = [32, 27, 23, 27][frame]
    d.line([(43, 47), (53, 45), (55, tail_y)], fill=fur_sh, width=6)
    d.line([(43, 47), (53, 45), (55, tail_y)], fill=fur, width=4)
    d.ellipse((52, tail_y - 3, 58, tail_y + 3), fill=fur)
    d.rounded_rectangle((17, 29, 45, 54), radius=8, fill=fur)
    d.rounded_rectangle((23, 36, 37, 53), radius=5, fill=fur_hi)
    d.rounded_rectangle((19, 50, 27, 55), radius=2, fill=fur_hi)
    d.rounded_rectangle((33, 50, 41, 55), radius=2, fill=fur_hi)
    hy = 13 + (1 if frame == 1 else 0)
    d.rounded_rectangle((15, hy, 44, hy + 21), radius=6, fill=fur)
    d.polygon([(16, hy + 3), (16, hy - 7), (26, hy + 2)], fill=fur)
    d.polygon([(18, hy + 2), (18, hy - 4), (24, hy + 2)], fill="#7a4f63")
    d.polygon([(33, hy + 2), (43, hy - 7), (43, hy + 3)], fill=fur)
    d.polygon([(35, hy + 2), (41, hy - 4), (41, hy + 2)], fill="#7a4f63")
    d.line((17, hy + 1, 25, hy + 1), fill=fur_hi)  # rim light on the head
    if blink:
        d.line((20, hy + 10, 24, hy + 10), fill="#c8e64a", width=1)
        d.line((34, hy + 10, 38, hy + 10), fill="#c8e64a", width=1)
    else:
        d.rectangle((20, hy + 7, 25, hy + 12), fill="#c8e64a")
        d.rectangle((34, hy + 7, 39, hy + 12), fill="#c8e64a")
        d.rectangle((22, hy + 7, 23, hy + 12), fill="#141217")
        d.rectangle((36, hy + 7, 37, hy + 12), fill="#141217")
        d.point((21, hy + 8), fill="#ffffff")
        d.point((35, hy + 8), fill="#ffffff")
    d.rectangle((28, hy + 13, 31, hy + 15), fill="#c27a8c")
    d.line((10, hy + 13, 16, hy + 14), fill="#8a8696")
    d.line((43, hy + 14, 49, hy + 13), fill="#8a8696")
    return img


def _lhasa(d: ImageDraw.ImageDraw, ox: int, frame: int, female: bool) -> None:
    # One small white short-haired Lhasa Apso, ~28 px wide, sitting and facing front.
    # The female wears a little topknot ("pito") with a pink tie, the male a blue necktie.
    fur, fur_sh, fur_dk = "#f6f3ee", "#d9d3ca", "#bfb6aa"
    bob = 1 if frame % 2 else 0
    wag = [0, -2, 0, 2][frame]
    # Curled tail peeking over the back
    d.ellipse((ox + 21 + wag, 30, ox + 28 + wag, 37), fill=fur_sh)
    d.ellipse((ox + 22 + wag, 30, ox + 27 + wag, 35), fill=fur)
    # Haunches, body, front legs
    d.ellipse((ox + 2, 42, ox + 12, 55), fill=fur_sh)
    d.ellipse((ox + 16, 42, ox + 26, 55), fill=fur_sh)
    d.rounded_rectangle((ox + 5, 30, ox + 23, 52), radius=6, fill=fur)
    d.rounded_rectangle((ox + 9, 34, ox + 19, 50), radius=4, fill="#ffffff")
    for lx in (ox + 8, ox + 17):
        d.rectangle((lx, 46, lx + 3, 54), fill=fur)
        d.line((lx, 55, lx + 3, 55), fill=fur_dk)
        d.line((lx + 3, 47, lx + 3, 54), fill=fur_sh)
    # Head
    hy = 15 + bob
    d.rounded_rectangle((ox + 3, hy, ox + 21, hy + 16), radius=6, fill=fur)
    # Short floppy ears
    d.rounded_rectangle((ox + 1, hy + 3, ox + 6, hy + 12), radius=2, fill=fur_sh)
    d.rounded_rectangle((ox + 18, hy + 3, ox + 23, hy + 12), radius=2, fill=fur_sh)
    # Eyes
    if frame == 3:
        d.line((ox + 7, hy + 7, ox + 9, hy + 7), fill="#1a1412")
        d.line((ox + 15, hy + 7, ox + 17, hy + 7), fill="#1a1412")
    else:
        d.rectangle((ox + 7, hy + 6, ox + 9, hy + 8), fill="#1a1412")
        d.rectangle((ox + 15, hy + 6, ox + 17, hy + 8), fill="#1a1412")
        d.point((ox + 7, hy + 6), fill="#ffffff")
        d.point((ox + 15, hy + 6), fill="#ffffff")
    if female:  # little lashes
        d.point([(ox + 6, hy + 5), (ox + 18, hy + 5)], fill="#1a1412")
    # Muzzle, black nose, tongue
    d.rounded_rectangle((ox + 8, hy + 9, ox + 16, hy + 15), radius=3, fill="#ffffff")
    d.rectangle((ox + 11, hy + 9, ox + 13, hy + 11), fill="#141010")
    d.line((ox + 12, hy + 12, ox + 12, hy + 13), fill=fur_dk)
    if frame in (1, 2):
        d.rectangle((ox + 11, hy + 14, ox + 13, hy + 16), fill="#f26b8a")
    if female:
        # Topknot ("pito") with a pink hair tie
        d.ellipse((ox + 9, hy - 7, ox + 15, hy), fill=fur)
        d.point((ox + 11, hy - 6), fill=fur_sh)
        d.rectangle((ox + 9, hy - 1, ox + 15, hy), fill="#ff6fae")
        d.point((ox + 16, hy - 1), fill="#ff6fae")
    else:
        # Blue necktie with a knot under the chin
        d.rectangle((ox + 7, hy + 16, ox + 17, hy + 17), fill="#e9e6e0")
        d.rectangle((ox + 11, hy + 17, ox + 13, hy + 19), fill="#1f4fb8")
        d.polygon([(ox + 11, hy + 20), (ox + 13, hy + 20), (ox + 15, hy + 28), (ox + 12, hy + 31), (ox + 9, hy + 28)],
                  fill="#2f63d6")
        d.line((ox + 10, hy + 24, ox + 14, hy + 22), fill="#9cc0ff")
        d.line((ox + 10, hy + 28, ox + 14, hy + 26), fill="#9cc0ff")


def draw_lhasas(frame: int) -> Image.Image:
    # Two white short-haired Lhasa Apsos: the female (topknot) and the male (necktie)
    img = Image.new("RGBA", (64, 56), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    _lhasa(d, 33, (frame + 1) % 4, female=False)
    _lhasa(d, 4, frame, female=True)
    return img


def draw_gecko(frame: int) -> Image.Image:
    # Leopard gecko: yellow with black spots, fat banded tail, big eyes and a smile
    img = Image.new("RGBA", (64, 56), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    yel, yel_sh, belly = "#f2c94c", "#d9a832", "#fbefc9"
    tail_dy = [0, -1, 0, 1][frame]
    head_dy = -1 if frame == 1 else 0
    # Fat carrot tail (right) with lavender-white bands
    d.polygon([(40, 42), (54, 42 + tail_dy), (62, 48 + tail_dy), (54, 53 + tail_dy), (40, 53)], fill=yel)
    for bx in (45, 52):
        d.line((bx, 42 + tail_dy, bx + 1, 53 + tail_dy), fill="#ece6f5", width=2)
    # Legs with little toes
    for lx, ly in ((14, 49), (22, 50), (34, 50), (40, 49)):
        d.rectangle((lx, ly, lx + 3, 54), fill=yel_sh)
        d.line((lx - 1, 55, lx + 4, 55), fill=yel_sh)
    # Body
    d.ellipse((12, 39, 44, 54), fill=yel)
    d.ellipse((16, 47, 40, 54), fill=belly)
    # Head facing left
    hy = 37 + head_dy
    d.ellipse((1, hy, 20, hy + 13), fill=yel)
    d.ellipse((3, hy + 7, 16, hy + 13), fill=belly)
    # Black leopard spots
    for sx, sy in ((19, 42), (25, 41), (31, 43), (37, 41), (22, 46), (34, 46), (28, 45), (43, 45), (49, 46), (56, 48),
                   (11, hy + 2), (15, hy + 4), (8, hy + 1)):
        d.rectangle((sx, sy, sx + 1, sy + 1), fill="#3a2e20")
    # Big eye
    if frame == 3:
        d.line((5, hy + 5, 9, hy + 5), fill="#2a2018")
    else:
        d.ellipse((4, hy + 2, 10, hy + 8), fill="#2a2018")
        d.point((5, hy + 3), fill="#ffffff")
        d.point((6, hy + 3), fill="#ffffff")
    # Iconic smile
    d.line([(1, hy + 9), (5, hy + 11), (12, hy + 10)], fill="#8a5a2a")
    if frame == 1:  # licks its eye-level lips with a pink tongue
        d.rectangle((0, hy + 9, 2, hy + 10), fill="#f27a8c")
    return img


def draw_boa(frame: int) -> Image.Image:
    # Brazilian rainbow boa (jiboia arco-iris): coiled, head raised, iridescent sheen, tongue flicks
    img = Image.new("RGBA", (64, 56), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    body, body_sh, ring, ring_in = "#c8662e", "#8f3f1c", "#4a1a10", "#e8924e"
    sway = [0, -1, -2, -1][frame]
    # Three stacked coils
    for box in ((10, 44, 58, 55), (16, 36, 54, 47), (22, 29, 50, 39)):
        d.ellipse(box, fill=body_sh)
        x1, y1, x2, y2 = box
        d.ellipse((x1 + 1, y1, x2 - 1, y2 - 2), fill=body)
        # Dark ocelli rings with orange centres
        step = 8
        for rx in range(x1 + 5, x2 - 4, step):
            d.ellipse((rx, y1 + 2, rx + 4, y1 + 6), fill=ring)
            d.point((rx + 2, y1 + 4), fill=ring_in)
    # Rainbow sheen shimmering along the top of the coils
    sheen = ["#6fd0ff", "#b98cff", "#7dffb0", "#ffe36f"]
    for k, (sx, sy) in enumerate(((20, 44), (30, 44), (40, 44), (26, 36), (36, 36), (30, 29), (44, 30))):
        d.point((sx + (frame * 2) % 6, sy), fill=sheen[(k + frame) % 4])
    # Neck rising from the top coil to the head (facing left, toward the girl)
    d.line([(28, 32), (22, 26 + sway), (15, 22 + sway)], fill=body_sh, width=7, joint="curve")
    d.line([(28, 32), (22, 26 + sway), (15, 22 + sway)], fill=body, width=5, joint="curve")
    d.ellipse((20, 25 + sway, 23, 28 + sway), fill=ring)
    hy = 17 + sway
    d.ellipse((3, hy, 18, hy + 9), fill=body)
    d.line((5, hy + 2, 15, hy + 2), fill=body_sh)  # head stripes
    d.line((6, hy + 4, 13, hy + 4), fill=body_sh)
    d.point((7, hy + 2), fill="#6fd0ff")
    d.rectangle((7, hy + 3, 8, hy + 4), fill="#120c0a")  # eye
    d.point((3, hy + 6), fill="#120c0a")  # nostril
    if frame in (1, 3):  # forked tongue flick
        d.line((2, hy + 7, -1 + 1, hy + 7), fill="#e8304a")
        d.point([(0, hy + 6), (0, hy + 8)], fill="#e8304a")
    return img


def draw_caracara(frame: int) -> Image.Image:
    # Carcara (Southern crested caracara): black cap, cream face & neck, orange face skin,
    # barred chest, dark body, long yellow legs. Faces left, flaps wings across 4 frames.
    img = Image.new("RGBA", (64, 56), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    dark, dark_hi, cream, bar = "#2b221d", "#43362e", "#f1e6cf", "#5a4636"
    if frame == 0:
        d.polygon([(22, 22), (17, 44), (27, 46)], fill=dark)
        d.polygon([(42, 22), (47, 44), (38, 46)], fill=dark)
    elif frame in (1, 3):
        d.polygon([(23, 24), (5, 18), (9, 36), (23, 40)], fill=dark)
        d.polygon([(41, 24), (59, 18), (55, 36), (41, 40)], fill=dark)
        d.polygon([(7, 20), (10, 21), (11, 30), (8, 30)], fill="#e9e0cc")  # pale primary patch
        d.polygon([(57, 20), (54, 21), (53, 30), (56, 30)], fill="#e9e0cc")
    else:
        d.polygon([(24, 23), (3, 6), (7, 28), (24, 36)], fill=dark)
        d.polygon([(40, 23), (61, 6), (57, 28), (40, 36)], fill=dark)
        d.polygon([(5, 9), (9, 12), (9, 22), (6, 22)], fill="#e9e0cc")
        d.polygon([(59, 9), (55, 12), (55, 22), (58, 22)], fill="#e9e0cc")
    # Pale barred tail
    d.polygon([(28, 40), (36, 40), (39, 50), (25, 50)], fill="#e2d6bc")
    for ty in (43, 46, 49):
        d.line((26, ty, 38, ty), fill=bar)
    # Body + barred chest
    d.ellipse((22, 20, 42, 44), fill=dark)
    d.ellipse((24, 20, 36, 34), fill=cream)
    for by in range(27, 34, 3):  # fine barring on the lower chest
        for bx in range(26, 35, 2):
            d.point((bx + (by % 2), by), fill="#9c8468")
    # Long yellow legs
    for lx in (27, 35):
        d.line((lx, 42, lx, 54), fill="#f2c230", width=2)
        d.line((lx - 3, 55, lx + 2, 55), fill="#f2c230")
    # Head (facing left): cream face, black crested cap, orange skin, pale hooked beak
    hy = 5 - (1 if frame == 2 else 0)
    d.ellipse((20, hy + 2, 38, hy + 18), fill=cream)
    d.chord((20, hy, 40, hy + 14), start=180, end=360, fill="#141010")
    d.polygon([(36, hy + 4), (43, hy + 3), (38, hy + 8)], fill="#141010")  # crest at the back
    d.ellipse((19, hy + 8, 27, hy + 14), fill="#ff6a2a")
    if frame == 3:
        d.line((25, hy + 9, 27, hy + 9), fill="#1c1613")
    else:
        d.rectangle((25, hy + 8, 27, hy + 10), fill="#5a3410")
        d.point((26, hy + 9), fill="#1c1613")
    d.polygon([(20, hy + 10), (13, hy + 11), (12, hy + 14), (15, hy + 15), (20, hy + 14)], fill="#b8c7d0")
    d.point([(12, hy + 15), (13, hy + 15)], fill="#7d8c96")
    return img


def draw_capybara(frame: int) -> Image.Image:
    # Chill Brazilian capybara loafing on desk with a tiny orange balanced on its head!
    img = Image.new("RGBA", (64, 56), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    breathe = 1 if frame in (1, 2) else 0
    # Plump loaf body
    d.rounded_rectangle((18, 28 - breathe, 54, 53), radius=11, fill="#9c6644")
    d.rounded_rectangle((22, 33 - breathe, 50, 51), radius=8, fill="#ab7450")
    # Little tucked paws
    d.rounded_rectangle((19, 50, 27, 55), radius=2, fill="#6e442b")
    d.rounded_rectangle((42, 50, 50, 55), radius=2, fill="#6e442b")
    # Iconic blocky snout/head (facing left)
    hy = 19 - breathe
    d.rounded_rectangle((8, hy, 32, hy + 20), radius=7, fill="#a8704c")
    # Darker muzzle front
    d.rounded_rectangle((7, hy + 5, 16, hy + 19), radius=5, fill="#784b30")
    # Nostril & calm chew mouth
    d.rectangle((9, hy + 8, 11, hy + 10), fill="#331e12")
    chew = 1 if frame % 2 == 1 else 0
    d.line((9, hy + 15 + chew, 14, hy + 15), fill="#331e12")
    # Little round ear (flicks on frame 3)
    ear_dx = 1 if frame == 3 else 0
    d.ellipse((25 + ear_dx, hy - 3, 31 + ear_dx, hy + 3), fill="#784b30")
    # Chill half-closed zen eye
    if frame == 2:
        d.line((19, hy + 8, 24, hy + 8), fill="#29180e", width=2)
    else:
        d.rectangle((20, hy + 7, 24, hy + 9), fill="#29180e")
        d.line((19, hy + 6, 25, hy + 6), fill="#784b30", width=2)
    # Tiny orange/tangerine balanced on top of head!
    ox, oy = 18, hy - 7
    d.ellipse((ox, oy, ox + 7, oy + 6), fill="#ff8811")
    d.polygon([(ox + 4, oy), (ox + 7, oy - 3), (ox + 8, oy)], fill="#4caf50")
    return img


def build_pet_frames() -> None:
    out_dir = ROOT / "animations" / "pets"
    out_dir.mkdir(parents=True, exist_ok=True)
    drawers = [draw_black_cat, draw_lhasas, draw_gecko, draw_boa, draw_caracara, draw_capybara]
    idx = 0
    for fn in drawers:
        for f in range(4):
            img = fn(f)
            img.save(out_dir / f"{idx:03d}.png")
            idx += 1


# ---------------------------------------------------------------------------
# The girl: long dark wavy hair, oversized olive cable-knit cropped sweater,
# white polka-dot shirt peeking under the hem, dark wide-leg jeans.
# Canvas 68x92 placed at (100, 146): she stands on the floor in front of the
# desk, between the window (left) and the animals (right). Every 10 s cycle:
# seconds 0-4 she plays with the animal on the desk, seconds 5-9 she does
# something else (window, wave, stretch, book, coffee).
# ---------------------------------------------------------------------------
GIRL_W, GIRL_H = 68, 92
GX = 28  # body centre in canvas
HAIR, HAIR_HI = "#1b1517", "#3a2c31"
SKIN, SKIN_SH = "#c98d66", "#a8704f"
SWEATER, SWEATER_SH, SWEATER_HI = "#5e4d1f", "#463a15", "#76632c"
SHIRT, DOT = "#eceef2", "#2b2d3a"
JEANS, JEANS_SH, JEANS_HI = "#2a3963", "#1d284a", "#3a4c80"
SHOE, SOLE = "#2a2422", "#8a7d74"
EYE, BLUSH, MOUTH = "#1d1418", "#e88a8a", "#8c3a3a"
GLASSES, LENS_GLINT = "#2a1622", "#e8f2ff"
SL, SR = (GX - 11, 35), (GX + 11, 35)


def _arm(d: ImageDraw.ImageDraw, pts: list[tuple[int, int]], dy: int) -> None:
    pts = [(x, y + dy) for x, y in pts]
    d.line(pts, fill=SWEATER_SH, width=7, joint="curve")
    d.line(pts, fill=SWEATER, width=5, joint="curve")
    for x, y in pts[:-1]:
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=SWEATER)
    hx, hy = pts[-1]
    d.ellipse((hx - 2, hy - 2, hx + 2, hy + 2), fill=SKIN)
    d.point((hx - 1, hy + 1), fill=SKIN_SH)


def _heart(d: ImageDraw.ImageDraw, x: int, y: int, col: str = "#ff6f91") -> None:
    d.rectangle((x, y, x + 1, y + 1), fill=col)
    d.rectangle((x + 3, y, x + 4, y + 1), fill=col)
    d.rectangle((x - 1, y + 1, x + 5, y + 2), fill=col)
    d.rectangle((x, y + 3, x + 4, y + 3), fill=col)
    d.rectangle((x + 1, y + 4, x + 3, y + 4), fill=col)
    d.point((x + 2, y + 5), fill=col)


def _sparkle(d: ImageDraw.ImageDraw, x: int, y: int, col: str = "#fff1a8") -> None:
    d.point([(x, y - 2), (x, y - 1), (x, y), (x, y + 1), (x, y + 2), (x - 2, y), (x - 1, y), (x + 1, y), (x + 2, y)], fill=col)


def draw_girl(face: str = "front", eyes: str = "open", mouth: str = "smile",
              arm_l: list | None = None, arm_r: list | None = None,
              hop: int = 0, head_dy: int = 0, sway: int = 0, props=None) -> Image.Image:
    img = Image.new("RGBA", (GIRL_W, GIRL_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, b = GX, hop  # b: whole-body vertical offset (negative = up)
    fx = {"front": 0, "right": 2, "left": -2}[face]
    hx, hy = cx + fx, head_dy + b

    # Long hair behind the body (wavy edges)
    back = [(cx - 12, 12 + hy), (cx - 14, 26 + hy), (cx - 15 + sway, 38 + hy), (cx - 14, 46 + hy),
            (cx - 15 + sway, 52 + hy), (cx - 10, 54 + hy), (cx + 10, 54 + hy), (cx + 15 + sway, 52 + hy),
            (cx + 14, 46 + hy), (cx + 15 + sway, 38 + hy), (cx + 14, 26 + hy), (cx + 12, 12 + hy)]
    d.polygon(back, fill=HAIR)

    # Shoes and wide-leg jeans
    if hop:
        d.rectangle((cx - 11, 86 + b, cx - 2, 90 + b), fill=SHOE)
        d.rectangle((cx + 2, 86 + b, cx + 11, 90 + b), fill=SHOE)
    else:
        d.rectangle((cx - 12, 87, cx - 2, 90), fill=SHOE)
        d.rectangle((cx + 2, 87, cx + 12, 90), fill=SHOE)
        d.line((cx - 12, 91, cx - 2, 91), fill=SOLE)
        d.line((cx + 2, 91, cx + 12, 91), fill=SOLE)
    d.polygon([(cx - 11, 56 + b), (cx, 56 + b), (cx - 1, 87 + b), (cx - 13, 87 + b)], fill=JEANS)
    d.polygon([(cx, 56 + b), (cx + 11, 56 + b), (cx + 13, 87 + b), (cx + 1, 87 + b)], fill=JEANS)
    d.line((cx, 58 + b, cx, 87 + b), fill=JEANS_SH)
    d.line((cx - 9, 62 + b, cx - 10, 85 + b), fill=JEANS_HI)
    d.line((cx + 9, 62 + b, cx + 10, 85 + b), fill=JEANS_HI)
    d.rectangle((cx - 13, 85 + b, cx - 1, 87 + b), fill=JEANS_SH)
    d.rectangle((cx + 1, 85 + b, cx + 13, 87 + b), fill=JEANS_SH)

    # White polka-dot shirt peeking under the cropped sweater
    d.polygon([(cx - 11, 53 + b), (cx + 11, 53 + b), (cx + 12, 59 + b), (cx + 4, 60 + b),
               (cx, 58 + b), (cx - 5, 60 + b), (cx - 12, 59 + b)], fill=SHIRT)
    for px in range(cx - 10, cx + 11, 3):
        d.point((px, 57 + b + (px % 2)), fill=DOT)

    # Oversized cable-knit sweater
    d.rounded_rectangle((cx - 13, 30 + b, cx + 13, 55 + b), radius=4, fill=SWEATER)
    for kx in (cx - 7, cx, cx + 7):
        for ky in range(33 + b, 51 + b, 2):
            off = 1 if (ky // 2) % 2 else -1
            d.point((kx + off, ky), fill=SWEATER_SH)
            d.point((kx - off, ky + 1), fill=SWEATER_HI)
    d.rectangle((cx - 13, 51 + b, cx + 13, 55 + b), fill=SWEATER_SH)
    for rx in range(cx - 12, cx + 13, 2):
        d.line((rx, 52 + b, rx, 54 + b), fill=SWEATER)
    d.ellipse((cx - 5, 28 + hy, cx + 5, 34 + hy), fill=SWEATER_SH)

    # Neck + face
    d.rectangle((cx - 2, 27 + hy, cx + 2, 31 + hy), fill=SKIN_SH)
    d.rounded_rectangle((hx - 8, 9 + hy, hx + 8, 28 + hy), radius=6, fill=SKIN)
    # Hair cap with middle part and side curtains
    d.chord((hx - 10, 3 + hy, hx + 10, 22 + hy), start=180, end=360, fill=HAIR)
    d.rectangle((hx - 10, 11 + hy, hx - 7, 24 + hy), fill=HAIR)
    d.rectangle((hx + 7, 11 + hy, hx + 10, 24 + hy), fill=HAIR)
    d.polygon([(hx - 1, 5 + hy), (hx - 8, 14 + hy), (hx - 6, 11 + hy)], fill=HAIR)
    d.polygon([(hx + 1, 5 + hy), (hx + 8, 14 + hy), (hx + 6, 11 + hy)], fill=HAIR)
    d.line((hx - 6, 6 + hy, hx - 3, 5 + hy), fill=HAIR_HI)
    # Face features
    ex = hx + fx
    if eyes == "open":
        d.rectangle((ex - 5, 17 + hy, ex - 4, 19 + hy), fill=EYE)
        d.rectangle((ex + 3, 17 + hy, ex + 4, 19 + hy), fill=EYE)
        d.point((ex - 5, 17 + hy), fill="#ffffff")
        d.point((ex + 3, 17 + hy), fill="#ffffff")
    elif eyes == "up":
        d.rectangle((ex - 5, 16 + hy, ex - 4, 17 + hy), fill=EYE)
        d.rectangle((ex + 3, 16 + hy, ex + 4, 17 + hy), fill=EYE)
    elif eyes == "down":
        d.line((ex - 6, 19 + hy, ex - 4, 19 + hy), fill=EYE)
        d.line((ex + 3, 19 + hy, ex + 5, 19 + hy), fill=EYE)
    elif eyes == "happy":
        d.point([(ex - 6, 19 + hy), (ex - 5, 18 + hy), (ex - 4, 19 + hy)], fill=EYE)
        d.point([(ex + 3, 19 + hy), (ex + 4, 18 + hy), (ex + 5, 19 + hy)], fill=EYE)
    else:  # blink
        d.line((ex - 6, 19 + hy, ex - 4, 19 + hy), fill=EYE)
        d.line((ex + 3, 19 + hy, ex + 5, 19 + hy), fill=EYE)
    # Bayonetta-style glasses: thin dark cat-eye frames with upswept outer tips
    gy = 15 + hy
    d.rectangle((ex - 8, gy, ex - 2, gy + 5), outline=GLASSES)
    d.rectangle((ex + 1, gy, ex + 7, gy + 5), outline=GLASSES)
    d.line((ex - 2, gy + 1, ex + 1, gy + 1), fill=GLASSES)
    d.point([(ex - 9, gy - 1), (ex - 10, gy - 2), (ex + 8, gy - 1), (ex + 9, gy - 2)], fill=GLASSES)
    d.point([(ex - 7, gy + 1), (ex + 2, gy + 1)], fill=LENS_GLINT)
    d.rectangle((ex - 7, 21 + hy, ex - 6, 22 + hy), fill=BLUSH)
    d.rectangle((ex + 5, 21 + hy, ex + 6, 22 + hy), fill=BLUSH)
    if mouth == "o":
        d.rectangle((ex - 1, 23 + hy, ex, 25 + hy), fill=MOUTH)
    elif mouth == "open":
        d.rectangle((ex - 2, 23 + hy, ex + 1, 24 + hy), fill=MOUTH)
        d.line((ex - 1, 25 + hy, ex, 25 + hy), fill=MOUTH)
    elif mouth == "sip":
        pass
    else:
        d.line((ex - 2, 24 + hy, ex + 1, 24 + hy), fill=MOUTH)
        d.point((ex - 3, 23 + hy), fill=MOUTH)
        d.point((ex + 2, 23 + hy), fill=MOUTH)

    # Wavy front strands falling over the shoulders
    for side in (-1, 1):
        x0 = hx + side * 9
        pts = [(x0, 20 + hy), (x0 + side * 2, 28 + hy), (x0 + side * 1 + sway, 36 + hy),
               (x0 + side * 3, 43 + hy), (x0 + side * 2 + sway, 49 + hy)]
        d.line(pts, fill=HAIR, width=4, joint="curve")
        d.line(pts[1:4], fill=HAIR_HI, width=1)

    props = props or []
    for p in props:
        if p[0] == "behind":
            p[1](d)
    _arm(d, arm_l or [SL, (cx - 14, 45), (cx - 12, 53)], b)
    _arm(d, arm_r or [SR, (cx + 14, 45), (cx + 12, 53)], b)
    for p in props:
        if p[0] != "behind":
            p[1](d)
    return img


def girl_frames() -> list[Image.Image]:
    cx = GX
    rest_l = [SL, (cx - 14, 45), (cx - 12, 53)]
    rest_r = [SR, (cx + 14, 45), (cx + 12, 53)]
    frames: list[Image.Image] = []

    # 0 cat: petting the cat, hearts float up
    for f in range(4):
        hy = [31, 33, 35, 33][f]
        frames.append(draw_girl("right", "happy" if f in (1, 2) else "open", "smile", rest_l,
                                [SR, (cx + 21, 38), (cx + 29, hy)], sway=f % 2,
                                props=[("front", lambda d, f=f: _heart(d, 51, 20 - f * 3))]))
    # 1 window: hand on the sill, looking outside
    for f in range(4):
        frames.append(draw_girl("left", "blink" if f == 3 else "open", "smile",
                                [SL, (cx - 19, 34), (cx - 26, 32)], rest_r, head_dy=f % 2, sway=-(f % 2)))
    # 2 dog: playing ball (hold, hold, throw, wait)
    def ball(x, y):
        return ("front", lambda d: (d.ellipse((x - 3, y - 3, x + 3, y + 3), fill="#e63946"),
                                   d.line((x - 2, y, x + 2, y), fill="#fff3e0")))
    for f, (arm, pr, mo) in enumerate([
        ([SR, (cx + 15, 26), (cx + 17, 18)], [ball(cx + 17, 13)], "open"),
        ([SR, (cx + 15, 25), (cx + 18, 17)], [ball(cx + 18, 12)], "open"),
        ([SR, (cx + 19, 32), (cx + 27, 29)], [ball(cx + 33, 22)], "o"),
        ([SR, (cx + 18, 36), (cx + 25, 34)], [], "smile"),
    ]):
        frames.append(draw_girl("right", "open", mo, rest_l, arm, props=pr))
    # 3 window: waving at someone outside
    for f in range(4):
        hxw = [cx - 17, cx - 13, cx - 17, cx - 13][f]
        frames.append(draw_girl("left", "happy", "open", [SL, (cx - 17, 27), (hxw, 18)], rest_r, sway=-(f % 2)))
    # 4 leopard gecko: offering a mealworm, which it licks
    def worm(x, y, f):
        def _w(d):
            pts = [(x + k, y + (1 if (k + f) % 4 < 2 else 0)) for k in range(0, 7)]
            d.line(pts, fill="#d9a35a", width=2)
            for k in (1, 3, 5):
                d.point((x + k, y + 1), fill="#9c6a2c")
        return ("front", _w)
    for f in range(4):
        hyy = [33, 32, 33, 34][f]
        frames.append(draw_girl("right", "down", "smile", rest_l, [SR, (cx + 15, 41), (cx + 17, hyy)],
                                head_dy=2, props=[worm(cx + 19, hyy - 1, f)]))
    # 5 stretch / yawn
    for f in range(4):
        up = [0, -2, -3, -1][f]
        frames.append(draw_girl("front", "blink" if f in (1, 2) else "open", "o" if f in (1, 2) else "smile",
                                [SL, (cx - 13, 24 + up), (cx - 7, 13 + up)],
                                [SR, (cx + 13, 24 + up), (cx + 7, 13 + up)], head_dy=1 if f in (1, 2) else 0))
    # 6 rainbow boa: gently stroking its head, sparkles of its iridescent scales
    for f in range(4):
        hyb = [25, 26, 27, 26][f]
        frames.append(draw_girl("right", "happy" if f % 2 else "open", "smile", rest_l,
                                [SR, (cx + 16, 34), (cx + 21, hyb)], sway=f % 2,
                                props=[("front", lambda d, f=f: _sparkle(d, cx + 24 + f, 10 + (f % 2) * 2, ["#6fd0ff", "#b98cff", "#7dffb0", "#ffe36f"][f]))]))
    # 7 reading a book
    def book(flip):
        def _b(d):
            d.rectangle((cx - 10, 37, cx + 10, 49), fill="#a33b3b")
            d.rectangle((cx - 9, 38, cx - 1, 48), fill="#fbf6e6")
            d.rectangle((cx + 1, 38, cx + 9, 48), fill="#fbf6e6")
            for ly in (40, 42, 44, 46):
                d.line((cx - 8, ly, cx - 3, ly), fill="#b9b2a0")
                d.line((cx + 2, ly, cx + 7, ly), fill="#b9b2a0")
            if flip:
                d.polygon([(cx, 37), (cx + 6, 35), (cx + 6, 46), (cx, 48)], fill="#ffffff")
        return ("behind", _b)
    for f in range(4):
        frames.append(draw_girl("front", "down", "smile", [SL, (cx - 14, 46), (cx - 9, 45)],
                                [SR, (cx + 14, 46), (cx + 9, 45)], head_dy=1, props=[book(f == 2)]))
    # 8 eagle: amazed, pointing up at the eagle
    for f in range(4):
        tip = [(cx + 21, 17), (cx + 22, 15), (cx + 21, 17), (cx + 22, 15)][f]
        frames.append(draw_girl("right", "up", "o", rest_l, [SR, (cx + 16, 27), tip],
                                props=[("front", lambda d, f=f: _sparkle(d, cx + 26 + f, 6 + (f % 2) * 3))]))
    # 9 window: pointing at the sky outside
    for f in range(4):
        frames.append(draw_girl("left", "up", "o" if f % 2 else "smile",
                                [SL, (cx - 18, 27), (cx - 25, 19 - (f % 2))], rest_r))
    # 10 capybara: stroking its cheek
    for f in range(4):
        hyc = [22, 24, 26, 24][f]
        frames.append(draw_girl("right", "happy", "smile", rest_l, [SR, (cx + 17, 32), (cx + 22, hyc)],
                                props=[("front", lambda d, f=f: _heart(d, cx + 20, 10 - f * 2, "#ffb4c8"))]))
    # 11 coffee at the window, steam curling
    def mug(f):
        def _m(d):
            mx, my = cx - 12, 30
            d.rectangle((mx - 3, my, mx + 3, my + 6), fill="#f4f1ea")
            d.rectangle((mx - 3, my, mx + 3, my + 1), fill="#6b3f22")
            d.point([(mx + 4, my + 2), (mx + 5, my + 3), (mx + 4, my + 4)], fill="#f4f1ea")
            for k in range(3):
                sx = mx - 1 + ((k + f) % 2) * 2
                d.point((sx, my - 3 - k * 2), fill="#d9e2ec")
        return ("front", _m)
    for f in range(4):
        frames.append(draw_girl("left", "happy" if f < 2 else "open", "smile",
                                [SL, (cx - 16, 42), (cx - 12, 37)], rest_r, props=[mug(f)], sway=-(f % 2)))
    return frames


def build_girl_frames() -> None:
    out_dir = ROOT / "animations" / "girl"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.png"):
        old.unlink()
    for i, img in enumerate(girl_frames()):
        img.save(out_dir / f"{i:03d}.png")


def build_weather_frames() -> None:
    """Rain (4 animated frames) and overcast (1 picture) drawn over the window sky.

    Both are RGBA overlays of the 68x58 glass, shown only while the Open-Meteo
    weather code of the device location says rain/drizzle/storm or overcast/fog.
    """
    w, h = 68, 58
    rain_dir = ROOT / "animations" / "rain"
    rain_dir.mkdir(parents=True, exist_ok=True)
    for f in range(4):
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Grey storm-cloud veil, heavier at the top
        for y in range(h):
            a = int(235 - y * 1.6)
            d.line((0, y, w - 1, y), fill=(64, 72, 88, max(140, a)))
        # Solid storm clouds over the top of the glass hide the sun and the moon
        d.rectangle((0, 0, w - 1, 14), fill=(82, 90, 106, 255))
        for cx_, cy_ in ((6, 12), (24, 16), (42, 13), (60, 17)):
            d.ellipse((cx_ - 11, cy_ - 7, cx_ + 11, cy_ + 8), fill=(82, 90, 106, 255))
            d.ellipse((cx_ - 7, cy_ - 9, cx_ + 7, cy_ + 2), fill=(98, 106, 122, 255))
        # Slanted rain streaks, moving down a quarter cycle per frame
        for k in range(16):
            x0 = (k * 9 + 3) % (w + 10) - 6
            y0 = ((k * 13) % 48 + f * 12) % (h + 8) - 4
            d.line((x0, y0, x0 - 2, y0 + 5), fill=(186, 214, 255, 210))
        # Drops on the glass that slide a little
        for gx, gy in ((12, 30), (40, 22), (55, 40), (24, 46)):
            yy = gy + (f + gx) % 4
            d.rectangle((gx, yy, gx + 1, yy + 1), fill=(220, 236, 255, 200))
            d.point((gx, yy - 1), fill=(220, 236, 255, 120))
        img.save(rain_dir / f"{f:03d}.png")

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for y in range(h):
        d.line((0, y, w - 1, y), fill=(150, 160, 176, max(90, int(200 - y * 1.8))))
    d.rectangle((0, 0, w - 1, 10), fill=(178, 186, 200, 255))
    for cx_, cy_ in ((4, 10), (22, 14), (40, 10), (58, 15), (14, 24), (48, 25)):
        d.ellipse((cx_ - 12, cy_ - 7, cx_ + 12, cy_ + 7), fill=(178, 186, 200, 255))
        d.ellipse((cx_ - 7, cy_ - 9, cx_ + 7, cy_ + 1), fill=(204, 210, 222, 255))
    (ROOT / "images").mkdir(parents=True, exist_ok=True)
    img.save(ROOT / "images" / "overcast.png")


def build_manifest() -> None:
    manifest = {
        "spec": 2,
        "theme": {
            "id": "pixel-room-plus",
            "name": "Pixel Room Girl & Animals",
            "author": "Antigravity",
            "version": "1.3.0",
        },
        "display": {
            "width": 240,
            "height": 240,
            "background": "#152238",
        },
        # Weather at the device location (set under Clock & night mode). Plain HTTP
        # like the firmware's own Open-Meteo wind fetch: no TLS heap peak on the
        # ESP8266. Nothing is sent until the user ticks "Send the device location".
        "data": [
            {
                "id": "wx",
                "url": "http://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=weather_code,precipitation",
                "interval": 600,
                "location": True,
                "fields": [
                    {"id": "code", "path": "current.weather_code"},
                    {"id": "rain", "path": "current.precipitation", "decimals": 1},
                ],
            }
        ],
        "layers": [
            {
                "id": "window_sky",
                "type": "animation",
                "x": 26,
                "y": 116,
                "width": 68,
                "height": 58,
                "source": "animations/window",
                "frames": 6,
                "fps": 1,
                "loop": True,
                "bind": {
                    "frame": {
                        "source": "time.hour",
                        "stops": [
                            {"at": 0, "frame": 0},
                            {"at": 5, "frame": 1},
                            {"at": 7, "frame": 2},
                            {"at": 12, "frame": 3},
                            {"at": 17, "frame": 4},
                            {"at": 19, "frame": 5},
                        ],
                    }
                },
            },
            {
                "id": "overcast",
                "type": "image",
                "x": 26,
                "y": 116,
                "source": "images/overcast.png",
                # WMO codes: 3 overcast, 45/48 fog
                "show": [{"source": "wx.code", "in": [[3, 3], [45, 48]]}],
            },
            {
                "id": "rain",
                "type": "animation",
                "x": 26,
                "y": 116,
                "width": 68,
                "height": 58,
                "source": "animations/rain",
                "frames": 4,
                "fps": 6,
                "loop": True,
                # WMO codes: 51-67 drizzle/rain, 80-82 showers, 95-99 thunderstorm
                "show": [{"source": "wx.code", "in": [[51, 67], [80, 82], [95, 99]]}],
            },
            {
                "id": "room",
                "type": "image",
                "x": 0,
                "y": 0,
                "source": "images/room.png",
            },
            {
                "id": "lamp",
                "type": "animation",
                "x": 202,
                "y": 152,
                "width": 30,
                "height": 40,
                "source": "animations/lamp",
                "frames": 2,
                "fps": 1,
                "loop": True,
                "bind": {
                    "frame": {
                        "source": "time.hour",
                        "stops": [
                            {"at": 0, "frame": 0},
                            {"at": 7, "frame": 1},
                            {"at": 18, "frame": 0},
                        ],
                    }
                },
            },
            {
                "id": "clock",
                "type": "text",
                "x": 120,
                "y": 44,
                "anchor": "center",
                "value": "{HH}:{MM}",
                "size": 40,
                "color": "#fff0c2",
                "bind": {
                    "color": {
                        "source": "time.hour",
                        "stops": [
                            {"at": 0, "value": "#ffe8a3"},
                            {"at": 7, "value": "#ffffff"},
                            {"at": 17, "value": "#ffd9a0"},
                            {"at": 19, "value": "#ffe8a3"},
                        ],
                    }
                },
            },
            {
                "id": "date",
                "type": "text",
                "x": 120,
                "y": 82,
                "anchor": "center",
                "value": "{WD} {DD} {MON}",
                "size": 16,
                "color": "#a8c5de",
            },
            {
                "id": "pets",
                "type": "animation",
                "x": 142,
                "y": 136,
                "width": 64,
                "height": 56,
                "source": "animations/pets",
                "frames": 24,
                "fps": 6,
                "loop": True,
                "bind": {
                    "frame": {
                        "source": "time.second",
                        "group": 4,
                        "stops": [
                            {"at": 0, "frame": 0},
                            {"at": 10, "frame": 1},
                            {"at": 20, "frame": 2},
                            {"at": 30, "frame": 3},
                            {"at": 40, "frame": 4},
                            {"at": 50, "frame": 5},
                        ],
                    }
                },
            },
            {
                "id": "girl",
                "type": "animation",
                "x": 100,
                "y": 146,
                "width": GIRL_W,
                "height": GIRL_H,
                "source": "animations/girl",
                "frames": 48,
                "fps": 3,
                "loop": True,
                "bind": {
                    "frame": {
                        "source": "time.second",
                        "group": 4,
                        "stops": [{"at": s, "frame": s // 5} for s in range(0, 60, 5)],
                    }
                },
            },
        ],
    }
    (ROOT / "theme.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    build_window_frames()
    build_room_overlay()
    build_lamp_frames()
    build_pet_frames()
    build_girl_frames()
    build_weather_frames()
    build_manifest()
    print(f"Generated {ROOT}")


if __name__ == "__main__":
    main()
