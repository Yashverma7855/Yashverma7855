import os
import logging
import asyncio
import random
import math
import numpy as np
from typing import Dict, List, Any
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)

# Anime-style color palettes per scene
SCENE_PALETTES = [
    # HOOK — warm sunset orange/pink
    {"bg_top": (30, 10, 50), "bg_mid": (120, 30, 80), "bg_bot": (200, 80, 60),
     "accent": (255, 220, 100), "glow": (255, 150, 80)},
    # WHY — deep blue/purple
    {"bg_top": (10, 5, 40), "bg_mid": (40, 20, 120), "bg_bot": (80, 50, 180),
     "accent": (180, 150, 255), "glow": (140, 100, 255)},
    # WHERE — forest green/teal
    {"bg_top": (5, 20, 15), "bg_mid": (15, 80, 55), "bg_bot": (30, 150, 100),
     "accent": (100, 255, 180), "glow": (60, 220, 140)},
    # WHEN — golden amber
    {"bg_top": (35, 25, 5), "bg_mid": (140, 100, 20), "bg_bot": (220, 180, 50),
     "accent": (255, 240, 120), "glow": (255, 200, 60)},
    # HOW — cool blue/cyan
    {"bg_top": (5, 12, 40), "bg_mid": (15, 60, 140), "bg_bot": (30, 130, 220),
     "accent": (100, 220, 255), "glow": (60, 180, 255)},
    # PAYOFF — electric pink/magenta
    {"bg_top": (30, 5, 35), "bg_mid": (130, 25, 120), "bg_bot": (200, 50, 180),
     "accent": (255, 150, 255), "glow": (255, 100, 200)},
]


