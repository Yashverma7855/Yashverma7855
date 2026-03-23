"""
Background Music Generator — High-quality lo-fi / ambient music.
Uses numpy for synthesis with proper ADSR envelopes, chord progressions,
tape wobble, vinyl crackle, and lo-fi drum patterns.
"""
import os
import numpy as np
import logging

logger = logging.getLogger(__name__)

SAMPLE_RATE = 44100


def generate_ambient_track(duration_seconds: float, style: str = "lofi", output_path: str = None) -> str:
    """Generate a high-quality ambient background music track."""
    logger.info(f"🎵 Generating {style} background music ({duration_seconds:.1f}s)...")

    samples = int(duration_seconds * SAMPLE_RATE)
    t = np.linspace(0, duration_seconds, samples, dtype=np.float64)

    if style == "dramatic":
        audio = _generate_dramatic(t, duration_seconds, samples)
    elif style == "upbeat":
        audio = _generate_upbeat(t, duration_seconds, samples)
    elif style == "mystery":
        audio = _generate_mystery(t, duration_seconds, samples)
    else:
        audio = _generate_lofi(t, duration_seconds, samples)

    # Master processing
    audio = _apply_soft_clip(audio)
    audio = _normalize(audio, 0.75)

    # Fade in/out
    fade_in_s = min(2.0, duration_seconds * 0.1)
    fade_out_s = min(3.0, duration_seconds * 0.15)
    fi = int(fade_in_s * SAMPLE_RATE)
    fo = int(fade_out_s * SAMPLE_RATE)
    audio[:fi] *= np.linspace(0, 1, fi) ** 2
    audio[-fo:] *= np.linspace(1, 0, fo) ** 2

    # Convert to 16-bit WAV
    audio_16 = (audio * 32767).astype(np.int16)

    if output_path is None:
        output_path = os.path.join("/app/backend/temp", f"bgm_{style}_{int(duration_seconds)}s.wav")

    import wave
    with wave.open(output_path, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(audio_16.tobytes())

    logger.info(f"✅ Background music: {output_path} ({os.path.getsize(output_path) / 1024:.0f}KB)")
    return output_path


# ─── Helpers ──────────────────────────────────────────────────────────

def _normalize(audio, peak=0.75):
    mx = np.max(np.abs(audio))
    if mx > 0:
        audio = audio / mx * peak
    return audio


def _apply_soft_clip(audio):
    """Soft saturation to prevent harsh clipping."""
    return np.tanh(audio * 1.2) / 1.2


def _lowpass(audio, cutoff_hz, sr=SAMPLE_RATE):
    """Simple single-pole IIR low-pass filter."""
    rc = 1.0 / (2.0 * np.pi * cutoff_hz)
    dt = 1.0 / sr
    alpha = dt / (rc + dt)
    out = np.zeros_like(audio)
    out[0] = audio[0] * alpha
    for i in range(1, len(audio)):
        out[i] = out[i - 1] + alpha * (audio[i] - out[i - 1])
    return out


def _fast_lowpass(audio, cutoff_hz, sr=SAMPLE_RATE):
    """Vectorized approximation of low-pass filter using convolution."""
    rc = 1.0 / (2.0 * np.pi * cutoff_hz)
    dt = 1.0 / sr
    alpha = dt / (rc + dt)
    # Use scipy if available, otherwise simple moving average
    kernel_size = max(1, int(sr / cutoff_hz / 2))
    kernel = np.ones(kernel_size) / kernel_size
    return np.convolve(audio, kernel, mode='same')


def _adsr_envelope(length, attack=0.01, decay=0.05, sustain=0.7, release=0.3):
    """Generate ADSR envelope."""
    a_len = int(attack * SAMPLE_RATE)
    d_len = int(decay * SAMPLE_RATE)
    r_len = int(release * SAMPLE_RATE)
    s_len = max(0, length - a_len - d_len - r_len)

    attack_env = np.linspace(0, 1, a_len) if a_len > 0 else np.array([])
    decay_env = np.linspace(1, sustain, d_len) if d_len > 0 else np.array([])
    sustain_env = np.full(s_len, sustain) if s_len > 0 else np.array([])
    release_env = np.linspace(sustain, 0, r_len) if r_len > 0 else np.array([])

    env = np.concatenate([attack_env, decay_env, sustain_env, release_env])
    # Pad or trim to exact length
    if len(env) < length:
        env = np.pad(env, (0, length - len(env)))
    return env[:length]


def _piano_tone(freq, duration_s, volume=0.1):
    """Generate a piano-like tone with harmonics and ADSR envelope."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0, duration_s, n, dtype=np.float64)

    # Fundamental + harmonics (decreasing amplitude simulates piano)
    tone = np.zeros(n, dtype=np.float64)
    harmonics = [1.0, 0.5, 0.25, 0.12, 0.06, 0.03]
    for i, amp in enumerate(harmonics):
        h_freq = freq * (i + 1)
        if h_freq > 8000:
            break
        # Slight detuning for warmth
        detune = 1.0 + np.random.uniform(-0.001, 0.001)
        tone += amp * np.sin(2 * np.pi * h_freq * detune * t)

    # ADSR envelope — piano-like (fast attack, medium decay, sustain, release)
    env = _adsr_envelope(n, attack=0.005, decay=0.3, sustain=0.4, release=0.5)
    tone *= env * volume

    return tone


def _pad_tone(freq, duration_s, volume=0.08):
    """Generate a warm pad tone (slow attack, sustained)."""
    n = int(duration_s * SAMPLE_RATE)
    t = np.linspace(0, duration_s, n, dtype=np.float64)

    # Use fewer harmonics for smoother pad sound
    tone = np.zeros(n, dtype=np.float64)
    tone += np.sin(2 * np.pi * freq * t)
    tone += 0.5 * np.sin(2 * np.pi * freq * 2.01 * t)  # Slight detune
    tone += 0.25 * np.sin(2 * np.pi * freq * 3.0 * t)

    # Slow vibrato for analog warmth
    vibrato = np.sin(2 * np.pi * 0.2 * t) * 0.003 * freq
    tone += 0.3 * np.sin(2 * np.pi * (freq + vibrato) * t)

    # Slow ADSR — pad-like
    env = _adsr_envelope(n, attack=0.5, decay=0.2, sustain=0.7, release=1.0)
    tone *= env * volume

    return tone


def _kick(t_start, audio, bpm_period=0.5):
    """Add a lo-fi kick drum hit at position t_start."""
    dur = 0.12
    n = int(dur * SAMPLE_RATE)
    idx = int(t_start * SAMPLE_RATE)
    if idx + n > len(audio):
        n = len(audio) - idx
    if n <= 0:
        return

    kt = np.linspace(0, dur, n, dtype=np.float64)
    # Pitch-dropping sine wave
    freq_sweep = 150 * np.exp(-kt * 30) + 40
    phase = np.cumsum(2 * np.pi * freq_sweep / SAMPLE_RATE)
    kick_wave = 0.25 * np.sin(phase) * np.exp(-kt * 18)

    audio[idx:idx + n] += kick_wave


def _hihat(t_start, audio, open_hat=False):
    """Add a hi-hat (noise burst) at position t_start."""
    dur = 0.08 if not open_hat else 0.2
    n = int(dur * SAMPLE_RATE)
    idx = int(t_start * SAMPLE_RATE)
    if idx + n > len(audio):
        n = len(audio) - idx
    if n <= 0:
        return

    ht = np.linspace(0, dur, n, dtype=np.float64)
    noise = np.random.randn(n)
    env = np.exp(-ht * (25 if not open_hat else 8))
    hat_wave = 0.06 * noise * env

    audio[idx:idx + n] += hat_wave


def _vinyl_crackle(samples, intensity=0.008):
    """Generate subtle vinyl crackle noise."""
    crackle = np.zeros(samples, dtype=np.float64)
    # Random pops
    n_pops = int(samples / SAMPLE_RATE * 15)  # ~15 pops per second
    for _ in range(n_pops):
        pos = np.random.randint(0, samples - 100)
        pop_len = np.random.randint(5, 50)
        pop = np.random.randn(pop_len) * intensity * np.exp(-np.linspace(0, 3, pop_len))
        end = min(pos + pop_len, samples)
        crackle[pos:end] += pop[:end - pos]

    # Very subtle background hiss
    crackle += np.random.randn(samples) * intensity * 0.15

    return crackle


def _tape_wobble(audio, rate=0.3, depth=0.002):
    """Apply subtle tape wobble effect (pitch/timing variation)."""
    n = len(audio)
    t = np.linspace(0, n / SAMPLE_RATE, n, dtype=np.float64)
    # Slow modulation
    mod = depth * np.sin(2 * np.pi * rate * t + np.random.uniform(0, 2 * np.pi))
    mod += depth * 0.5 * np.sin(2 * np.pi * rate * 0.7 * t + 1.3)

    # Apply as time-stretching (interpolation)
    indices = np.arange(n, dtype=np.float64) + mod * SAMPLE_RATE
    indices = np.clip(indices, 0, n - 1)
    return np.interp(np.arange(n), np.arange(n), audio)


# ─── Styles ───────────────────────────────────────────────────────────

def _generate_lofi(t, duration, samples):
    """Warm lo-fi beats — jazzy chords, soft drums, tape character."""
    audio = np.zeros(samples, dtype=np.float64)

    bpm = 72
    beat_s = 60.0 / bpm
    bar_s = beat_s * 4

    # ── Chord progression (jazzy lo-fi) ──
    # Cmaj7 → Am7 → Dm7 → G7 (classic ii-V-I progression)
    chords = [
        [261.63, 329.63, 392.00, 493.88],   # Cmaj7
        [220.00, 261.63, 329.63, 392.00],   # Am7
        [293.66, 349.23, 440.00, 523.25],   # Dm7
        [196.00, 246.94, 293.66, 349.23],   # G7
    ]

    # Warm pad layer
    bar_idx = 0
    current_time = 0.0
    while current_time < duration:
        chord = chords[bar_idx % len(chords)]
        bar_dur = min(bar_s, duration - current_time)
        n_bar = int(bar_dur * SAMPLE_RATE)
        start_idx = int(current_time * SAMPLE_RATE)
        end_idx = min(start_idx + n_bar, samples)

        for freq in chord:
            # Lower octave pad
            pad = _pad_tone(freq / 2, bar_dur, volume=0.04)
            pad_len = min(len(pad), end_idx - start_idx)
            audio[start_idx:start_idx + pad_len] += pad[:pad_len]

        bar_idx += 1
        current_time += bar_s

    # ── Piano notes (arpeggiated chords) ──
    bar_idx = 0
    current_time = 0.0
    while current_time < duration:
        chord = chords[bar_idx % len(chords)]
        # Play chord tones on beats with slight swing
        for beat in range(8):  # 8th notes
            swing = 0.02 if beat % 2 == 1 else 0.0  # Subtle swing
            note_time = current_time + beat * (beat_s / 2) + swing

            if note_time >= duration:
                break

            # Pick a note from the chord (arpeggio pattern)
            note_idx = beat % len(chord)
            freq = chord[note_idx]

            # Occasional skip for groove
            if np.random.random() < 0.2:
                continue

            note = _piano_tone(freq, 0.8, volume=0.07)
            start_idx = int(note_time * SAMPLE_RATE)
            end_idx = min(start_idx + len(note), samples)
            note_len = end_idx - start_idx
            if note_len > 0:
                audio[start_idx:end_idx] += note[:note_len]

        bar_idx += 1
        current_time += bar_s

    # ── Sub bass ──
    bar_idx = 0
    current_time = 0.0
    bass_roots = [65.41, 55.0, 73.42, 49.0]  # C2, A1, D2, G1
    while current_time < duration:
        root = bass_roots[bar_idx % len(bass_roots)]
        n_bar = int(min(bar_s, duration - current_time) * SAMPLE_RATE)
        start_idx = int(current_time * SAMPLE_RATE)
        end_idx = min(start_idx + n_bar, samples)
        bt = np.linspace(0, bar_s, end_idx - start_idx, dtype=np.float64)
        bass = 0.08 * np.sin(2 * np.pi * root * bt)
        bass *= _adsr_envelope(len(bass), attack=0.01, decay=0.2, sustain=0.5, release=0.5)
        audio[start_idx:end_idx] += bass

        bar_idx += 1
        current_time += bar_s

    # ── Drums (subtle lo-fi pattern) ──
    # Pattern: kick on 1 and 3, snare/hat on 2 and 4, ghost hats on 8ths
    current_time = 0.0
    while current_time < duration:
        for beat in range(4):
            bt = current_time + beat * beat_s
            if bt >= duration:
                break

            if beat == 0 or beat == 2:
                _kick(bt, audio)
            if beat == 1 or beat == 3:
                _hihat(bt, audio, open_hat=(beat == 3))

            # Ghost hi-hats on the "and"
            ghost_t = bt + beat_s / 2
            if ghost_t < duration and np.random.random() < 0.7:
                _hihat(ghost_t, audio)

        current_time += bar_s

    # ── Lo-fi character ──
    audio += _vinyl_crackle(samples, intensity=0.006)
    audio = _tape_wobble(audio, rate=0.25, depth=0.001)

    # Simple lo-fi filter (roll off highs)
    audio = _fast_lowpass(audio, 3500)

    return audio


def _generate_dramatic(t, duration, samples):
    """Cinematic tension builder with evolving drone."""
    audio = np.zeros(samples, dtype=np.float64)

    # Deep drone on C minor
    drone_freqs = [65.41, 77.78, 98.0]  # C2, Eb2, G2
    for freq in drone_freqs:
        # Slow swell
        swell = 0.3 + 0.7 * (t / duration) ** 0.7
        vibrato = np.sin(2 * np.pi * 0.15 * t) * 1.5
        tone = 0.06 * np.sin(2 * np.pi * (freq + vibrato) * t) * swell
        # Add harmonics
        tone += 0.03 * np.sin(2 * np.pi * freq * 2.01 * t) * swell
        audio += tone

    # Rising tension sweep
    sweep_freq = 80 + (t / duration) ** 2 * 300
    audio += 0.04 * np.sin(2 * np.pi * np.cumsum(sweep_freq) / SAMPLE_RATE)

    # Deep sub pulse
    pulse_rate = 0.4 + (t / duration) * 0.3
    pulse = (np.sin(2 * np.pi * pulse_rate * t) ** 2)
    audio += 0.06 * np.sin(2 * np.pi * 40 * t) * pulse

    # Ethereal high pad (slow shimmer)
    shimmer = np.sin(2 * np.pi * 0.1 * t) * 0.5 + 0.5
    audio += 0.02 * np.sin(2 * np.pi * 784 * t) * shimmer * (t / duration)

    # Impact hits on bar boundaries
    bpm = 60
    bar_s = 60.0 / bpm * 4
    current_time = bar_s
    while current_time < duration:
        idx = int(current_time * SAMPLE_RATE)
        hit_len = int(0.5 * SAMPLE_RATE)
        end = min(idx + hit_len, samples)
        if idx < samples:
            ht = np.linspace(0, 0.5, end - idx)
            hit = 0.15 * np.sin(2 * np.pi * 50 * ht) * np.exp(-ht * 6)
            audio[idx:end] += hit
        current_time += bar_s

    audio += _vinyl_crackle(samples, intensity=0.004)
    audio = _fast_lowpass(audio, 4000)

    return audio


def _generate_upbeat(t, duration, samples):
    """Energetic feel-good beat."""
    audio = np.zeros(samples, dtype=np.float64)

    bpm = 110
    beat_s = 60.0 / bpm
    bar_s = beat_s * 4

    # Major chord progression: C → G → Am → F
    chords = [
        [261.63, 329.63, 392.00],   # C
        [196.00, 246.94, 293.66],   # G
        [220.00, 261.63, 329.63],   # Am
        [174.61, 220.00, 261.63],   # F
    ]
    bass_roots = [130.81, 98.0, 110.0, 87.31]

    # Chord pads
    bar_idx = 0
    current_time = 0.0
    while current_time < duration:
        chord = chords[bar_idx % len(chords)]
        n_bar = int(min(bar_s, duration - current_time) * SAMPLE_RATE)
        start_idx = int(current_time * SAMPLE_RATE)
        end_idx = min(start_idx + n_bar, samples)

        for freq in chord:
            pad = _pad_tone(freq, min(bar_s, duration - current_time), volume=0.04)
            pad_len = min(len(pad), end_idx - start_idx)
            audio[start_idx:start_idx + pad_len] += pad[:pad_len]

        # Bass
        root = bass_roots[bar_idx % len(bass_roots)]
        bt = np.linspace(0, bar_s, end_idx - start_idx, dtype=np.float64)
        bass = 0.1 * np.sin(2 * np.pi * root * bt)
        bass *= _adsr_envelope(len(bass), attack=0.005, decay=0.1, sustain=0.6, release=0.3)
        audio[start_idx:end_idx] += bass

        bar_idx += 1
        current_time += bar_s

    # Arpeggiated synth
    bar_idx = 0
    current_time = 0.0
    while current_time < duration:
        chord = chords[bar_idx % len(chords)]
        for beat in range(8):
            note_time = current_time + beat * (beat_s / 2)
            if note_time >= duration:
                break
            freq = chord[beat % len(chord)] * 2  # Octave up
            note = _piano_tone(freq, 0.3, volume=0.05)
            start_idx = int(note_time * SAMPLE_RATE)
            end_idx = min(start_idx + len(note), samples)
            note_len = end_idx - start_idx
            if note_len > 0:
                audio[start_idx:end_idx] += note[:note_len]

        bar_idx += 1
        current_time += bar_s

    # Drums
    current_time = 0.0
    while current_time < duration:
        for beat in range(4):
            bt = current_time + beat * beat_s
            if bt >= duration:
                break
            if beat == 0 or beat == 2:
                _kick(bt, audio)
            _hihat(bt, audio, open_hat=(beat == 3))
            if beat == 1 or beat == 3:
                # Snare-ish noise
                idx = int(bt * SAMPLE_RATE)
                snr_len = int(0.08 * SAMPLE_RATE)
                end = min(idx + snr_len, samples)
                if idx < samples:
                    st = np.linspace(0, 0.08, end - idx)
                    snare = 0.08 * np.random.randn(end - idx) * np.exp(-st * 20)
                    snare += 0.06 * np.sin(2 * np.pi * 200 * st) * np.exp(-st * 30)
                    audio[idx:end] += snare
            # Off-beat hats
            ghost_t = bt + beat_s / 2
            if ghost_t < duration:
                _hihat(ghost_t, audio)

        current_time += bar_s

    audio = _fast_lowpass(audio, 5000)
    return audio


def _generate_mystery(t, duration, samples):
    """Dark, suspenseful atmosphere."""
    audio = np.zeros(samples, dtype=np.float64)

    # A minor drone with tritone tension
    drone_freqs = [110.0, 130.81, 164.81]  # Am chord
    for freq in drone_freqs:
        wobble = np.sin(2 * np.pi * 0.12 * t) * 2
        tone = 0.06 * np.sin(2 * np.pi * (freq + wobble) * t)
        tone += 0.03 * np.sin(2 * np.pi * freq * 2.005 * t)  # Detuned octave
        audio += tone

    # Tritone tension (augmented)
    tension = 0.03 * np.sin(2 * np.pi * 155.56 * t)  # Eb3 (tritone of A)
    tension *= np.sin(2 * np.pi * 0.08 * t) * 0.5 + 0.5  # Slow fade in/out
    audio += tension

    # Eerie high-pitched whistle
    whistle_freq = 880 + np.sin(2 * np.pi * 0.05 * t) * 50
    tremolo = (np.sin(2 * np.pi * 2.0 * t) * 0.5 + 0.5) ** 2
    audio += 0.015 * np.sin(2 * np.pi * np.cumsum(whistle_freq) / SAMPLE_RATE) * tremolo

    # Sub bass pulse every 2 bars
    pulse_interval = 60.0 / 65 * 8  # ~7.4s
    current_time = 0.0
    while current_time < duration:
        idx = int(current_time * SAMPLE_RATE)
        pulse_dur = 4.0
        n_pulse = int(min(pulse_dur, duration - current_time) * SAMPLE_RATE)
        end = min(idx + n_pulse, samples)
        if idx < samples:
            pt = np.linspace(0, pulse_dur, end - idx, dtype=np.float64)
            swell = pt / pulse_dur  # Rising swell
            pulse = 0.07 * np.sin(2 * np.pi * 55 * pt) * (swell ** 2)
            audio[idx:end] += pulse
        current_time += pulse_interval

    # Reversed reverb swells (creepy effect)
    swell_interval = 6.0
    current_time = 2.0
    while current_time < duration:
        idx = int(current_time * SAMPLE_RATE)
        sw_dur = min(3.0, duration - current_time)
        n_sw = int(sw_dur * SAMPLE_RATE)
        end = min(idx + n_sw, samples)
        if idx < samples and end > idx:
            st = np.linspace(0, sw_dur, end - idx, dtype=np.float64)
            reversed_env = (st / sw_dur) ** 4  # Exponential rise
            swell = 0.04 * np.sin(2 * np.pi * 220 * st) * reversed_env
            audio[idx:end] += swell
        current_time += swell_interval

    audio += _vinyl_crackle(samples, intensity=0.005)
    audio = _fast_lowpass(audio, 3000)

    return audio
