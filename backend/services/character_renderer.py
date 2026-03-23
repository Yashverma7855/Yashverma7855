"""
Anime-style Character Renderer — Cat & Raccoon
Draws chibi anime characters with expressive eyes, cell-shading outlines,
and dynamic emotion effects.
"""
import math
from PIL import ImageDraw, ImageFont


# ═══════════════════════════════════════════════════════════════
#  OUTLINE HELPER — draw shape with thick black border
# ═══════════════════════════════════════════════════════════════

def _outlined_ellipse(draw, bbox, fill, outline_color=(0, 0, 0, 255), outline_width=3):
    """Draw an ellipse with a thick outline."""
    x0, y0, x1, y1 = bbox
    for w in range(outline_width, 0, -1):
        draw.ellipse([x0 - w, y0 - w, x1 + w, y1 + w], fill=outline_color)
    draw.ellipse(bbox, fill=fill)


def _outlined_rounded_rect(draw, bbox, fill, radius=10, outline_color=(0, 0, 0, 255), outline_width=3):
    """Draw a rounded rectangle with a thick outline."""
    x0, y0, x1, y1 = bbox
    for w in range(outline_width, 0, -1):
        draw.rounded_rectangle([x0 - w, y0 - w, x1 + w, y1 + w], radius=radius + w, fill=outline_color)
    draw.rounded_rectangle(bbox, radius=radius, fill=fill)


# ═══════════════════════════════════════════════════════════════
#  ANIME EYES — the signature look
# ═══════════════════════════════════════════════════════════════