class VideoAssembler:
    """Anime-style Video Assembler — Cat & Raccoon conversation format."""

    WIDTH = 1080
    HEIGHT = 1920
    FPS = 20

    def __init__(self):
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        self.font_bold = self._find_font("Bold")
        self.font_regular = self._find_font("")
        logger.info("✅ VideoAssembler initialized (Anime Engine v2 🎌)")

    def _find_font(self, style):
        import glob
        for f in [
            f'/usr/share/fonts/truetype/freefont/FreeSans{style}.ttf',
            f'/usr/share/fonts/truetype/dejavu/DejaVuSans{"-" + style if style else ""}.ttf',
        ]:
            if os.path.exists(f):
                return f
        fonts = glob.glob('/usr/share/fonts/**/*.ttf', recursive=True)
        return fonts[0] if fonts else None

    async def assemble_video(self, video_id, video_clips, voiceover_path, caption_segments, topic):
        try:
            logger.info(f"🎬 Assembling anime video for '{topic}'...")
            result = await asyncio.wait_for(
                asyncio.to_thread(self._assemble, video_id, voiceover_path, caption_segments, topic),
                timeout=480
            )
            return result
        except asyncio.TimeoutError:
            return {"success": False, "error": "Assembly timed out (480s)"}
        except Exception as e:
            logger.error(f"❌ Assembly failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return {"success": False, "error": str(e)}

    def _assemble(self, video_id, voiceover_path, caption_segments, topic):
        from moviepy import AudioFileClip, VideoClip, CompositeAudioClip
        from services.music_generator import generate_ambient_track
        from services.character_renderer import (
            draw_cat, draw_raccoon, draw_speech_bubble,
            draw_speed_lines, draw_sparkle, draw_emotion_effect
        )

        voiceover = AudioFileClip(voiceover_path)
        target_dur = min(voiceover.duration, 62.0)
        if voiceover.duration > target_dur:
            voiceover = voiceover.subclipped(0, target_dur)

        # Background music
        try:
            bgm_path = os.path.join(self.temp_dir, f"{video_id}_bgm.wav")
            generate_ambient_track(target_dur, style="lofi", output_path=bgm_path)
            bgm = AudioFileClip(bgm_path)
            if bgm.duration > target_dur:
                bgm = bgm.subclipped(0, target_dur)
            from moviepy.audio.fx import MultiplyVolume
            bgm = bgm.with_effects([MultiplyVolume(factor=0.15)])
            mixed_audio = CompositeAudioClip([voiceover, bgm])
        except Exception as e:
            logger.warning(f"⚠️ BGM mixing failed: {e}, using voiceover only")
            mixed_audio = voiceover

        # Prepare dialogue scenes
        scenes = self._prepare_dialogue(caption_segments, topic, target_dur)
        logger.info(f"🎌 Prepared {len(scenes)} anime dialogue scenes")
        for i, sc in enumerate(scenes):
            logger.info(f"  Scene {i+1}: {sc['speaker']} [{sc['emotion']}] — '{sc['text'][:50]}...'")

        # Load fonts
        try:
            bubble_font = ImageFont.truetype(self.font_bold, 28)
        except Exception:
            bubble_font = ImageFont.load_default()
        try:
            topic_font = ImageFont.truetype(self.font_bold, 28)
            label_font = ImageFont.truetype(self.font_bold, 22)
            name_font = ImageFont.truetype(self.font_bold, 20)
        except Exception:
            topic_font = label_font = name_font = ImageFont.load_default()

        # Pre-render backgrounds (expensive, do once per scene)
        bgs = [self._create_anime_bg(i) for i in range(len(scenes))]

        # Pre-generate sparkle positions per scene
        sparkle_cache = []
        for si in range(len(scenes)):
            random.seed(si * 77 + 13)
            sparkles = []
            for _ in range(25):
                sparkles.append({
                    'x': random.randint(30, self.WIDTH - 30),
                    'y': random.randint(30, self.HEIGHT - 30),
                    'speed': random.uniform(0.5, 2.5),
                    'phase': random.uniform(0, math.pi * 2),
                    'size': random.randint(4, 12),
                })
            sparkle_cache.append(sparkles)

        # Floating particle cache
        particle_cache = []
        for si in range(len(scenes)):
            random.seed(si * 33 + 5)
            particles = []
            for _ in range(15):
                particles.append({
                    'x': random.randint(20, self.WIDTH - 20),
                    'base_y': random.randint(100, self.HEIGHT - 400),
                    'speed_x': random.uniform(0.2, 0.8),
                    'speed_y': random.uniform(0.3, 1.2),
                    'phase': random.uniform(0, math.pi * 2),
                    'size': random.randint(3, 8),
                    'alpha': random.randint(20, 60),
                })
            particle_cache.append(particles)

        framework_labels = ["🔥 HOOK", "❓ WHY", "📍 WHERE", "⏰ WHEN", "⚙️ HOW", "💥 PAYOFF"]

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
            scene_start = sum(s['dur'] for s in scenes[:si])
            lt = t - scene_start  # Local time within scene
            prog = lt / sc['dur'] if sc['dur'] > 0 else 0

            palette = sc['palette']
            speaker = sc['speaker']

            frame = bgs[si].copy()
            img = Image.fromarray(frame)
            draw = ImageDraw.Draw(img, 'RGBA')

            # ══ ANIME BACKGROUND EFFECTS ══

            # Radial light rays from top center (subtle)
            self._draw_light_rays(draw, t, palette)

            # Floating particles (bokeh-like)
            for p in particle_cache[si]:
                px = p['x'] + int(math.sin(t * p['speed_x'] + p['phase']) * 30)
                py = p['base_y'] + int(math.sin(t * p['speed_y'] + p['phase'] * 1.3) * 20)
                ps = p['size']
                a = p['alpha'] + int(15 * math.sin(t * 1.5 + p['phase']))
                draw.ellipse([px - ps, py - ps, px + ps, py + ps],
                             fill=(*palette['accent'][:3], a))

            # Sparkles (anime-style star flickers)
            for sp in sparkle_cache[si]:
                flicker = math.sin(t * sp['speed'] + sp['phase'])
                if flicker > 0.4:
                    from services.character_renderer import draw_sparkle
                    intensity = int(100 + 100 * flicker)
                    draw_sparkle(draw, sp['x'], sp['y'], sp['size'],
                                 color=(*palette['accent'][:3], min(200, intensity)))

            # ══ GROUND / STAGE ══
            ground_y = self.HEIGHT - 400
            self._draw_anime_stage(draw, ground_y, palette, t)

            # ══ CHARACTER POSITIONS ══
            cat_x = 300
            raccoon_x = self.WIDTH - 300
            char_y = ground_y - 30

            # Idle breathing animation
            breathe = int(math.sin(t * 2.5) * 3)

            # Active character bounces more
            if speaker == "cat":
                cat_bounce = int(math.sin(lt * 5) * 8) + breathe
                raccoon_bounce = breathe
            else:
                cat_bounce = breathe
                raccoon_bounce = int(math.sin(lt * 5) * 8) + breathe

            # Talk cycle
            talk_cycle = math.sin(lt * 9) > 0
            cat_talking = speaker == "cat" and talk_cycle and 0.05 < prog < 0.92
            raccoon_talking = speaker == "raccoon" and talk_cycle and 0.05 < prog < 0.92

            # Blink cycle (every ~3.5 seconds, quick blink)
            blink = (lt % 3.5) < 0.1

            char_scale = 1.3

            # ── Speed lines behind speaking character ──
            if 0.02 < prog < 0.15:
                # Dramatic entry effect
                sp_x = cat_x if speaker == "cat" else raccoon_x
                sp_y = char_y - int(30 * char_scale)
                line_alpha = int(60 * (1 - (prog - 0.02) / 0.13))
                draw_speed_lines(draw, sp_x, sp_y, int(200 * char_scale), count=16,
                                 color=(*palette['glow'][:3], line_alpha), width=2)

            # Draw non-speaker first (behind)
            if speaker == "cat":
                # Raccoon in back (slightly faded/smaller for depth)
                draw_raccoon(draw, raccoon_x, char_y + raccoon_bounce + 10,
                             scale=char_scale * 0.95, talking=raccoon_talking,
                             blink=blink, emotion="normal")
                # Cat in front (active)
                draw_cat(draw, cat_x, char_y + cat_bounce,
                         scale=char_scale, talking=cat_talking,
                         blink=blink, emotion=sc['emotion'])
                # Emotion effect for cat
                if sc['emotion'] != "normal":
                    draw_emotion_effect(draw, cat_x, char_y + cat_bounce,
                                        sc['emotion'], scale=char_scale, t=lt)
            else:
                # Cat in back
                draw_cat(draw, cat_x, char_y + cat_bounce + 10,
                         scale=char_scale * 0.95, talking=cat_talking,
                         blink=blink, emotion="normal")
                # Raccoon in front (active)
                draw_raccoon(draw, raccoon_x, char_y + raccoon_bounce,
                             scale=char_scale, talking=raccoon_talking,
                             blink=blink, emotion=sc['emotion'])
                if sc['emotion'] != "normal":
                    draw_emotion_effect(draw, raccoon_x, char_y + raccoon_bounce,
                                        sc['emotion'], scale=char_scale, t=lt)

            # ══ SPEECH BUBBLE ══
            # Fade in/out animation
            if prog < 0.08:
                bubble_alpha = min(1.0, prog / 0.08)
            elif prog > 0.90:
                bubble_alpha = max(0.0, (1.0 - prog) / 0.10)
            else:
                bubble_alpha = 1.0

            if bubble_alpha > 0.05:
                text = sc['text']
                # Word-by-word reveal (typewriter effect)
                words = text.split()
                reveal_speed = 2.5  # Full text revealed by 40% of scene
                word_count = max(1, int(len(words) * min(1.0, prog * reveal_speed)))
                shown_text = ' '.join(words[:word_count])

                if shown_text:
                    if speaker == "cat":
                        bx = cat_x + 60
                        by = char_y - int(180 * char_scale)
                        tail = "left"
                    else:
                        bx = raccoon_x - 60
                        by = char_y - int(180 * char_scale)
                        tail = "right"

                    a = int(bubble_alpha * 240)
                    draw_speech_bubble(draw, bx, by, shown_text, bubble_font,
                                       width=420, tail_side=tail,
                                       color=(255, 255, 255, a))

            # ══ CHARACTER NAME BADGES ══
            try:
                # Cat badge
                self._draw_name_badge(draw, cat_x, ground_y + 25,
                                       "🐱 Cat", name_font,
                                       bg_color=(255, 185, 90, 200),
                                       text_color=(60, 30, 0, 255),
                                       active=(speaker == "cat"))
                # Raccoon badge
                self._draw_name_badge(draw, raccoon_x, ground_y + 25,
                                       "🦝 Raccoon", name_font,
                                       bg_color=(160, 155, 150, 200),
                                       text_color=(30, 30, 40, 255),
                                       active=(speaker == "raccoon"))
            except Exception:
                pass

            # ══ TOP BAR — Framework label + topic ══
            try:
                label = framework_labels[si % len(framework_labels)]
                self._draw_top_label(draw, label, topic, topic_font, label_font, palette)
            except Exception:
                pass

            # ══ SCENE TRANSITION EFFECT ══
            if prog < 0.04:
                # Quick wipe-in from black
                fade = int(255 * (1 - prog / 0.04))
                draw.rectangle([0, 0, self.WIDTH, self.HEIGHT], fill=(0, 0, 0, fade))

            result = np.array(img.convert('RGB'))

            # Progress bar at very top (thin, neon)
            bar_w = int(self.WIDTH * (t / target_dur))
            glow_color = palette['glow'][:3]
            if bar_w > 0:
                result[0:3, :bar_w] = glow_color
                result[3:5, :bar_w] = [min(255, c + 50) for c in glow_color]

            return result

        logger.info(f"🎌 Rendering {target_dur:.1f}s anime video at {self.FPS}fps...")
        video = VideoClip(make_frame, duration=target_dur).with_fps(self.FPS)
        final = video.with_audio(mixed_audio)

        out = os.path.join(self.temp_dir, f"{video_id}_final.mp4")
        final.write_videofile(
            out, fps=self.FPS, codec='libx264', audio_codec='aac',
            preset='ultrafast', threads=2, logger=None,
            ffmpeg_params=['-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                           '-profile:v', 'baseline', '-crf', '26']
        )

        sz = os.path.getsize(out)
        logger.info(f"✅ Anime video complete: {out} ({sz / 1024 / 1024:.1f}MB)")
        return {"success": True, "file_path": out, "file_size": sz, "duration": target_dur}

    # ─── Scene preparation ────────────────────────────────────────

    def _prepare_dialogue(self, captions, topic, total_dur):
        """Convert caption segments into Cat-Raccoon dialogue turns."""
        if not captions:
            captions = [topic] * 6
        while len(captions) < 6:
            captions.append(captions[-1])
        captions = captions[:6]

        speakers = ["cat", "raccoon", "cat", "raccoon", "cat", "raccoon"]
        emotions = ["surprise", "normal", "normal", "thinking", "happy", "surprise"]
        ratios = [0.13, 0.17, 0.18, 0.17, 0.18, 0.17]

        scenes = []
        for i, (cap, sp, emo, r) in enumerate(zip(captions, speakers, emotions, ratios)):
            scenes.append({
                'text': cap,
                'speaker': sp,
                'emotion': emo,
                'dur': total_dur * r,
                'palette': SCENE_PALETTES[i % len(SCENE_PALETTES)],
                'idx': i,
            })
        return scenes

    # ─── Background rendering ─────────────────────────────────────

    def _create_anime_bg(self, idx):
        """Create anime-style gradient background with vignette."""
        palette = SCENE_PALETTES[idx % len(SCENE_PALETTES)]
        bg = np.zeros((self.HEIGHT, self.WIDTH, 3), dtype=np.uint8)

        # Three-stop gradient: top → mid → bottom
        mid_point = int(self.HEIGHT * 0.4)
        for y in range(self.HEIGHT):
            if y < mid_point:
                r = y / mid_point
                color = [
                    int(palette['bg_top'][c] + (palette['bg_mid'][c] - palette['bg_top'][c]) * r)
                    for c in range(3)
                ]
            else:
                r = (y - mid_point) / (self.HEIGHT - mid_point)
                color = [
                    int(palette['bg_mid'][c] + (palette['bg_bot'][c] - palette['bg_mid'][c]) * (r ** 0.8))
                    for c in range(3)
                ]
            bg[y, :] = color

        # Vignette effect (darken edges)
        cy, cx_c = self.HEIGHT // 2, self.WIDTH // 2
        Y, X = np.ogrid[:self.HEIGHT, :self.WIDTH]
        dist = np.sqrt(((X - cx_c) / cx_c) ** 2 + ((Y - cy) / cy) ** 2)
        vignette = np.clip(1.0 - (dist - 0.6) * 0.8, 0.3, 1.0)
        for c in range(3):
            bg[:, :, c] = (bg[:, :, c] * vignette).astype(np.uint8)

        return bg

    def _draw_light_rays(self, draw, t, palette):
        """Draw anime-style light rays from top center."""
        cx = self.WIDTH // 2
        cy = -50
        num_rays = 8
        rotation = t * 0.15  # Slow rotation

        for i in range(num_rays):
            angle = (2 * math.pi * i / num_rays) + rotation
            spread = 0.08
            inner_r = 200
            outer_r = 900

            x1 = cx + int(math.cos(angle - spread) * outer_r)
            y1 = cy + int(math.sin(angle - spread) * outer_r)
            x2 = cx + int(math.cos(angle + spread) * outer_r)
            y2 = cy + int(math.sin(angle + spread) * outer_r)

            # Only draw rays going downward
            if y1 > 0 or y2 > 0:
                alpha = int(12 + 8 * math.sin(t * 0.8 + i))
                try:
                    draw.polygon([(cx, cy), (x1, y1), (x2, y2)],
                                 fill=(*palette['glow'][:3], alpha))
                except Exception:
                    pass

    def _draw_anime_stage(self, draw, ground_y, palette, t):
        """Draw the stage/ground area where characters stand."""
        W = self.WIDTH

        # Main ground platform with perspective feel
        # Shadow underneath
        draw.rounded_rectangle(
            [30, ground_y + 8, W - 30, ground_y + 200],
            radius=20, fill=(0, 0, 0, 50)
        )

        # Platform body
        draw.rounded_rectangle(
            [40, ground_y, W - 40, ground_y + 190],
            radius=18, fill=(*palette['bg_mid'][:3], 140)
        )

        # Top edge glow line
        glow = palette['glow'][:3]
        draw.rounded_rectangle(
            [40, ground_y - 2, W - 40, ground_y + 4],
            radius=3, fill=(*glow, 120)
        )

        # Subtle grid lines on platform (anime/sci-fi floor look)
        for i in range(5):
            gy = ground_y + 30 + i * 35
            alpha = max(10, 35 - i * 6)
            draw.line([60, gy, W - 60, gy], fill=(*glow, alpha), width=1)

        # Vertical grid (converging for perspective)
        for i in range(7):
            gx = 100 + i * 140
            alpha = 20
            draw.line([gx, ground_y + 10, gx, ground_y + 180],
                      fill=(*glow, alpha), width=1)

    def _draw_name_badge(self, draw, cx, y, name, font, bg_color, text_color, active=False):
        """Draw character name badge."""
        try:
            bb = draw.textbbox((0, 0), name, font=font)
            tw = bb[2] - bb[0]
        except Exception:
            tw = len(name) * 12

        bw = tw + 24
        bh = 30

        # Active indicator (glowing outline)
        if active:
            draw.rounded_rectangle(
                [cx - bw // 2 - 3, y - 3, cx + bw // 2 + 3, y + bh + 3],
                radius=12, fill=(255, 255, 255, 60)
            )

        # Badge body
        draw.rounded_rectangle(
            [cx - bw // 2 - 2, y - 2, cx + bw // 2 + 2, y + bh + 2],
            radius=10, fill=(0, 0, 0, 200)
        )
        draw.rounded_rectangle(
            [cx - bw // 2, y, cx + bw // 2, y + bh],
            radius=9, fill=bg_color
        )

        # Name text
        draw.text((cx - tw // 2, y + 5), name, font=font, fill=text_color)

    def _draw_top_label(self, draw, label, topic, topic_font, label_font, palette):
        """Draw the framework label and topic at the top of the screen."""
        W = self.WIDTH

        # Framework label (e.g., "🔥 HOOK")
        try:
            bb = draw.textbbox((0, 0), label, font=label_font)
            lw = bb[2] - bb[0]
        except Exception:
            lw = len(label) * 14

        cx = W // 2

        # Label background pill
        draw.rounded_rectangle(
            [cx - lw // 2 - 16, 25, cx + lw // 2 + 16, 60],
            radius=14, fill=(*palette['accent'][:3], 200)
        )
        # Label outline
        draw.rounded_rectangle(
            [cx - lw // 2 - 17, 24, cx + lw // 2 + 17, 61],
            radius=15, outline=(0, 0, 0, 150), width=2
        )
        draw.text((cx - lw // 2, 30), label, font=label_font, fill=(0, 0, 0, 230))

        # Topic text below label (smaller)
        topic_display = f"Topic: {topic}"
        try:
            bb2 = draw.textbbox((0, 0), topic_display, font=label_font)
            tw = bb2[2] - bb2[0]
        except Exception:
            tw = len(topic_display) * 12

        draw.rounded_rectangle(
            [cx - tw // 2 - 12, 68, cx + tw // 2 + 12, 95],
            radius=10, fill=(0, 0, 0, 120)
        )
        draw.text((cx - tw // 2, 72), topic_display, font=label_font,
                  fill=(255, 255, 255, 200))
