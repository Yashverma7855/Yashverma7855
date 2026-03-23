"""
Anime Character Renderer — Draws cute anime-style Cat and Raccoon characters.
Characters are drawn entirely with PIL (no external images needed).
"""
import math
from PIL import ImageDraw, ImageFont


def draw_cat(draw, cx, cy, scale=1.0, talking=False, blink=False, emotion="normal"):
    """Draw an anime-style cute cat character."""
    s = scale
    
    # === BODY (small, below head) ===
    body_y = cy + int(110 * s)
    draw.ellipse([
        cx - int(55*s), body_y - int(20*s),
        cx + int(55*s), body_y + int(60*s)
    ], fill=(255, 180, 100, 255))
    # Body outline
    draw.ellipse([
        cx - int(55*s), body_y - int(20*s),
        cx + int(55*s), body_y + int(60*s)
    ], outline=(200, 130, 60, 255), width=int(3*s))
    
    # Paws
    for px in [-30, 30]:
        draw.ellipse([
            cx + int((px-15)*s), body_y + int(40*s),
            cx + int((px+15)*s), body_y + int(65*s)
        ], fill=(255, 200, 130, 255), outline=(200, 130, 60, 255), width=int(2*s))
    
    # === TAIL (curvy, right side) ===
    tail_x = cx + int(55*s)
    tail_y = body_y + int(20*s)
    # Simple curved tail using overlapping circles
    for i in range(6):
        t = i / 5
        tx = tail_x + int(30*s * t + 15*s * math.sin(t * 3))
        ty = tail_y - int(40*s * t)
        r = int((8 - i)*s)
        draw.ellipse([tx-r, ty-r, tx+r, ty+r], fill=(255, 160, 80, 255))
    
    # === HEAD (large, round — anime style) ===
    head_r = int(85 * s)
    # Head fill
    draw.ellipse([cx-head_r, cy-head_r, cx+head_r, cy+head_r], fill=(255, 200, 120, 255))
    # Head outline
    draw.ellipse([cx-head_r, cy-head_r, cx+head_r, cy+head_r], outline=(200, 140, 70, 255), width=int(3*s))
    
    # Inner face (lighter)
    inner_r = int(65 * s)
    draw.ellipse([cx-inner_r, cy-int(10*s)-inner_r+int(20*s), cx+inner_r, cy-int(10*s)+inner_r+int(20*s)], 
                fill=(255, 230, 180, 255))
    
    # === EARS (triangles) ===
    for ear_x, flip in [(-55, 1), (55, -1)]:
        ex = cx + int(ear_x * s)
        pts = [
            (ex, cy - int(80*s) - int(50*s)),  # Tip
            (ex - int(30*s), cy - int(50*s)),   # Base left
            (ex + int(30*s), cy - int(50*s)),   # Base right
        ]
        draw.polygon(pts, fill=(255, 180, 100, 255), outline=(200, 130, 60, 255))
        # Inner ear (pink)
        inner_pts = [
            (ex, cy - int(80*s) - int(35*s)),
            (ex - int(15*s), cy - int(55*s)),
            (ex + int(15*s), cy - int(55*s)),
        ]
        draw.polygon(inner_pts, fill=(255, 150, 160, 255))
    
    # === EYES (big anime eyes) ===
    for eye_x in [-28, 28]:
        ex = cx + int(eye_x * s)
        ey = cy - int(5 * s)
        
        if blink:
            # Closed eyes (happy line)
            draw.arc([ex-int(15*s), ey-int(5*s), ex+int(15*s), ey+int(15*s)], 
                    200, 340, fill=(60, 40, 20, 255), width=int(3*s))
        else:
            # Eye white
            draw.ellipse([ex-int(18*s), ey-int(20*s), ex+int(18*s), ey+int(20*s)], 
                        fill=(255, 255, 255, 255), outline=(60, 40, 20, 255), width=int(2*s))
            # Iris
            iris_offset = int(3*s) if eye_x > 0 else int(-3*s)  # Looking at other character
            draw.ellipse([ex+iris_offset-int(12*s), ey-int(14*s), ex+iris_offset+int(12*s), ey+int(14*s)], 
                        fill=(80, 60, 40, 255))
            # Pupil
            draw.ellipse([ex+iris_offset-int(7*s), ey-int(8*s), ex+iris_offset+int(7*s), ey+int(8*s)], 
                        fill=(30, 20, 10, 255))
            # Anime sparkle (top-right of eye)
            draw.ellipse([ex+int(5*s), ey-int(12*s), ex+int(11*s), ey-int(6*s)], fill=(255, 255, 255, 255))
            draw.ellipse([ex-int(2*s), ey-int(4*s), ex+int(3*s), ey+int(1*s)], fill=(255, 255, 255, 200))
            
            if emotion == "surprise":
                # Bigger eyes
                draw.ellipse([ex-int(20*s), ey-int(22*s), ex+int(20*s), ey+int(22*s)], 
                            outline=(60, 40, 20, 255), width=int(3*s))
    
    # === NOSE (small pink triangle) ===
    nose_y = cy + int(18 * s)
    draw.polygon([
        (cx, nose_y + int(8*s)),
        (cx - int(7*s), nose_y),
        (cx + int(7*s), nose_y),
    ], fill=(255, 140, 150, 255))
    
    # === MOUTH ===
    mouth_y = cy + int(30 * s)
    if talking:
        # Open mouth (oval)
        draw.ellipse([cx-int(12*s), mouth_y-int(5*s), cx+int(12*s), mouth_y+int(12*s)], 
                    fill=(200, 80, 80, 255), outline=(150, 50, 50, 255), width=int(2*s))
    else:
        # Closed mouth (cute smile)
        draw.arc([cx-int(15*s), mouth_y-int(8*s), cx+int(15*s), mouth_y+int(8*s)],
                0, 180, fill=(150, 80, 60, 255), width=int(2*s))
    
    # === WHISKERS ===
    for side in [-1, 1]:
        for wy in [-5, 5, 15]:
            x1 = cx + int(side * 35 * s)
            y1 = cy + int(wy * s)
            x2 = cx + int(side * 75 * s)
            y2 = cy + int((wy + side * 3) * s)
            draw.line([x1, y1, x2, y2], fill=(180, 130, 80, 180), width=int(2*s))
    
    # Blush marks
    for bx in [-40, 40]:
        draw.ellipse([
            cx + int(bx*s) - int(12*s), cy + int(15*s) - int(6*s),
            cx + int(bx*s) + int(12*s), cy + int(15*s) + int(6*s)
        ], fill=(255, 160, 160, 80))


