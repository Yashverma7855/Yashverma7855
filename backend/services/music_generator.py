"""
Background Music Generator — Creates ambient lo-fi music tracks programmatically.
100% free, no API needed. Uses numpy to generate pleasant ambient tones.
"""
import os
import numpy as np
import logging

logger = logging.getLogger(__name__)

SAMPLE_RATE = 44100


def generate_ambient_track(duration_seconds: float, style: str = "lofi", output_path: str = None) -> str:
    """
    Generate an ambient background music track.
    
    Styles:
    - "lofi": Warm, chill lo-fi beats vibe
    - "dramatic": Cinematic tension builder
    - "upbeat": Energetic, fast-paced
    - "mystery": Dark, suspenseful
    """
    logger.info(f"🎵 Generating {style} background music ({duration_seconds:.1f}s)...")
    
    samples = int(duration_seconds * SAMPLE_RATE)
    t = np.linspace(0, duration_seconds, samples, dtype=np.float32)
    
    if style == "dramatic":
        audio = _generate_dramatic(t, duration_seconds)
    elif style == "upbeat":
        audio = _generate_upbeat(t, duration_seconds)
    elif style == "mystery":
        audio = _generate_mystery(t, duration_seconds)
    else:  # lofi default
        audio = _generate_lofi(t, duration_seconds)
    
    # Normalize to prevent clipping
    max_val = np.max(np.abs(audio))
    if max_val > 0:
        audio = audio / max_val * 0.7
    
    # Fade in/out (2 seconds each)
    fade_samples = int(2.0 * SAMPLE_RATE)
    fade_in = np.linspace(0, 1, min(fade_samples, len(audio)))
    fade_out = np.linspace(1, 0, min(fade_samples, len(audio)))
    audio[:len(fade_in)] *= fade_in
    audio[-len(fade_out):] *= fade_out
    
    # Convert to 16-bit PCM
    audio_16bit = (audio * 32767).astype(np.int16)
    
    # Save as WAV
    if output_path is None:
        output_path = os.path.join("/app/backend/temp", f"bgm_{style}_{int(duration_seconds)}s.wav")
    
    import wave
    with wave.open(output_path, 'w') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(audio_16bit.tobytes())
    
    logger.info(f"✅ Background music: {output_path} ({os.path.getsize(output_path) / 1024:.0f}KB)")
    return output_path


def _generate_lofi(t, duration):
    """Warm, chill lo-fi ambient — perfect for educational content."""
    audio = np.zeros_like(t)
    
    # Warm pad (C major chord: C4, E4, G4)
    freqs = [261.63, 329.63, 392.00]
    for f in freqs:
        # Slow vibrato for warmth
        vibrato = np.sin(2 * np.pi * 0.3 * t) * 2
        audio += 0.12 * np.sin(2 * np.pi * (f + vibrato) * t)
    
    # Sub bass (C2) — deep warmth
    audio += 0.08 * np.sin(2 * np.pi * 65.41 * t)
    
    # Gentle high pad (octave up, very soft)
    audio += 0.04 * np.sin(2 * np.pi * 523.25 * t) * np.sin(2 * np.pi * 0.1 * t)
    
    # Subtle rhythm — soft kick every 2 beats
    bpm = 70
    beat_period = 60.0 / bpm
    for beat_time in np.arange(0, duration, beat_period):
        idx_start = int(beat_time * SAMPLE_RATE)
        idx_end = min(idx_start + int(0.1 * SAMPLE_RATE), len(audio))
        if idx_start < len(audio):
            kick_t = np.linspace(0, 0.1, idx_end - idx_start)
            kick = 0.15 * np.sin(2 * np.pi * 60 * kick_t) * np.exp(-kick_t * 30)
            audio[idx_start:idx_end] += kick
    
    return audio


