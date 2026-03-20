import os
import logging
import asyncio
import random
import re
import math
import numpy as np
from typing import Dict, List, Any
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════
# SCENE THEMES — Each scene gets unique colors & animated elements
# ═══════════════════════════════════════════════════════════════
SCENE_THEMES = [
    {"bg1": (25, 5, 40), "bg2": (180, 30, 60), "accent": (255, 200, 50), "shapes": (255, 80, 80), "label": "HOOK"},
    {"bg1": (10, 5, 50), "bg2": (80, 20, 160), "accent": (180, 130, 255), "shapes": (130, 80, 255), "label": "WHY"},
    {"bg1": (5, 30, 20), "bg2": (20, 140, 80), "accent": (80, 255, 160), "shapes": (40, 200, 120), "label": "WHERE"},
    {"bg1": (40, 30, 5), "bg2": (200, 150, 20), "accent": (255, 220, 80), "shapes": (220, 180, 40), "label": "WHEN"},
    {"bg1": (5, 15, 45), "bg2": (20, 100, 200), "accent": (80, 200, 255), "shapes": (40, 150, 255), "label": "HOW"},
    {"bg1": (30, 5, 40), "bg2": (180, 40, 180), "accent": (255, 120, 255), "shapes": (200, 60, 220), "label": "PAYOFF"},
]

# Animated shape types
SHAPE_TYPES = ["circle", "ring", "diamond", "triangle", "star", "hexagon", "cross"]