def draw_raccoon(draw, cx, cy, scale=1.0, talking=False, blink=False, emotion="normal"):
    """Draw an anime-style cute raccoon character."""
    s = scale
    
    # === BODY ===
    body_y = cy + int(110 * s)
    draw.ellipse([
        cx - int(55*s), body_y - int(20*s),
        cx + int(55*s), body_y + int(60*s)
    ], fill=(160, 160, 170, 255))
    draw.ellipse([
        cx - int(55*s), body_y - int(20*s),
        cx + int(55*s), body_y + int(60*s)
    ], outline=(100, 100, 110, 255), width=int(3*s))
    
    # Belly patch
    draw.ellipse([
        cx - int(30*s), body_y - int(5*s),
        cx + int(30*s), body_y + int(40*s)
    ], fill=(200, 200, 210, 255))
    
    # Paws
    for px in [-30, 30]:
        draw.ellipse([
            cx + int((px-15)*s), body_y + int(40*s),
            cx + int((px+15)*s), body_y + int(65*s)
        ], fill=(100, 100, 110, 255), outline=(80, 80, 90, 255), width=int(2*s))
    
    # === TAIL (striped!) ===
    tail_x = cx - int(55*s)
    tail_y = body_y + int(20*s)
    for i in range(8):
        t = i / 7
        tx = tail_x - int(25*s * t + 20*s * math.sin(t * 2.5))
        ty = tail_y - int(50*s * t)
        r = int((10 - i)*s)
        color = (100, 100, 110, 255) if i % 2 == 0 else (60, 60, 65, 255)
        draw.ellipse([tx-r, ty-r, tx+r, ty+r], fill=color)
    
    # === HEAD ===
    head_r = int(85 * s)
    draw.ellipse([cx-head_r, cy-head_r, cx+head_r, cy+head_r], fill=(170, 170, 180, 255))
    draw.ellipse([cx-head_r, cy-head_r, cx+head_r, cy+head_r], outline=(120, 120, 130, 255), width=int(3*s))
    
    # Face lighter area
    inner_r = int(60 * s)
    draw.ellipse([cx-inner_r, cy+int(5*s)-inner_r+int(15*s), cx+inner_r, cy+int(5*s)+inner_r+int(15*s)], 
                fill=(210, 210, 220, 255))
    
    # === EYE MASK (raccoon signature!) ===
    for mask_x in [-30, 30]:
        mx = cx + int(mask_x * s)
        draw.ellipse([
            mx - int(28*s), cy - int(25*s),
            mx + int(28*s), cy + int(20*s)
        ], fill=(60, 60, 65, 255))
    
    # === EARS (round) ===
    for ear_x in [-50, 50]:
        ex = cx + int(ear_x * s)
        ey = cy - int(70 * s)
        draw.ellipse([ex-int(25*s), ey-int(25*s), ex+int(25*s), ey+int(25*s)], 
                    fill=(140, 140, 150, 255), outline=(100, 100, 110, 255), width=int(2*s))
        # Inner ear
        draw.ellipse([ex-int(15*s), ey-int(15*s), ex+int(15*s), ey+int(15*s)], 
                    fill=(200, 170, 180, 255))
    
    # === EYES ===
    for eye_x in [-30, 30]:
        ex = cx + int(eye_x * s)
        ey = cy - int(5 * s)
        
        if blink:
            draw.arc([ex-int(15*s), ey-int(5*s), ex+int(15*s), ey+int(15*s)], 
                    200, 340, fill=(255, 255, 255, 255), width=int(3*s))
        else:
            # Eye white (on dark mask — stands out!)
            draw.ellipse([ex-int(18*s), ey-int(20*s), ex+int(18*s), ey+int(20*s)], 
                        fill=(255, 255, 255, 255), outline=(40, 40, 45, 255), width=int(2*s))
            # Iris (blue-grey)
            iris_offset = int(-3*s) if eye_x > 0 else int(3*s)
            draw.ellipse([ex+iris_offset-int(12*s), ey-int(14*s), ex+iris_offset+int(12*s), ey+int(14*s)], 
                        fill=(60, 80, 120, 255))
            # Pupil
            draw.ellipse([ex+iris_offset-int(7*s), ey-int(8*s), ex+iris_offset+int(7*s), ey+int(8*s)], 
                        fill=(20, 20, 30, 255))
            # Anime sparkle
            draw.ellipse([ex+int(5*s), ey-int(12*s), ex+int(11*s), ey-int(6*s)], fill=(255, 255, 255, 255))
            draw.ellipse([ex-int(2*s), ey-int(4*s), ex+int(3*s), ey+int(1*s)], fill=(255, 255, 255, 200))
    
    # === NOSE ===
    nose_y = cy + int(18 * s)
    draw.ellipse([cx-int(8*s), nose_y-int(5*s), cx+int(8*s), nose_y+int(5*s)], 
                fill=(50, 50, 55, 255))
    # Nose shine
    draw.ellipse([cx-int(3*s), nose_y-int(3*s), cx+int(2*s), nose_y-int(1*s)], 
                fill=(100, 100, 110, 200))
    
    # === MOUTH ===
    mouth_y = cy + int(30 * s)
    if talking:
        draw.ellipse([cx-int(12*s), mouth_y-int(5*s), cx+int(12*s), mouth_y+int(12*s)], 
                    fill=(180, 70, 70, 255), outline=(130, 40, 40, 255), width=int(2*s))
    else:
        draw.arc([cx-int(15*s), mouth_y-int(8*s), cx+int(15*s), mouth_y+int(8*s)],
                0, 180, fill=(80, 80, 90, 255), width=int(2*s))
    
    # Blush
    for bx in [-42, 42]:
        draw.ellipse([
            cx + int(bx*s) - int(10*s), cy + int(18*s) - int(5*s),
            cx + int(bx*s) + int(10*s), cy + int(18*s) + int(5*s)
        ], fill=(255, 150, 160, 60))


