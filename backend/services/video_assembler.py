"""
Faceless Video Assembler — AutoShorts-style professional video engine.
Creates YouTube Shorts with:
- Full-screen stock images with Ken Burns zoom/pan
- Professional animated captions (word-by-word highlight)
- Smooth crossfade transitions between scenes
- Background music + voiceover mix
"""
import os
import logging
import asyncio
import random
import math
import numpy as np
from typing import Dict, List, Any
from PIL import Image, ImageDraw, ImageFont, ImageFilter

logger = logging.getLogger(__name__)


class VideoAssembler:
    """Professional faceless video assembler — AutoShorts-style."""

    WIDTH = 1080
    HEIGHT = 1920
    FPS = 24

    # Ken Burns movement types
    KB_ZOOM_IN = "zoom_in"
    KB_ZOOM_OUT = "zoom_out"
    KB_PAN_LEFT = "pan_left"
    KB_PAN_RIGHT = "pan_right"
    KB_PAN_UP = "pan_up"

    def __init__(self):
        self.temp_dir = "/app/backend/temp"
        os.makedirs(self.temp_dir, exist_ok=True)
        self.font_bold = self._find_font("Bold")
        self.font_regular = self._find_font("")
        logger.info("✅ VideoAssembler initialized (Faceless Pro Engine)")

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
            logger.info(f"🎬 Assembling faceless video for '{topic}'...")
            result = await asyncio.wait_for(
                asyncio.to_thread(
                    self._assemble, video_id, video_clips, voiceover_path, caption_segments, topic
                ),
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

    # ───────────────────────────────────────────────────────────────
    #  MAIN ASSEMBLY
    # ───────────────────────────────────────────────────────────────

    def _assemble(self, video_id, video_clips, voiceover_path, caption_segments, topic):
        from moviepy import AudioFileClip, VideoClip, CompositeAudioClip
        from services.music_generator import generate_ambient_track

        # Load voiceover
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
            bgm = bgm.with_effects([MultiplyVolume(factor=0.12)])
            mixed_audio = CompositeAudioClip([voiceover, bgm])
        except Exception as e:
            logger.warning(f"⚠️ BGM mixing failed: {e}, using voiceover only")
            mixed_audio = voiceover

        # ── Load and prepare images ──
        images = self._load_images(video_clips)
        if not images:
            logger.warning("No images available, using gradient fallback")
            images = [self._create_gradient(i) for i in range(6)]

        # ── Prepare scenes ──
        scenes = self._prepare_scenes(caption_segments, images, target_dur)
        logger.info(f"📋 Prepared {len(scenes)} scenes ({target_dur:.1f}s total)")

        # Assign Ken Burns movement to each scene
        kb_types = [self.KB_ZOOM_IN, self.KB_ZOOM_OUT, self.KB_PAN_LEFT,
                     self.KB_PAN_RIGHT, self.KB_PAN_UP]
        random.seed(hash(topic) % 10000)
        for sc in scenes:
            sc['kb_type'] = random.choice(kb_types)

        # Load fonts
        try:
            caption_font = ImageFont.truetype(self.font_bold, 52)
            highlight_font = ImageFont.truetype(self.font_bold, 56)
            small_font = ImageFont.truetype(self.font_bold, 28)
        except Exception:
            caption_font = highlight_font = small_font = ImageFont.load_default()

        CROSSFADE_DUR = 0.4  # seconds

        def make_frame(t):
            # Find current scene
            si = 0
            elapsed = 0.0
            for i, sc in enumerate(scenes):
                if t < elapsed + sc['dur']:
                    si = i
                    break
                elapsed += sc['dur']
            else:
                si = len(scenes) - 1

            sc = scenes[si]
            scene_start = sum(s['dur'] for s in scenes[:si])
            lt = t - scene_start
            prog = lt / sc['dur'] if sc['dur'] > 0 else 0

            # ── Ken Burns on current scene image ──
            frame = self._apply_ken_burns(sc['image'], prog, sc['kb_type'])

            # ── Crossfade transition ──
            if lt < CROSSFADE_DUR and si > 0:
                # Blend with previous scene's last frame
                prev_sc = scenes[si - 1]
                prev_frame = self._apply_ken_burns(prev_sc['image'], 1.0, prev_sc['kb_type'])
                alpha = lt / CROSSFADE_DUR
                frame = (frame.astype(np.float32) * alpha +
                         prev_frame.astype(np.float32) * (1 - alpha)).astype(np.uint8)

            # ── Dark gradient overlay at bottom for caption readability ──
            gradient_h = 500
            for y in range(self.HEIGHT - gradient_h, self.HEIGHT):
                r = (y - (self.HEIGHT - gradient_h)) / gradient_h
                alpha = r * r * 0.75  # Quadratic curve for smooth gradient
                frame[y, :] = (frame[y, :].astype(np.float32) * (1 - alpha)).astype(np.uint8)

            # ── Render caption overlay ──
            img = Image.fromarray(frame)
            draw = ImageDraw.Draw(img, 'RGBA')

            # Animated caption with word-by-word highlight
            self._draw_animated_caption(
                draw, sc['text'], lt, sc['dur'],
                caption_font, highlight_font, prog
            )

            # ── Thin progress bar at top ──
            bar_w = int(self.WIDTH * (t / target_dur))
            draw.rectangle([0, 0, bar_w, 4], fill=(255, 200, 50, 200))

            return np.array(img.convert('RGB'))

        logger.info(f"🎬 Rendering {target_dur:.1f}s faceless video at {self.FPS}fps...")
        video = VideoClip(make_frame, duration=target_dur).with_fps(self.FPS)
        final = video.with_audio(mixed_audio)

        out = os.path.join(self.temp_dir, f"{video_id}_final.mp4")
        final.write_videofile(
            out, fps=self.FPS, codec='libx264', audio_codec='aac',
            preset='ultrafast', threads=2, logger=None,
            ffmpeg_params=['-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                           '-profile:v', 'baseline', '-crf', '23']
        )

        sz = os.path.getsize(out)
        logger.info(f"✅ Faceless video: {out} ({sz / 1024 / 1024:.1f}MB)")
        return {"success": True, "file_path": out, "file_size": sz, "duration": target_dur}

    # ───────────────────────────────────────────────────────────────
    #  IMAGE LOADING & PROCESSING
    # ───────────────────────────────────────────────────────────────

    def _load_images(self, video_clips):
        """Load and prepare images for full-screen display (1080x1920)."""
        images = []
        for clip in video_clips:
            path = clip.get("path", clip) if isinstance(clip, dict) else clip
            try:
                img = Image.open(path).convert('RGB')
                img = self._resize_cover(img, self.WIDTH, self.HEIGHT)
                # Slightly oversized for Ken Burns headroom (115%)
                kb_w = int(self.WIDTH * 1.15)
                kb_h = int(self.HEIGHT * 1.15)
                img_kb = self._resize_cover(Image.open(path).convert('RGB'), kb_w, kb_h)
                images.append(np.array(img_kb))
            except Exception as e:
                logger.warning(f"⚠️ Failed to load image {path}: {e}")
                images.append(self._create_gradient(len(images)))
        return images

    def _resize_cover(self, img, target_w, target_h):
        """Resize image to cover target dimensions (crop excess)."""
        src_w, src_h = img.size
        scale = max(target_w / src_w, target_h / src_h)
        new_w = int(src_w * scale)
        new_h = int(src_h * scale)
        img = img.resize((new_w, new_h), Image.LANCZOS)
        # Center crop
        left = (new_w - target_w) // 2
        top = (new_h - target_h) // 2
        return img.crop((left, top, left + target_w, top + target_h))

    def _create_gradient(self, index):
        """Fallback gradient image."""
        palettes = [
            [(15, 10, 40), (60, 30, 100)],
            [(10, 25, 45), (25, 80, 130)],
            [(35, 15, 10), (120, 60, 25)],
            [(8, 35, 25), (25, 100, 70)],
            [(40, 8, 28), (130, 30, 70)],
            [(12, 12, 30), (50, 50, 120)],
        ]
        kb_w = int(self.WIDTH * 1.15)
        kb_h = int(self.HEIGHT * 1.15)
        c1, c2 = palettes[index % len(palettes)]
        arr = np.zeros((kb_h, kb_w, 3), dtype=np.uint8)
        for y in range(kb_h):
            r = y / kb_h
            arr[y, :] = [int(c1[i] + (c2[i] - c1[i]) * r) for i in range(3)]
        return arr

    # ───────────────────────────────────────────────────────────────
    #  KEN BURNS EFFECT
    # ───────────────────────────────────────────────────────────────

    def _apply_ken_burns(self, img_arr, progress, kb_type):
        """Apply Ken Burns zoom/pan effect to an oversized image.
        
        img_arr: numpy array of oversized image (125% of target)
        progress: 0.0 to 1.0 (how far through the scene)
        kb_type: movement type
        Returns: cropped numpy array at target resolution
        """
        h, w = img_arr.shape[:2]
        tw, th = self.WIDTH, self.HEIGHT

        # Easing function (ease-in-out)
        p = progress
        ep = p * p * (3 - 2 * p)  # Smoothstep

        # Excess pixels available for movement
        ex_w = w - tw
        ex_h = h - th

        if kb_type == self.KB_ZOOM_IN:
            # Start wide, end zoomed in (center)
            scale = 1.0 - ep * 0.2  # 1.0 → 0.8 (progressively smaller crop = zoom in)
            cw = int(tw / scale) if scale > 0 else tw
            ch = int(th / scale) if scale > 0 else th
            cw = min(cw, w)
            ch = min(ch, h)
            x = (w - cw) // 2
            y = (h - ch) // 2

        elif kb_type == self.KB_ZOOM_OUT:
            # Start zoomed in, end wide
            scale = 0.8 + ep * 0.2
            cw = int(tw / scale) if scale > 0 else tw
            ch = int(th / scale) if scale > 0 else th
            cw = min(cw, w)
            ch = min(ch, h)
            x = (w - cw) // 2
            y = (h - ch) // 2

        elif kb_type == self.KB_PAN_LEFT:
            # Pan from right to left
            cw, ch = tw, th
            x = int(ex_w * (1 - ep))
            y = ex_h // 2

        elif kb_type == self.KB_PAN_RIGHT:
            # Pan from left to right
            cw, ch = tw, th
            x = int(ex_w * ep)
            y = ex_h // 2

        elif kb_type == self.KB_PAN_UP:
            # Pan from bottom to top
            cw, ch = tw, th
            x = ex_w // 2
            y = int(ex_h * (1 - ep))

        else:
            cw, ch = tw, th
            x = ex_w // 2
            y = ex_h // 2

        # Clamp
        x = max(0, min(x, w - cw))
        y = max(0, min(y, h - ch))

        cropped = img_arr[y:y + ch, x:x + cw]

        # Resize to target if needed
        if cropped.shape[1] != tw or cropped.shape[0] != th:
            from PIL import Image
            pil_img = Image.fromarray(cropped)
            pil_img = pil_img.resize((tw, th), Image.LANCZOS)
            return np.array(pil_img)

        return cropped

    # ───────────────────────────────────────────────────────────────
    #  ANIMATED CAPTIONS
    # ───────────────────────────────────────────────────────────────

    def _draw_animated_caption(self, draw, text, local_time, scene_dur,
                                caption_font, highlight_font, progress):
        """Draw professional animated captions with word-by-word highlight."""
        if not text or not text.strip():
            return

        words = text.split()
        if not words:
            return

        # Calculate which words are visible and which is highlighted
        # Words reveal progressively, with current word highlighted
        total_words = len(words)
        words_per_second = max(2.0, total_words / (scene_dur * 0.85))

        # Current word index (based on time)
        current_word_idx = int(local_time * words_per_second)
        current_word_idx = min(current_word_idx, total_words - 1)

        # Show a window of 3-5 words around the current word
        WINDOW_SIZE = 4
        window_start = max(0, current_word_idx - 1)
        window_end = min(total_words, window_start + WINDOW_SIZE)

        # Adjust window start if at the end
        if window_end == total_words:
            window_start = max(0, window_end - WINDOW_SIZE)

        visible_words = words[window_start:window_end]
        highlight_idx_in_window = current_word_idx - window_start

        if not visible_words:
            return

        # Caption position (bottom third)
        caption_y = self.HEIGHT - 320

        # Measure total text width to center it
        line_parts = []
        total_width = 0
        for i, word in enumerate(visible_words):
            is_highlight = (i == highlight_idx_in_window)
            font = highlight_font if is_highlight else caption_font
            try:
                bb = draw.textbbox((0, 0), word, font=font)
                w = bb[2] - bb[0]
            except Exception:
                w = len(word) * 30
            line_parts.append({'word': word, 'width': w, 'highlight': is_highlight, 'font': font})
            total_width += w + 18  # 18px spacing

        total_width -= 18  # Remove last space
        start_x = (self.WIDTH - total_width) // 2
        x = start_x

        # Draw background pill behind text
        pill_padding = 20
        pill_h = 75
        draw.rounded_rectangle(
            [start_x - pill_padding, caption_y - 8,
             start_x + total_width + pill_padding, caption_y + pill_h],
            radius=16, fill=(0, 0, 0, 140)
        )

        # Draw each word
        for part in line_parts:
            word = part['word']
            font = part['font']

            if part['highlight']:
                # Highlighted word — bright yellow with glow
                # Glow effect
                for dx, dy in [(-2, -2), (2, -2), (-2, 2), (2, 2), (0, -2), (0, 2), (-2, 0), (2, 0)]:
                    draw.text((x + dx, caption_y + dy + 10), word, font=font,
                              fill=(255, 200, 0, 80))
                # Main text
                draw.text((x, caption_y + 10), word, font=font,
                          fill=(255, 220, 50, 255))
            else:
                # Normal word — white with shadow
                draw.text((x + 2, caption_y + 12), word, font=caption_font,
                          fill=(0, 0, 0, 120))
                draw.text((x, caption_y + 10), word, font=caption_font,
                          fill=(255, 255, 255, 240))

            x += part['width'] + 18

        # Also show a second line with the next group of words (preview)
        next_start = window_end
        next_end = min(total_words, next_start + WINDOW_SIZE)
        if next_start < total_words:
            preview_words = words[next_start:next_end]
            preview_text = ' '.join(preview_words)
            try:
                pbb = draw.textbbox((0, 0), preview_text, font=caption_font)
                pw = pbb[2] - pbb[0]
            except Exception:
                pw = len(preview_text) * 26

            px = (self.WIDTH - pw) // 2
            py = caption_y + pill_h + 12

            # Subtle preview
            draw.text((px + 1, py + 1), preview_text, font=caption_font,
                      fill=(0, 0, 0, 60))
            draw.text((px, py), preview_text, font=caption_font,
                      fill=(255, 255, 255, 100))

    # ───────────────────────────────────────────────────────────────
    #  SCENE PREPARATION
    # ───────────────────────────────────────────────────────────────

    def _prepare_scenes(self, captions, images, total_dur):
        """Distribute captions and images across scenes."""
        if not captions:
            captions = [""] * max(1, len(images))

        # Ensure at least as many scenes as images
        while len(captions) < len(images):
            captions.append(captions[-1] if captions else "")

        # Limit to available images (cycle if fewer images than captions)
        num_scenes = len(captions)
        if num_scenes > 8:
            num_scenes = 8
            captions = captions[:8]

        # Distribute duration evenly
        scene_dur = total_dur / num_scenes

        scenes = []
        for i in range(num_scenes):
            img_idx = i % len(images)
            scenes.append({
                'text': captions[i],
                'image': images[img_idx],
                'dur': scene_dur,
                'idx': i,
            })

        return scenes