class VideoAssembler:
    """
    Cartoon Animation Video Assembler — Creates vibrant, moving 2D animations.
    Every element moves: floating shapes, bouncing icons, pulsing backgrounds,
    sliding text, rotating particles, and smooth scene transitions.
    """
    
    WIDTH = 1080
    HEIGHT = 1920
    FPS = 24
    
    def __init__(self):
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        
        self.font_bold = self._find_font("Bold")
        self.font_regular = self._find_font("")
        
        logger.info("✅ VideoAssembler initialized (Cartoon Animation Engine)")
    
    def _find_font(self, style):
        import glob
        candidates = [
            f'/usr/share/fonts/truetype/freefont/FreeSans{style}.ttf',
            f'/usr/share/fonts/truetype/dejavu/DejaVuSans{"-" + style if style else ""}.ttf',
        ]
        for f in candidates:
            if os.path.exists(f):
                return f
        fonts = glob.glob('/usr/share/fonts/**/*.ttf', recursive=True)
        return fonts[0] if fonts else None
    
    async def assemble_video(self, video_id, video_clips, voiceover_path, caption_segments, topic):
        try:
            logger.info(f"🎬 Assembling cartoon animation for '{topic}'...")
            try:
                result = await asyncio.wait_for(
                    asyncio.to_thread(self._assemble, video_id, voiceover_path, caption_segments, topic),
                    timeout=480
                )
                return result
            except asyncio.TimeoutError:
                return {"success": False, "error": "Assembly timed out after 8 minutes"}
        except Exception as e:
            logger.error(f"❌ Assembly failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {"success": False, "error": str(e)}
    
    def _assemble(self, video_id, voiceover_path, caption_segments, topic):
        from moviepy import AudioFileClip, VideoClip, CompositeAudioClip
        from services.music_generator import generate_ambient_track
        
        voiceover = AudioFileClip(voiceover_path)
        target_dur = min(voiceover.duration, 60.0)
        if voiceover.duration > target_dur:
            voiceover = voiceover.subclipped(0, target_dur)
        logger.info(f"Duration: {target_dur:.1f}s")
        
        # Background music
        bgm_path = os.path.join(self.temp_dir, f"{video_id}_bgm.wav")
        try:
            generate_ambient_track(target_dur, style="lofi", output_path=bgm_path)
            bgm = AudioFileClip(bgm_path)
            if bgm.duration > target_dur:
                bgm = bgm.subclipped(0, target_dur)
            from moviepy.audio.fx import MultiplyVolume
            bgm = bgm.with_effects([MultiplyVolume(factor=0.12)])
            mixed_audio = CompositeAudioClip([voiceover, bgm])
        except Exception as e:
            logger.warning(f"BGM failed: {e}")
            mixed_audio = voiceover
        
        # Prepare scenes
        scenes = self._prepare_scenes(caption_segments, topic, target_dur)
        logger.info(f"Scenes: {len(scenes)}")
        
        # Pre-generate animated elements per scene
        for i, sc in enumerate(scenes):
            sc['elements'] = self._generate_scene_elements(i, sc)
            logger.info(f"  Scene {i+1} ({sc['theme']['label']}): {len(sc['elements']['shapes'])} shapes, text='{sc['display_words'][0] if sc['display_words'] else ''}'")
        
        trans_dur = 0.8
        
        def make_frame(t):
            # Find current scene
            si, elapsed = 0, 0.0
            for i, sc in enumerate(scenes):
                if t < elapsed + sc['dur']:
                    si = i
                    break
                elapsed += sc['dur']
            else:
                si = len(scenes) - 1
            
            sc = scenes[si]
            start = sum(s['dur'] for s in scenes[:si])
            lt = t - start
            prog = lt / sc['dur'] if sc['dur'] > 0 else 0
            
            frame = self._render_frame(sc, si, lt, prog, t, target_dur)
            
            # Crossfade transition
            if si < len(scenes) - 1:
                tte = sc['dur'] - lt
                if tte < trans_dur and tte > 0:
                    nsc = scenes[si + 1]
                    nf = self._render_frame(nsc, si + 1, 0.05, 0.01, t, target_dur)
                    a = 1.0 - (tte / trans_dur)
                    a = a * a * (3 - 2 * a)  # Smooth step
                    frame = (frame.astype(np.float32) * (1 - a) + nf.astype(np.float32) * a).astype(np.uint8)
            
            # Progress bar
            bw = int(self.WIDTH * (t / target_dur))
            frame[0:5, :bw] = [0, 230, 255]
            if bw > 2:
                frame[0:8, max(0, bw-15):bw] = [100, 240, 255]  # Glow tip
            
            return frame
        
        logger.info(f"Rendering {target_dur:.1f}s at {self.FPS}fps...")
        video = VideoClip(make_frame, duration=target_dur).with_fps(self.FPS)
        final = video.with_audio(mixed_audio)
        
        out = os.path.join(self.temp_dir, f"{video_id}_final.mp4")
        final.write_videofile(
            out, fps=self.FPS, codec='libx264', audio_codec='aac',
            preset='ultrafast', threads=2, logger=None,
            ffmpeg_params=['-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-profile:v', 'baseline', '-level', '3.0']
        )
        
        sz = os.path.getsize(out)
        logger.info(f"✅ Video: {out} ({sz / 1024 / 1024:.1f}MB)")
        return {"success": True, "file_path": out, "file_size": sz, "duration": target_dur}
    
    def _prepare_scenes(self, captions, topic, total_dur):
        if not captions:
            captions = [topic] * 6
        while len(captions) < 6:
            captions.append(captions[-1])
        captions = captions[:6]
        
        ratios = [0.12, 0.18, 0.18, 0.17, 0.20, 0.15]
        scenes = []
        for i, (cap, r) in enumerate(zip(captions, ratios)):
            words = re.sub(r'[।!?,.;:\[\]()"\']', ' ', cap).split()
            display = [w for w in words if len(w) > 1][:5]
            scenes.append({
                'caption': cap,
                'display_words': display,
                'dur': total_dur * r,
                'theme': SCENE_THEMES[i % len(SCENE_THEMES)],
                'idx': i
            })
        return scenes
    
    def _generate_scene_elements(self, idx, scene):
        """Generate animated shapes, particles, and decorations for a scene."""
        random.seed(idx * 100 + 42)
        
        # Floating shapes
        shapes = []
        for _ in range(18):
            shapes.append({
                'type': random.choice(SHAPE_TYPES),
                'x': random.randint(0, self.WIDTH),
                'y': random.randint(0, self.HEIGHT),
                'size': random.randint(15, 80),
                'speed_x': random.uniform(-40, 40),
                'speed_y': random.uniform(-30, 30),
                'rotation_speed': random.uniform(-2, 2),
                'phase': random.uniform(0, math.pi * 2),
                'alpha': random.randint(30, 100),
                'pulse_speed': random.uniform(0.5, 2.5),
            })
        
        # Sparkle particles (small, fast)
        sparkles = []
        for _ in range(25):
            sparkles.append({
                'x': random.randint(0, self.WIDTH),
                'y': random.randint(0, self.HEIGHT),
                'speed': random.uniform(1, 4),
                'phase': random.uniform(0, math.pi * 2),
                'size': random.randint(2, 6),
            })
        
        # Rising bubbles
        bubbles = []
        for _ in range(10):
            bubbles.append({
                'x': random.randint(100, self.WIDTH - 100),
                'start_y': self.HEIGHT + random.randint(0, 200),
                'speed': random.uniform(60, 150),
                'size': random.randint(10, 35),
                'wobble': random.uniform(1, 3),
                'phase': random.uniform(0, math.pi * 2),
            })
        
        return {'shapes': shapes, 'sparkles': sparkles, 'bubbles': bubbles}
    
    def _render_frame(self, scene, si, lt, prog, global_t, total_dur):
        theme = scene['theme']
        elems = scene['elements']
        
        # === ANIMATED GRADIENT BACKGROUND ===
        # Background color shifts over time
        shift = math.sin(global_t * 0.5) * 0.15
        frame = np.zeros((self.HEIGHT, self.WIDTH, 3), dtype=np.uint8)
        for y in range(self.HEIGHT):
            ratio = (y / self.HEIGHT)
            # Add wave distortion to gradient
            wave = math.sin(y * 0.005 + global_t * 2) * 0.05
            r = ratio + wave + shift
            r = max(0, min(1, r))
            frame[y, :] = [
                int(theme['bg1'][0] + (theme['bg2'][0] - theme['bg1'][0]) * r),
                int(theme['bg1'][1] + (theme['bg2'][1] - theme['bg1'][1]) * r),
                int(theme['bg1'][2] + (theme['bg2'][2] - theme['bg1'][2]) * r),
            ]
        
        img = Image.fromarray(frame)
        draw = ImageDraw.Draw(img, 'RGBA')
        
        # === ANIMATED FLOATING SHAPES ===
        for s in elems['shapes']:
            x = (s['x'] + s['speed_x'] * lt) % self.WIDTH
            y = (s['y'] + s['speed_y'] * lt) % self.HEIGHT
            # Pulse size
            pulse = 1.0 + 0.3 * math.sin(lt * s['pulse_speed'] + s['phase'])
            sz = int(s['size'] * pulse)
            alpha = int(s['alpha'] * (0.5 + 0.5 * math.sin(lt * 1.5 + s['phase'])))
            alpha = max(10, min(120, alpha))
            color = (*theme['shapes'], alpha)
            
            self._draw_shape(draw, s['type'], int(x), int(y), sz, color, lt + s['phase'])
        
        # === RISING BUBBLES ===
        for b in elems['bubbles']:
            by = b['start_y'] - b['speed'] * lt
            by = by % (self.HEIGHT + 200) - 100
            bx = b['x'] + math.sin(lt * b['wobble'] + b['phase']) * 30
            sz = b['size']
            draw.ellipse([int(bx)-sz, int(by)-sz, int(bx)+sz, int(by)+sz], 
                        fill=(*theme['accent'], 25))
            draw.ellipse([int(bx)-sz+3, int(by)-sz+3, int(bx)+sz-3, int(by)+sz-3], 
                        outline=(*theme['accent'], 50), width=2)
        
        # === SPARKLES ===
        for sp in elems['sparkles']:
            blink = math.sin(lt * sp['speed'] * 3 + sp['phase'])
            if blink > 0.3:
                sx = sp['x'] + math.sin(lt * 0.5 + sp['phase']) * 20
                sy = sp['y'] + math.cos(lt * 0.7 + sp['phase']) * 20
                brightness = int(150 + 105 * blink)
                sz = sp['size'] + int(2 * blink)
                # Cross sparkle
                draw.line([int(sx)-sz, int(sy), int(sx)+sz, int(sy)], 
                         fill=(brightness, brightness, brightness, int(200 * blink)), width=2)
                draw.line([int(sx), int(sy)-sz, int(sx), int(sy)+sz], 
                         fill=(brightness, brightness, brightness, int(200 * blink)), width=2)
        
        # === SCENE LABEL (top-left badge) ===
        label_a = self._fade_in_out(prog, 0.1, 0.9)
        if label_a > 0.05:
            try:
                lf = ImageFont.truetype(self.font_bold, 38)
                lt_text = theme['label']
                bb = draw.textbbox((0, 0), lt_text, font=lf)
                lw = bb[2] - bb[0]
                a = int(label_a * 200)
                draw.rounded_rectangle([35, 55, 70 + lw, 105], radius=14, fill=(*theme['accent'], a))
                draw.text((52, 60), lt_text, font=lf, fill=(0, 0, 0, int(label_a * 255)))
            except:
                pass
        
        # === ANIMATED TEXT (words bounce in one by one) ===
        words = scene['display_words']
        if words:
            y_center = self.HEIGHT // 2 - 50
            word_delay = 0.25
            
            for wi, word in enumerate(words):
                wt = lt - wi * word_delay
                if wt < 0:
                    continue
                
                # Bounce in animation
                if wt < 0.5:
                    # Elastic bounce in
                    p = wt / 0.5
                    scale = self._ease_out_elastic(p)
                    alpha = min(1.0, p * 2)
                else:
                    scale = 1.0
                    # Gentle float after settling
                    scale += math.sin(wt * 2 + wi) * 0.05
                    alpha = 1.0
                    # Fade out near end
                    if prog > 0.85:
                        alpha = max(0, (1 - prog) / 0.15)
                
                try:
                    # Alternate font sizes for visual rhythm
                    fsize = int((70 if wi % 2 == 0 else 55) * max(0.3, scale))
                    font = ImageFont.truetype(self.font_bold, max(16, fsize))
                    
                    bb = draw.textbbox((0, 0), word, font=font)
                    tw, th = bb[2] - bb[0], bb[3] - bb[1]
                    
                    # Center horizontally, stack vertically with bounce offset
                    x = (self.WIDTH - tw) // 2
                    bounce_offset = int((1 - min(1, wt / 0.4)) * 60) if wt < 0.4 else int(math.sin(wt * 1.5 + wi) * 8)
                    y = y_center + wi * (th + 30) + bounce_offset
                    
                    if 0 < y < self.HEIGHT - 50:
                        a = int(alpha * 255)
                        # Glow shadow
                        draw.text((x, y+4), word, font=font, fill=(*theme['bg1'], a // 2))
                        # Colored outline
                        for dx, dy in [(-2,0),(2,0),(0,-2),(0,2)]:
                            draw.text((x+dx, y+dy), word, font=font, fill=(*theme['accent'], a // 3))
                        # Main text
                        color = theme['accent'] if wi % 2 == 0 else (255, 255, 255)
                        draw.text((x, y), word, font=font, fill=(*color, a))
                except:
                    pass
        
        # === DECORATIVE ANIMATED LINE ===
        line_prog = self._ease_out_cubic(min(1, prog * 3))
        lw = int(self.WIDTH * 0.5 * line_prog)
        if lw > 5:
            lx = (self.WIDTH - lw) // 2
            ly = self.HEIGHT // 2 - 120
            # Pulsing glow
            glow_a = int(80 + 60 * math.sin(lt * 3))
            draw.rounded_rectangle([lx-2, ly-4, lx+lw+2, ly+8], radius=4, fill=(*theme['accent'], glow_a // 2))
            draw.rounded_rectangle([lx, ly, lx+lw, ly+4], radius=2, fill=(*theme['accent'], glow_a))
        
        # === CORNER DECORATIONS (rotating) ===
        for corner_x, corner_y, rot_dir in [(80, self.HEIGHT-120, 1), (self.WIDTH-80, self.HEIGHT-120, -1), (80, 200, -1), (self.WIDTH-80, 200, 1)]:
            angle = lt * rot_dir * 1.5
            sz = 25 + int(5 * math.sin(lt * 2))
            a = int(40 + 20 * math.sin(lt + corner_x))
            self._draw_rotating_shape(draw, corner_x, corner_y, sz, angle, (*theme['shapes'], a))
        
        return np.array(img.convert('RGB'))
    
    def _draw_shape(self, draw, shape_type, x, y, size, color, t):
        """Draw various animated shapes."""
        s = size
        if shape_type == "circle":
            draw.ellipse([x-s, y-s, x+s, y+s], fill=color)
        elif shape_type == "ring":
            draw.ellipse([x-s, y-s, x+s, y+s], outline=color, width=3)
        elif shape_type == "diamond":
            pts = [(x, y-s), (x+s, y), (x, y+s), (x-s, y)]
            draw.polygon(pts, fill=color)
        elif shape_type == "triangle":
            pts = [(x, y-s), (x+s, y+s), (x-s, y+s)]
            draw.polygon(pts, fill=color)
        elif shape_type == "star":
            self._draw_star(draw, x, y, s, 5, color, t)
        elif shape_type == "hexagon":
            pts = [(x + int(s * math.cos(math.pi/3 * i + t)), y + int(s * math.sin(math.pi/3 * i + t))) for i in range(6)]
            draw.polygon(pts, fill=color)
        elif shape_type == "cross":
            w = max(2, s // 4)
            draw.rectangle([x-s, y-w, x+s, y+w], fill=color)
            draw.rectangle([x-w, y-s, x+w, y+s], fill=color)
    
    def _draw_star(self, draw, cx, cy, size, points, color, t):
        pts = []
        for i in range(points * 2):
            r = size if i % 2 == 0 else size // 2
            angle = math.pi * i / points - math.pi/2 + t * 0.5
            pts.append((cx + int(r * math.cos(angle)), cy + int(r * math.sin(angle))))
        if len(pts) >= 3:
            draw.polygon(pts, fill=color)
    
    def _draw_rotating_shape(self, draw, cx, cy, size, angle, color):
        pts = []
        for i in range(4):
            a = angle + math.pi/2 * i
            pts.append((cx + int(size * math.cos(a)), cy + int(size * math.sin(a))))
        draw.polygon(pts, fill=color)
    
    def _fade_in_out(self, prog, fade_in_end, fade_out_start):
        if prog < fade_in_end:
            return prog / fade_in_end
        elif prog > fade_out_start:
            return max(0, 1 - (prog - fade_out_start) / (1 - fade_out_start))
        return 1.0
    
    def _ease_out_elastic(self, t):
        if t <= 0: return 0
        if t >= 1: return 1
        p = 0.4
        return math.pow(2, -10 * t) * math.sin((t - p/4) * (2 * math.pi) / p) + 1
    
    def _ease_out_cubic(self, t):
        return 1 - (1 - t) ** 3