def draw_speech_bubble(draw, cx, cy, text, font, width=400, tail_side="left", color=(255, 255, 255, 240)):
    """Draw a speech bubble with text."""
    if not text:
        return
    
    # Calculate text size
    lines = _wrap_text(text, font, width - 40, draw)
    if not lines:
        return
    
    line_height = 35
    total_h = len(lines) * line_height + 30
    total_w = width
    
    bx1 = cx - total_w // 2
    by1 = cy - total_h
    bx2 = cx + total_w // 2
    by2 = cy
    
    # Bubble body
    draw.rounded_rectangle([bx1, by1, bx2, by2], radius=20, fill=color, outline=(180, 180, 190, 200), width=2)
    
    # Tail triangle
    if tail_side == "left":
        tail_pts = [(cx - 30, by2), (cx - 10, by2 + 25), (cx + 10, by2)]
    else:
        tail_pts = [(cx - 10, by2), (cx + 10, by2 + 25), (cx + 30, by2)]
    draw.polygon(tail_pts, fill=color)
    draw.line([tail_pts[0], tail_pts[1]], fill=(180, 180, 190, 200), width=2)
    draw.line([tail_pts[1], tail_pts[2]], fill=(180, 180, 190, 200), width=2)
    
    # Text
    ty = by1 + 15
    for line in lines:
        bb = draw.textbbox((0, 0), line, font=font)
        tw = bb[2] - bb[0]
        tx = cx - tw // 2
        draw.text((tx, ty), line, font=font, fill=(30, 30, 40, 255))
        ty += line_height


def _wrap_text(text, font, max_width, draw):
    """Wrap text to fit within max_width."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        test = f"{current} {word}".strip()
        bb = draw.textbbox((0, 0), test, font=font)
        if bb[2] - bb[0] > max_width and current:
            lines.append(current)
            current = word
        else:
            current = test
    if current:
        lines.append(current)
    return lines[:4]  # Max 4 lines
