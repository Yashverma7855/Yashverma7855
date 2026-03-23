import os
import logging
import asyncio
import random
import math
import numpy as np
from typing import Dict, List, Any
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)

SCENE_COLORS = [
    {"bg1": (20, 8, 45), "bg2": (80, 20, 70), "accent": (255, 200, 80)},     # HOOK
    {"bg1": (10, 8, 50), "bg2": (50, 25, 130), "accent": (170, 140, 255)},    # WHY
    {"bg1": (8, 30, 22), "bg2": (20, 110, 65), "accent": (90, 240, 160)},     # WHERE
    {"bg1": (40, 30, 8), "bg2": (170, 130, 20), "accent": (255, 225, 90)},    # WHEN
    {"bg1": (8, 18, 45), "bg2": (20, 80, 170), "accent": (90, 200, 255)},     # HOW
    {"bg1": (30, 8, 40), "bg2": (150, 35, 150), "accent": (255, 130, 255)},   # PAYOFF
]


class VideoAssembler:
    """Anime Character Video Assembler — Cat & Raccoon conversation format."""

    WIDTH = 1080
    HEIGHT = 1920
    FPS = 20  # 20fps is smooth enough for character animation, faster render

    def __init__(self):
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        self.font_bold = self._find_font("Bold")
        self.font_regular = self._find_font("")
        logger.info("✅ VideoAssembler initialized (Anime Character Engine 🐱🦝)")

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
            logger.info(f"🎬 Assembling anime character video for '{topic}'...")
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
        from services.character_renderer import draw_cat, draw_raccoon, draw_speech_bubble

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
        logger.info(f"Prepared {len(scenes)} dialogue scenes")
        for i, sc in enumerate(scenes):
            logger.info(f"  Scene {i+1}: {sc['speaker']} says '{sc['text'][:40]}...'")

        # Load fonts
        try:
            bubble_font = ImageFont.truetype(self.font_bold, 26)
        except Exception:
            bubble_font = ImageFont.load_default()

        try:
            topic_font = ImageFont.truetype(self.font_bold, 30)
            name_font = ImageFont.truetype(self.font_bold, 20)
        except Exception:
            topic_font = ImageFont.load_default()
            name_font = ImageFont.load_default()

        # Pre-render background gradients
        bgs = [self._create_bg(i) for i in range(len(scenes))]

        # Pre-cache star positions (consistent sparkle positions per scene)
        star_cache = []
        for si in range(len(scenes)):
            random.seed(si * 100 + 42)
            stars = []
            for _ in range(20):
                stars.append({
                    'x': random.randint(0, self.WIDTH),
                    'y': random.randint(0, self.HEIGHT),
                    'speed': random.uniform(0.8, 3.0),
                    'phase': random.uniform(0, math.pi * 2),
                    'size': random.randint(2, 5),
                })
            star_cache.append(stars)

        # Particle cache per scene
        particle_cache = []
        for si in range(len(scenes)):
            random.seed(si * 50 + 7)
            particles = []
            for _ in range(8):
                particles.append({
                    'x': random.randint(50, self.WIDTH - 50),
                    'y': random.randint(50, self.HEIGHT - 50),
                    'speed': random.uniform(0.3, 1.5),
                    'phase': random.uniform(0, math.pi * 2),
                    'size': random.randint(15, 45),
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
            start = sum(s['dur'] for s in scenes[:si])
            lt = t - start
            prog = lt / sc['dur'] if sc['dur'] > 0 else 0

            frame = bgs[si].copy()
            img = Image.fromarray(frame)
            draw = ImageDraw.Draw(img, 'RGBA')

            colors = sc['colors']
            speaker = sc['speaker']

            # ── Background sparkles ──
            for star in star_cache[si]:
                blink_val = math.sin(t * star['speed'] + star['phase'])
                if blink_val > 0.3:
                    sz = star['size']
                    a = int(80 + 60 * blink_val)
                    x, y = star['x'], star['y']
                    draw.line([x - sz, y, x + sz, y], fill=(255, 255, 255, a), width=1)
                    draw.line([x, y - sz, x, y + sz], fill=(255, 255, 255, a), width=1)

            # ── Floating particles ──
            for p in particle_cache[si]:
                x = p['x'] + int(math.sin(t * p['speed'] + p['phase']) * 25)
                y = p['y'] + int(math.cos(t * p['speed'] * 0.7 + p['phase']) * 18)
                a = int(15 + 12 * math.sin(t * 1.2 + p['phase']))
                sz = p['size']
                draw.ellipse([x - sz, y - sz, x + sz, y + sz], fill=(*colors['accent'], a))

            # ── Ground platform ──
            ground_y = self.HEIGHT - 380
            draw.rounded_rectangle(
                [50, ground_y, self.WIDTH - 50, ground_y + 220],
                radius=25, fill=(*colors['bg2'], 90)
            )
            draw.rounded_rectangle(
                [50, ground_y, self.WIDTH - 50, ground_y + 8],
                radius=4, fill=(*colors['accent'], 70)
            )

            # ── Character positions ──
            cat_x = 290
            raccoon_x = self.WIDTH - 290
            char_y = ground_y - 50

            # Character bounce
            if speaker == "cat":
                cat_bounce = int(math.sin(lt * 5) * 10)
                raccoon_bounce = int(math.sin(lt * 1.2) * 3)
            else:
                cat_bounce = int(math.sin(lt * 1.2) * 3)
                raccoon_bounce = int(math.sin(lt * 5) * 10)

            # Talking animation
            talk_cycle = math.sin(lt * 8) > 0
            cat_talking = speaker == "cat" and talk_cycle and 0.05 < prog < 0.9
            raccoon_talking = speaker == "raccoon" and talk_cycle and 0.05 < prog < 0.9

            # Blink
            blink = (lt % 3.5) < 0.12

            char_scale = 1.25

            # Draw non-speaker first (behind), then speaker (front)
            if speaker == "cat":
                draw_raccoon(draw, raccoon_x, char_y + raccoon_bounce, scale=char_scale,
                             talking=raccoon_talking, blink=blink, emotion="normal")
                draw_cat(draw, cat_x, char_y + cat_bounce, scale=char_scale,
                         talking=cat_talking, blink=blink, emotion=sc['emotion'])
            else:
                draw_cat(draw, cat_x, char_y + cat_bounce, scale=char_scale,
                         talking=cat_talking, blink=blink, emotion="normal")
                draw_raccoon(draw, raccoon_x, char_y + raccoon_bounce, scale=char_scale,
                             talking=raccoon_talking, blink=blink, emotion=sc['emotion'])

            # ── Speech bubble ──
            bubble_alpha = min(1.0, prog * 6) if prog < 0.12 else (min(1.0, (1 - prog) * 6) if prog > 0.88 else 1.0)

            if bubble_alpha > 0.1:
                text = sc['text']
                if speaker == "cat":
                    bx, by = cat_x + 50, char_y - int(190 * char_scale)
                    tail = "left"
                else:
                    bx, by = raccoon_x - 50, char_y - int(190 * char_scale)
                    tail = "right"

                # Word-by-word reveal
                words = text.split()
                word_count = max(1, int(len(words) * min(1.0, prog * 3.0)))
                shown_text = ' '.join(words[:word_count])

                if shown_text:
                    a = int(bubble_alpha * 235)
                    draw_speech_bubble(draw, bx, by, shown_text, bubble_font,
                                       width=430, tail_side=tail,
                                       color=(255, 255, 255, a))

            # ── Character name tags ──
            try:
                draw.rounded_rectangle(
                    [cat_x - 40, ground_y + 18, cat_x + 40, ground_y + 45],
                    radius=8, fill=(255, 180, 100, 170)
                )
                draw.text((cat_x - 26, ground_y + 21), "🐱 Cat", font=name_font, fill=(80, 40, 10, 255))

                draw.rounded_rectangle(
                    [raccoon_x - 50, ground_y + 18, raccoon_x + 50, ground_y + 45],
                    radius=8, fill=(160, 160, 170, 170)
                )
                draw.text((raccoon_x - 40, ground_y + 21), "🦝 Raccoon", font=name_font, fill=(40, 40, 50, 255))
            except Exception:
                pass

            # ── Topic / framework label (top) ──
            try:
                label = framework_labels[si % 6]
                bb = draw.textbbox((0, 0), label, font=topic_font)
                lw = bb[2] - bb[0]
                cx = self.WIDTH // 2
                draw.rounded_rectangle(
                    [cx - lw // 2 - 18, 28, cx + lw // 2 + 18, 72],
                    radius=14, fill=(*colors['accent'], 170)
                )
                draw.text((cx - lw // 2, 33), label, font=topic_font, fill=(0, 0, 0, 220))
            except Exception:
                pass

            result = np.array(img.convert('RGB'))

            # Progress bar at top
            bw = int(self.WIDTH * (t / target_dur))
            result[0:4, :bw] = [0, 220, 255]

            return result

        logger.info(f"Rendering {target_dur:.1f}s anime video at {self.FPS}fps...")
        video = VideoClip(make_frame, duration=target_dur).with_fps(self.FPS)
        final = video.with_audio(mixed_audio)

        out = os.path.join(self.temp_dir, f"{video_id}_final.mp4")
        final.write_videofile(
            out, fps=self.FPS, codec='libx264', audio_codec='aac',
            preset='ultrafast', threads=2, logger=None,
            ffmpeg_params=['-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                           '-profile:v', 'baseline', '-crf', '28']
        )

        sz = os.path.getsize(out)
        logger.info(f"✅ Anime video: {out} ({sz / 1024 / 1024:.1f}MB)")
        return {"success": True, "file_path": out, "file_size": sz, "duration": target_dur}

    def _prepare_dialogue(self, captions, topic, total_dur):
        """Convert caption segments into Cat-Raccoon dialogue turns."""
        if not captions:
            captions = [topic] * 6
        while len(captions) < 6:
            captions.append(captions[-1])
        captions = captions[:6]

        speakers = ["cat", "raccoon", "cat", "raccoon", "cat", "raccoon"]
        emotions = ["surprise", "normal", "normal", "normal", "normal", "surprise"]
        ratios = [0.12, 0.18, 0.18, 0.17, 0.20, 0.15]

        scenes = []
        for i, (cap, sp, emo, r) in enumerate(zip(captions, speakers, emotions, ratios)):
            scenes.append({
                'text': cap,
                'speaker': sp,
                'emotion': emo,
                'dur': total_dur * r,
                'colors': SCENE_COLORS[i % len(SCENE_COLORS)],
                'idx': i,
            })
        return scenes

    def _create_bg(self, idx):
        """Create gradient background for a scene."""
        colors = SCENE_COLORS[idx % len(SCENE_COLORS)]
        bg = np.zeros((self.HEIGHT, self.WIDTH, 3), dtype=np.uint8)
        for y in range(self.HEIGHT):
            r = (y / self.HEIGHT) ** 1.3
            bg[y, :] = [
                int(colors['bg1'][0] + (colors['bg2'][0] - colors['bg1'][0]) * r),
                int(colors['bg1'][1] + (colors['bg2'][1] - colors['bg1'][1]) * r),
                int(colors['bg1'][2] + (colors['bg2'][2] - colors['bg1'][2]) * r),
            ]
        return bg