def _generate_dramatic(t, duration):
    """Cinematic tension — builds anticipation."""
    audio = np.zeros_like(t)
    
    # Low drone (Cm: C3, Eb3, G3)
    freqs = [130.81, 155.56, 196.00]
    for f in freqs:
        # Slow swell
        swell = 0.5 + 0.5 * np.sin(2 * np.pi * (1 / duration) * t)
        audio += 0.1 * np.sin(2 * np.pi * f * t) * swell
    
    # Rising tension tone
    rise_freq = 100 + (t / duration) * 200
    audio += 0.06 * np.sin(2 * np.pi * rise_freq * t)
    
    # Deep sub bass pulse
    pulse = np.sin(2 * np.pi * 0.5 * t) ** 2
    audio += 0.08 * np.sin(2 * np.pi * 55 * t) * pulse
    
    # High string shimmer
    audio += 0.03 * np.sin(2 * np.pi * 880 * t) * np.sin(2 * np.pi * 0.2 * t)
    
    return audio


def _generate_upbeat(t, duration):
    """Energetic, fast-paced — for exciting reveals."""
    audio = np.zeros_like(t)
    
    # Major chord pad (C, E, G, high C)
    for f in [261.63, 329.63, 392.00, 523.25]:
        audio += 0.08 * np.sin(2 * np.pi * f * t)
    
    # Fast arpeggiated pattern
    bpm = 120
    note_period = 60.0 / bpm / 2  # 8th notes
    arp_notes = [261.63, 329.63, 392.00, 523.25, 392.00, 329.63]
    
    for i, beat_time in enumerate(np.arange(0, duration, note_period)):
        freq = arp_notes[i % len(arp_notes)]
        idx_start = int(beat_time * SAMPLE_RATE)
        idx_end = min(idx_start + int(note_period * SAMPLE_RATE * 0.8), len(audio))
        if idx_start < len(audio):
            note_t = np.linspace(0, note_period * 0.8, idx_end - idx_start)
            note = 0.06 * np.sin(2 * np.pi * freq * note_t) * np.exp(-note_t * 5)
            audio[idx_start:idx_end] += note
    
    # Punchy bass on every beat
    beat_period = 60.0 / bpm
    for beat_time in np.arange(0, duration, beat_period):
        idx_start = int(beat_time * SAMPLE_RATE)
        idx_end = min(idx_start + int(0.15 * SAMPLE_RATE), len(audio))
        if idx_start < len(audio):
            kick_t = np.linspace(0, 0.15, idx_end - idx_start)
            kick = 0.12 * np.sin(2 * np.pi * 80 * kick_t) * np.exp(-kick_t * 20)
            audio[idx_start:idx_end] += kick
    
    return audio


def _generate_mystery(t, duration):
    """Dark, suspenseful — for mind-blowing facts."""
    audio = np.zeros_like(t)
    
    # Minor chord drone (Am: A2, C3, E3)
    for f in [110.0, 130.81, 164.81]:
        wobble = np.sin(2 * np.pi * 0.15 * t) * 3
        audio += 0.1 * np.sin(2 * np.pi * (f + wobble) * t)
    
    # Eerie high tone with slow tremolo
    tremolo = 0.5 + 0.5 * np.sin(2 * np.pi * 1.5 * t)
    audio += 0.04 * np.sin(2 * np.pi * 740 * t) * tremolo
    
    # Sub bass pulse
    pulse = (np.sin(2 * np.pi * 0.3 * t) > 0.5).astype(np.float32) * 0.3
    audio += 0.06 * np.sin(2 * np.pi * 55 * t) * pulse
    
    # Reverse-sounding swell every 8 seconds
    for start in np.arange(0, duration, 8):
        idx_start = int(start * SAMPLE_RATE)
        swell_dur = min(4.0, duration - start)
        idx_end = min(idx_start + int(swell_dur * SAMPLE_RATE), len(audio))
        if idx_start < len(audio):
            swell_t = np.linspace(0, 1, idx_end - idx_start)
            swell = swell_t ** 3  # Exponential swell
            audio[idx_start:idx_end] += 0.05 * np.sin(2 * np.pi * 220 * np.linspace(0, swell_dur, idx_end - idx_start)) * swell
    
    return audio