def _draw_anime_eye(draw, cx, cy, size, iris_color, blink=False, emotion="normal", is_left=True):
    """Draw a large expressive anime eye."""
    s = size
    if blink:
        # Closed eye — curved line
        y_offset = int(s * 0.1)
        draw.arc([cx - s, cy - s // 3 + y_offset, cx + s, cy + s // 3 + y_offset],
                 start=0, end=180, fill=(0, 0, 0, 255), width=3)
        return

    # Eye white (slightly oval, taller than wide)
    ew = int(s * 0.85)
    eh = int(s * 1.1)

    # Outer black outline
    draw.ellipse([cx - ew - 3, cy - eh - 3, cx + ew + 3, cy + eh + 3], fill=(0, 0, 0, 255))
    # White of eye
    draw.ellipse([cx - ew, cy - eh, cx + ew, cy + eh], fill=(255, 255, 255, 255))

    # Iris (large, colored)
    ir = int(s * 0.7)
    # Shift iris slightly based on emotion
    ix_off = -2 if is_left else 2
    iy_off = 2 if emotion == "surprise" else 0

    # Iris gradient effect — darker outer ring
    draw.ellipse([cx + ix_off - ir - 2, cy + iy_off - ir - 2,
                  cx + ix_off + ir + 2, cy + iy_off + ir + 2],
                 fill=(iris_color[0] // 2, iris_color[1] // 2, iris_color[2] // 2, 255))
    draw.ellipse([cx + ix_off - ir, cy + iy_off - ir,
                  cx + ix_off + ir, cy + iy_off + ir], fill=iris_color)

    # Pupil (dark center)
    pr = int(s * 0.3)
    draw.ellipse([cx + ix_off - pr, cy + iy_off - pr,
                  cx + ix_off + pr, cy + iy_off + pr],
                 fill=(10, 10, 20, 255))

    # ★ Signature anime highlight — large white circle (top-left of iris)
    hr = int(s * 0.25)
    hx = cx + ix_off - int(s * 0.2)
    hy = cy + iy_off - int(s * 0.25)
    draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=(255, 255, 255, 255))

    # ★ Small secondary highlight (bottom-right)
    sr = int(s * 0.12)
    sx = cx + ix_off + int(s * 0.25)
    sy = cy + iy_off + int(s * 0.2)
    draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(255, 255, 255, 230))

    # Upper eyelid shadow
    draw.arc([cx - ew, cy - eh, cx + ew, cy + eh],
             start=180, end=360, fill=(0, 0, 0, 180), width=4)

    # Eyebrow based on emotion
    brow_y = cy - eh - 8
    if emotion == "surprise":
        # Raised eyebrow
        draw.arc([cx - int(s * 0.6), brow_y - 12, cx + int(s * 0.6), brow_y + 8],
                 start=180, end=360, fill=(0, 0, 0, 220), width=4)
    elif emotion == "happy":
        draw.arc([cx - int(s * 0.5), brow_y - 4, cx + int(s * 0.5), brow_y + 6],
                 start=200, end=340, fill=(0, 0, 0, 220), width=3)
    else:
        # Normal slight angle
        x_start = cx - int(s * 0.55) if is_left else cx - int(s * 0.35)
        x_end = cx + int(s * 0.35) if is_left else cx + int(s * 0.55)
        draw.line([x_start, brow_y, x_end, brow_y - 3], fill=(0, 0, 0, 200), width=3)


# ═══════════════════════════════════════════════════════════════
#  CAT CHARACTER — Anime chibi style
# ═══════════════════════════════════════════════════════════════

def draw_cat(draw, cx, cy, scale=1.0, talking=False, blink=False, emotion="normal"):
    """Draw anime-style chibi cat character."""
    s = scale

    # ── Body (small, below head) ──
    body_y = cy + int(55 * s)
    bw = int(50 * s)
    bh = int(45 * s)
    # Body outline
    _outlined_ellipse(draw, [cx - bw, body_y - bh // 2, cx + bw, body_y + bh],
                      fill=(255, 175, 80, 255), outline_width=3)

    # Body shading (darker on left side)
    shade_w = int(25 * s)
    draw.ellipse([cx - bw + 5, body_y - bh // 2 + 5, cx - bw + shade_w + 10, body_y + bh - 5],
                 fill=(235, 155, 60, 120))

    # ── Belly patch ──
    belly_r = int(22 * s)
    draw.ellipse([cx - belly_r, body_y - 5, cx + belly_r, body_y + belly_r + 10],
                 fill=(255, 235, 200, 200))

    # ── Tail (curved) ──
    tail_x = cx + int(48 * s)
    tail_y = body_y + int(10 * s)
    # Tail base
    draw.ellipse([tail_x - 8, tail_y - 6, tail_x + 8, tail_y + 6], fill=(0, 0, 0, 255))
    # Tail curve using multiple circles
    for i in range(8):
        t = i / 7.0
        tx = tail_x + int(t * 35 * s)
        ty = tail_y - int(math.sin(t * math.pi) * 40 * s)
        tr = int((5 - t * 2) * s)
        _outlined_ellipse(draw, [tx - tr, ty - tr, tx + tr, ty + tr],
                          fill=(255, 175, 80, 255), outline_width=2)
    # Tail tip (orange tip)
    tx_end = tail_x + int(35 * s)
    ty_end = tail_y - int(5 * s)
    draw.ellipse([tx_end - int(4 * s), ty_end - int(4 * s),
                  tx_end + int(4 * s), ty_end + int(4 * s)],
                 fill=(255, 200, 120, 255))

    # ── Paws ──
    paw_y = body_y + bh - int(8 * s)
    for px_off in [-int(25 * s), int(25 * s)]:
        px = cx + px_off
        pr = int(12 * s)
        _outlined_ellipse(draw, [px - pr, paw_y - int(5 * s), px + pr, paw_y + int(8 * s)],
                          fill=(255, 235, 200, 255), outline_width=2)
        # Paw pads (small circles)
        for pad_off in [-int(5 * s), int(5 * s)]:
            draw.ellipse([px + pad_off - 3, paw_y - 2, px + pad_off + 3, paw_y + 4],
                         fill=(255, 160, 140, 200))

    # ── Head (large, chibi proportions) ──
    hr = int(55 * s)  # Head radius
    # Head outline
    _outlined_ellipse(draw, [cx - hr, cy - hr, cx + hr, cy + hr],
                      fill=(255, 185, 90, 255), outline_width=4)

    # Head shading
    draw.ellipse([cx - hr + 8, cy - hr + 8, cx - hr + int(40 * s), cy + int(20 * s)],
                 fill=(245, 170, 70, 100))

    # ── Ears (pointed, anime-style) ──
    ear_h = int(40 * s)
    ear_w = int(22 * s)
    for side in [-1, 1]:
        ear_cx = cx + side * int(38 * s)
        ear_top = cy - hr - ear_h + int(8 * s)
        # Outer ear (black outline)
        ear_pts = [
            (ear_cx - ear_w, cy - hr + int(15 * s)),
            (ear_cx, ear_top),
            (ear_cx + ear_w, cy - hr + int(15 * s)),
        ]
        draw.polygon(ear_pts, fill=(0, 0, 0, 255))
        # Inner ear (orange)
        inner_pts = [
            (ear_cx - ear_w + 5, cy - hr + int(18 * s)),
            (ear_cx, ear_top + 6),
            (ear_cx + ear_w - 5, cy - hr + int(18 * s)),
        ]
        draw.polygon(inner_pts, fill=(255, 185, 90, 255))
        # Inner pink
        pink_pts = [
            (ear_cx - ear_w + 10, cy - hr + int(22 * s)),
            (ear_cx, ear_top + 14),
            (ear_cx + ear_w - 10, cy - hr + int(22 * s)),
        ]
        draw.polygon(pink_pts, fill=(255, 170, 160, 200))

    # ── Forehead marking (tabby M) ──
    # Small darker stripes
    for i in range(3):
        sx = cx - int(15 * s) + i * int(15 * s)
        sy = cy - int(35 * s)
        draw.line([sx, sy, sx + int(5 * s), sy - int(8 * s)], fill=(220, 150, 50, 150), width=2)

    # ── Eyes ──
    eye_y = cy - int(8 * s)
    eye_gap = int(22 * s)
    eye_size = int(16 * s)
    iris_color = (80, 200, 120, 255)  # Emerald green

    _draw_anime_eye(draw, cx - eye_gap, eye_y, eye_size, iris_color,
                    blink=blink, emotion=emotion, is_left=True)
    _draw_anime_eye(draw, cx + eye_gap, eye_y, eye_size, iris_color,
                    blink=blink, emotion=emotion, is_left=False)

    # ── Nose (small pink triangle) ──
    nose_y = cy + int(12 * s)
    ns = int(5 * s)
    draw.polygon([(cx, nose_y - ns), (cx - ns, nose_y + ns // 2), (cx + ns, nose_y + ns // 2)],
                 fill=(255, 130, 130, 255))
    draw.polygon([(cx, nose_y - ns), (cx - ns, nose_y + ns // 2), (cx + ns, nose_y + ns // 2)],
                 outline=(0, 0, 0, 200), width=1)

    # ── Mouth ──
    mouth_y = nose_y + int(6 * s)
    if talking:
        # Open mouth (anime-style oval)
        mw = int(12 * s)
        mh = int(8 * s)
        _outlined_ellipse(draw, [cx - mw, mouth_y - mh // 2, cx + mw, mouth_y + mh],
                          fill=(180, 60, 60, 255), outline_width=2)
        # Tongue
        draw.ellipse([cx - int(6 * s), mouth_y + 2, cx + int(6 * s), mouth_y + mh],
                     fill=(255, 130, 130, 220))
    else:
        # Closed smile (W shape — cat mouth)
        draw.arc([cx - int(10 * s), mouth_y - int(5 * s), cx, mouth_y + int(5 * s)],
                 start=0, end=180, fill=(0, 0, 0, 200), width=2)
        draw.arc([cx, mouth_y - int(5 * s), cx + int(10 * s), mouth_y + int(5 * s)],
                 start=0, end=180, fill=(0, 0, 0, 200), width=2)

    # ── Whiskers ──
    whisker_y = nose_y + int(4 * s)
    whisker_len = int(30 * s)
    for side in [-1, 1]:
        for i, angle in enumerate([-12, 0, 12]):
            wx = cx + side * int(25 * s)
            wy = whisker_y + angle * int(0.3 * s)
            wx_end = wx + side * whisker_len
            wy_end = wy + angle * int(0.5 * s)
            draw.line([wx, wy, wx_end, wy_end], fill=(0, 0, 0, 150), width=2)

    # ── Blush marks (anime-style) ──
    if emotion in ["happy", "surprise"]:
        for side in [-1, 1]:
            bx = cx + side * int(35 * s)
            by = cy + int(15 * s)
            # Three small ellipses for blush
            for j in range(-1, 2):
                draw.ellipse([bx + j * int(6 * s) - int(4 * s), by - int(3 * s),
                              bx + j * int(6 * s) + int(4 * s), by + int(3 * s)],
                             fill=(255, 140, 140, 100))


# ═══════════════════════════════════════════════════════════════
#  RACCOON CHARACTER — Anime chibi style
# ═══════════════════════════════════════════════════════════════

def draw_raccoon(draw, cx, cy, scale=1.0, talking=False, blink=False, emotion="normal"):
    """Draw anime-style chibi raccoon character."""
    s = scale

    # ── Tail (behind body, striped) ──
    tail_x = cx - int(45 * s)
    tail_y = cy + int(65 * s)
    for i in range(10):
        t = i / 9.0
        tx = tail_x - int(t * 40 * s)
        ty = tail_y - int(math.sin(t * math.pi * 1.2) * 45 * s)
        tr = int((7 - t * 3) * s)
        stripe_color = (80, 80, 90, 255) if i % 2 == 0 else (180, 175, 170, 255)
        _outlined_ellipse(draw, [tx - tr, ty - tr, tx + tr, ty + tr],
                          fill=stripe_color, outline_width=2)

    # ── Body ──
    body_y = cy + int(55 * s)
    bw = int(48 * s)
    bh = int(42 * s)
    _outlined_ellipse(draw, [cx - bw, body_y - bh // 2, cx + bw, body_y + bh],
                      fill=(175, 170, 165, 255), outline_width=3)

    # Body shading
    draw.ellipse([cx + int(10 * s), body_y - bh // 2 + 5, cx + bw - 5, body_y + bh - 5],
                 fill=(155, 150, 145, 100))

    # Belly patch
    belly_r = int(20 * s)
    draw.ellipse([cx - belly_r, body_y - 3, cx + belly_r, body_y + belly_r + 8],
                 fill=(220, 218, 215, 200))

    # ── Paws ──
    paw_y = body_y + bh - int(8 * s)
    for px_off in [-int(22 * s), int(22 * s)]:
        px = cx + px_off
        pr = int(11 * s)
        _outlined_ellipse(draw, [px - pr, paw_y - int(4 * s), px + pr, paw_y + int(8 * s)],
                          fill=(90, 85, 80, 255), outline_width=2)

    # ── Head (large) ──
    hr = int(52 * s)
    _outlined_ellipse(draw, [cx - hr, cy - hr, cx + hr, cy + hr],
                      fill=(180, 178, 175, 255), outline_width=4)

    # Head shading
    draw.ellipse([cx + int(10 * s), cy - hr + 8, cx + hr - 5, cy + int(25 * s)],
                 fill=(165, 162, 158, 100))

    # ── Face patch (lighter fur around mouth/nose) ──
    fp_w = int(35 * s)
    fp_h = int(28 * s)
    draw.ellipse([cx - fp_w, cy - int(5 * s), cx + fp_w, cy + fp_h + int(15 * s)],
                 fill=(220, 218, 215, 255))

    # ── Ears (rounded) ──
    ear_r = int(20 * s)
    for side in [-1, 1]:
        ear_cx = cx + side * int(38 * s)
        ear_cy = cy - hr + int(12 * s)
        # Outer ear
        _outlined_ellipse(draw, [ear_cx - ear_r, ear_cy - ear_r, ear_cx + ear_r, ear_cy + ear_r],
                          fill=(140, 135, 130, 255), outline_width=3)
        # Inner ear
        ir = int(12 * s)
        draw.ellipse([ear_cx - ir, ear_cy - ir, ear_cx + ir, ear_cy + ir],
                     fill=(200, 195, 190, 255))

    # ── Raccoon mask (dark patches around eyes) ── THE signature feature
    mask_w = int(46 * s)
    mask_h = int(20 * s)
    mask_y = cy - int(12 * s)
    # Left mask patch
    draw.ellipse([cx - mask_w, mask_y - mask_h, cx - int(5 * s), mask_y + mask_h],
                 fill=(55, 50, 50, 220))
    # Right mask patch
    draw.ellipse([cx + int(5 * s), mask_y - mask_h, cx + mask_w, mask_y + mask_h],
                 fill=(55, 50, 50, 220))

    # ── Eyes ──
    eye_y = cy - int(8 * s)
    eye_gap = int(22 * s)
    eye_size = int(15 * s)
    iris_color = (100, 160, 230, 255)  # Blue

    _draw_anime_eye(draw, cx - eye_gap, eye_y, eye_size, iris_color,
                    blink=blink, emotion=emotion, is_left=True)
    _draw_anime_eye(draw, cx + eye_gap, eye_y, eye_size, iris_color,
                    blink=blink, emotion=emotion, is_left=False)

    # ── Nose (small black rounded) ──
    nose_y = cy + int(10 * s)
    nr = int(5 * s)
    _outlined_ellipse(draw, [cx - nr, nose_y - int(3 * s), cx + nr, nose_y + int(3 * s)],
                      fill=(40, 35, 35, 255), outline_width=1)
    # Nose highlight
    draw.ellipse([cx - int(2 * s), nose_y - int(2 * s), cx + int(1 * s), nose_y],
                 fill=(100, 95, 90, 180))

    # ── Mouth ──
    mouth_y = nose_y + int(7 * s)
    if talking:
        mw = int(11 * s)
        mh = int(7 * s)
        _outlined_ellipse(draw, [cx - mw, mouth_y - mh // 2, cx + mw, mouth_y + mh],
                          fill=(160, 60, 60, 255), outline_width=2)
        draw.ellipse([cx - int(5 * s), mouth_y + 2, cx + int(5 * s), mouth_y + mh],
                     fill=(240, 120, 120, 200))
    else:
        # Simple smile
        draw.arc([cx - int(8 * s), mouth_y - int(4 * s), cx + int(8 * s), mouth_y + int(6 * s)],
                 start=0, end=180, fill=(0, 0, 0, 200), width=2)

    # ── Blush marks ──
    if emotion in ["happy", "surprise"]:
        for side in [-1, 1]:
            bx = cx + side * int(32 * s)
            by = cy + int(12 * s)
            for j in range(-1, 2):
                draw.ellipse([bx + j * int(5 * s) - int(3 * s), by - int(3 * s),
                              bx + j * int(5 * s) + int(3 * s), by + int(3 * s)],
                             fill=(255, 140, 140, 100))


# ═══════════════════════════════════════════════════════════════
#  ANIME EFFECTS
# ═══════════════════════════════════════════════════════════════

def draw_speed_lines(draw, cx, cy, radius, count=12, color=(255, 255, 255, 40), width=2):
    """Draw manga-style speed/focus lines radiating from a point."""
    for i in range(count):
        angle = (2 * math.pi * i / count) + 0.1
        inner_r = radius * 0.6
        outer_r = radius * 1.0
        x1 = cx + int(math.cos(angle) * inner_r)
        y1 = cy + int(math.sin(angle) * inner_r)
        x2 = cx + int(math.cos(angle) * outer_r)
        y2 = cy + int(math.sin(angle) * outer_r)
        draw.line([x1, y1, x2, y2], fill=color, width=width)


def draw_sparkle(draw, cx, cy, size, color=(255, 255, 200, 200)):
    """Draw anime sparkle/star effect."""
    s = size
    # Vertical line
    draw.line([cx, cy - s, cx, cy + s], fill=color, width=2)
    # Horizontal line
    draw.line([cx - s, cy, cx + s, cy], fill=color, width=2)
    # Diagonal lines (smaller)
    ds = int(s * 0.6)
    draw.line([cx - ds, cy - ds, cx + ds, cy + ds], fill=(*color[:3], color[3] // 2), width=1)
    draw.line([cx + ds, cy - ds, cx - ds, cy + ds], fill=(*color[:3], color[3] // 2), width=1)
    # Center glow
    gr = max(2, s // 4)
    draw.ellipse([cx - gr, cy - gr, cx + gr, cy + gr], fill=(255, 255, 255, 200))


def draw_emotion_effect(draw, cx, cy, emotion, scale=1.0, t=0):
    """Draw anime emotion indicators near character."""
    s = scale
    if emotion == "surprise":
        # Exclamation marks
        ex = cx + int(45 * s)
        ey = cy - int(65 * s)
        draw.text((ex, ey), "!", fill=(255, 70, 70, 220),
                  font=None)
        draw.text((ex + int(12 * s), ey - int(5 * s)), "!", fill=(255, 100, 70, 180),
                  font=None)
        # Shock lines
        for i in range(3):
            angle = -0.5 + i * 0.3
            lx = cx + int(math.cos(angle) * 60 * s)
            ly = cy - int(60 * s) + int(math.sin(angle) * 15 * s)
            draw.line([lx, ly, lx + int(12 * s), ly], fill=(255, 255, 100, 160), width=2)

    elif emotion == "happy":
        # Musical notes / hearts
        for i in range(2):
            nx = cx + int(50 * s) + i * int(15 * s)
            ny = cy - int(55 * s) - i * int(20 * s)
            bobble = int(math.sin(t * 3 + i) * 5)
            # Heart shape (simplified)
            hs = int(6 * s)
            draw.ellipse([nx - hs, ny + bobble - hs, nx, ny + bobble], fill=(255, 100, 130, 180))
            draw.ellipse([nx, ny + bobble - hs, nx + hs, ny + bobble], fill=(255, 100, 130, 180))
            draw.polygon([(nx - hs, ny + bobble - 2), (nx + hs, ny + bobble - 2),
                          (nx, ny + bobble + hs)], fill=(255, 100, 130, 180))

    elif emotion == "thinking":
        # Thought dots
        for i in range(3):
            dx = cx + int(48 * s) + i * int(10 * s)
            dy = cy - int(50 * s) - i * int(12 * s)
            r = int((3 + i * 2) * s * 0.5)
            draw.ellipse([dx - r, dy - r, dx + r, dy + r], fill=(200, 200, 220, 150))


# ═══════════════════════════════════════════════════════════════
#  SPEECH BUBBLE — Manga style
# ═══════════════════════════════════════════════════════════════

def draw_speech_bubble(draw, cx, cy, text, font, width=400, tail_side="left",
                       color=(255, 255, 255, 240)):
    """Draw manga-style speech bubble with text."""
    if not text or not text.strip():
        return

    # Word wrap
    lines = _wrap_text(text, font, width - 40, draw)
    if not lines:
        return

    # Calculate bubble size
    line_height = 32
    total_height = len(lines) * line_height + 28
    bubble_w = width
    bubble_h = total_height

    # Bubble position (above character)
    bx = cx - bubble_w // 2
    by = cy - bubble_h

    # Clamp to screen
    bx = max(20, min(bx, 1060 - bubble_w))
    by = max(20, by)

    # ── Bubble shadow ──
    draw.rounded_rectangle(
        [bx + 4, by + 4, bx + bubble_w + 4, by + bubble_h + 4],
        radius=18, fill=(0, 0, 0, 60)
    )

    # ── Bubble body ──
    # Black outline
    draw.rounded_rectangle(
        [bx - 3, by - 3, bx + bubble_w + 3, by + bubble_h + 3],
        radius=20, fill=(0, 0, 0, 255)
    )
    # White fill
    draw.rounded_rectangle(
        [bx, by, bx + bubble_w, by + bubble_h],
        radius=18, fill=color
    )

    # ── Tail (triangle pointing to character) ──
    if tail_side == "left":
        tail_x = bx + int(bubble_w * 0.25)
    else:
        tail_x = bx + int(bubble_w * 0.75)

    tail_y = by + bubble_h
    tail_tip_y = tail_y + 20
    tail_pts = [
        (tail_x - 12, tail_y - 2),
        (tail_x + 12, tail_y - 2),
        (tail_x + (5 if tail_side == "left" else -5), tail_tip_y),
    ]
    # Tail outline
    draw.polygon([(p[0] - 2, p[1]) for p in tail_pts] + [(tail_pts[2][0], tail_pts[2][1] + 3)],
                 fill=(0, 0, 0, 255))
    draw.polygon(tail_pts, fill=color)

    # ── Text ──
    text_x = bx + 20
    text_y = by + 14
    for line in lines:
        draw.text((text_x, text_y), line, fill=(20, 20, 30, 255), font=font)
        text_y += line_height


def _wrap_text(text, font, max_width, draw):
    """Wrap text to fit within max_width."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        test = f"{current} {word}".strip()
        try:
            bb = draw.textbbox((0, 0), test, font=font)
            tw = bb[2] - bb[0]
        except Exception:
            tw = len(test) * 14
        if tw > max_width and current:
            lines.append(current)
            current = word
        else:
            current = test
    if current:
        lines.append(current)
    return lines[:5]  # Max 5 lines
