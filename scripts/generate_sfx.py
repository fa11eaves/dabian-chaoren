"""
Authentic 4399 Doodieman Wet/Bubbly Cartoon Foley SFX Generator (numpy + wave).
Uses resonant biquad bandpass/formant filtering, chaotic flutter pulse trains,
liquid bubble-pop chirps, and pressurized wet spray noise to recreate that
unmistakable hilarious classic 'wet splattery diarrhea / squelchy splat' Flash vibe!
"""
import math
import os
import wave
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SFX_DIR = os.path.join(PROJECT_ROOT, "assets", "sfx")
SR = 44100


def save_wav(name: str, samples: np.ndarray, gain: float = 0.88):
    samples = np.asarray(samples, dtype=np.float64)
    # Remove DC offset
    samples = samples - np.mean(samples)
    peak = np.max(np.abs(samples))
    if peak > 1e-6:
        samples = samples / peak * gain
    # Gentle fade-in/out to prevent clicks
    fade = min(int(0.004 * SR), len(samples) // 8)
    if fade > 1:
        samples[:fade] *= np.linspace(0.0, 1.0, fade)
        samples[-fade:] *= np.linspace(1.0, 0.0, fade)
    pcm = np.clip(samples * 32767.0, -32768, 32767).astype(np.int16)
    path = os.path.join(SFX_DIR, f"{name}.wav")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    rms = float(np.sqrt(np.mean(samples * samples)))
    print(f"Generated {name}.wav ({len(samples)/SR:.2f}s, rms={rms:.3f})")


def biquad_filter(x: np.ndarray, f0: float, q: float, mode: str = "bandpass") -> np.ndarray:
    """Crisp 2nd-order IIR biquad filter (bandpass / lowpass / highpass) for wet formant sculpting."""
    w0 = 2.0 * math.pi * max(20.0, min(f0, SR * 0.45)) / SR
    cw = math.cos(w0)
    sw = math.sin(w0)
    alpha = sw / (2.0 * max(0.1, q))

    if mode == "bandpass":
        b0, b1, b2 = alpha, 0.0, -alpha
    elif mode == "lowpass":
        b0, b1, b2 = (1.0 - cw) * 0.5, 1.0 - cw, (1.0 - cw) * 0.5
    else:  # highpass
        b0, b1, b2 = (1.0 + cw) * 0.5, -(1.0 + cw), (1.0 + cw) * 0.5

    a0 = 1.0 + alpha
    a1 = -2.0 * cw
    a2 = 1.0 - alpha
    b0 /= a0; b1 /= a0; b2 /= a0
    a1 /= a0; a2 /= a0

    out = np.empty_like(x)
    x1 = x2 = y1 = y2 = 0.0
    for i in range(len(x)):
        xi = float(x[i])
        yi = b0 * xi + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1 = x1, xi
        y2, y1 = y1, yi
        out[i] = yi
    return out


def add_wet_bubbles(buf: np.ndarray, rng: np.random.Generator, count: int, t0: float, t1: float,
                    f_start_range=(160, 480), f_end_range=(550, 1450), amp_range=(0.25, 0.65)):
    """Overlay dozens of rapid juicy liquid bubble pops ('咕噜啵唧') for authentic wet texture."""
    n = len(buf)
    for _ in range(count):
        pos = int(rng.uniform(t0, max(t0 + 0.01, t1)) * SR)
        dur = rng.uniform(0.014, 0.042)
        L = min(int(dur * SR), n - pos)
        if L <= 16:
            continue
        t = np.linspace(0.0, L / SR, L, endpoint=False)
        f_a = rng.uniform(*f_start_range)
        f_b = rng.uniform(*f_end_range)
        # Pitch glides exponentially up (classic bubble pop!) or squelches down
        if rng.random() < 0.72:
            f_inst = f_a + (f_b - f_a) * (t / dur) ** 1.6
        else:
            f_inst = f_b * np.exp(-t / (dur * 0.45)) + f_a * 0.5
        phase = 2.0 * np.pi * np.cumsum(f_inst) / SR
        env = np.sin(np.pi * t / dur) ** 1.2 * np.exp(-t * 18.0)
        amp = rng.uniform(*amp_range)
        buf[pos:pos + L] += (np.sin(phase) + 0.35 * np.sin(2.0 * phase)) * env * amp


def synth_wet_diarrhea_burst(dur: float, seed: int, f_base: float = 78.0, flutter_hz: float = 24.0,
                             wetness: float = 1.0, pressure: float = 1.0) -> np.ndarray:
    """
    Core authentic 4399 Doodieman wet diarrhea sound engine:
    Layer 1: Asymmetric glottal/flap buzz with chaotic pitch wobble & choppy stutter gaps
    Layer 2: Resonant wet cavity formants (340Hz + 820Hz + 1650Hz)
    Layer 3: High-pressure wet spray hiss synchronized to flutter bursts
    Layer 4: Dense cluster of juicy liquid bubble pops & trailing squelch droplets
    """
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False)

    # 1. Chaotic pitch wobble + downward sighing pressure curve
    wobble = (
        0.24 * np.sin(2 * np.pi * rng.uniform(7.5, 13.0) * t + rng.uniform(0, 6.28))
        + 0.16 * np.sin(2 * np.pi * rng.uniform(17.0, 29.0) * t + rng.uniform(0, 6.28))
    )
    f0 = (f_base * (1.18 * np.exp(-t / (dur * 0.85)) + 0.45)) * (1.0 + wobble)
    f0 = np.clip(f0, 32.0, 220.0)
    phase = 2.0 * np.pi * np.cumsum(f0) / SR

    # Asymmetric lip-flap pulse wave (rich buzzy harmonics, much more realistic than sine!)
    saw = ((phase / (2.0 * np.pi)) % 1.0) * 2.0 - 1.0
    flap = np.tanh(3.2 * (saw + 0.55 * np.sin(phase) - 0.35 * np.sin(2.0 * phase)))

    # Irregular wet sputtering flutter envelope (stuttering "噗-噜-噜-嗤!")
    flut = (
        0.55
        + 0.45 * np.sin(2 * np.pi * flutter_hz * t + 0.8 * np.sin(2 * np.pi * 6.5 * t))
        + 0.25 * np.sin(2 * np.pi * (flutter_hz * 1.63) * t + rng.uniform(0, 6.28))
    )
    flut = np.clip(flut, 0.08, 1.35) ** 1.35

    env = np.minimum(t / 0.012, 1.0) * np.minimum((dur - t) / (dur * 0.22), 1.0) ** 0.85

    # 2. Pass flap through resonant wet formants (throat/mud cavity sound)
    body_low = biquad_filter(flap * flut, rng.uniform(220, 340), 1.8, "bandpass") * 1.35
    body_mid = biquad_filter(flap * flut, rng.uniform(680, 960), 2.4, "bandpass") * 1.15
    body_squelch = biquad_filter(flap * flut, rng.uniform(1350, 1950), 2.8, "bandpass") * (0.75 * wetness)

    # 3. High-pressure wet spray noise ("噗嗤哧——") modulated by the exact flutter envelope!
    white = rng.standard_normal(n)
    spray_mid = biquad_filter(white, 1500.0, 1.2, "bandpass") * (0.85 * wetness * pressure)
    spray_hi = biquad_filter(white, 3400.0, 1.5, "bandpass") * (0.55 * wetness * pressure)
    spray = (spray_mid + spray_hi) * (flut ** 1.1) * np.exp(-t * 1.2)

    mix = (body_low + body_mid + body_squelch + spray) * env

    # 4. Juicy dense wet bubble pops ("咕噜噗滋啵唧") throughout the burst + wet trailing tail!
    bubble_count = max(12, int(dur * 68 * wetness))
    add_wet_bubbles(mix, rng, bubble_count, 0.01, dur * 0.92, (140, 420), (520, 1550), (0.22 * wetness, 0.58 * wetness))
    # Wet trailing droplets right at the end
    add_wet_bubbles(mix, rng, max(4, int(8 * wetness)), dur * 0.65, dur * 0.96, (260, 620), (850, 1900), (0.18 * wetness, 0.42 * wetness))

    return np.tanh(mix * 1.35)


def synth_wet_splat(dur: float, seed: int, heavy: bool = False) -> np.ndarray:
    """
    Authentic juicy wet sloppy splat impact ("啪叽！噗滋咕噜！"):
    - Initial wet slap thud
    - Squishy mid-frequency mud spread
    - Burst of wet liquid spatter droplets radiating after impact
    """
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False)

    # 1. Heavy wet meaty slap transient
    slap_f = (260.0 if not heavy else 185.0) * np.exp(-t * 28.0) + 52.0
    slap = np.sin(2.0 * np.pi * np.cumsum(slap_f) / SR) * np.exp(-t * (16.0 if not heavy else 11.0))

    # 2. Wet sticky squelch burst (filtered noise + rapid flutter)
    white = rng.standard_normal(n)
    squish_env = np.exp(-t * (11.5 if not heavy else 7.5)) * (0.65 + 0.45 * np.sin(2 * np.pi * rng.uniform(38, 62) * t))
    squish_mid = biquad_filter(white, rng.uniform(750, 1150), 2.0, "bandpass") * squish_env * 1.5
    squish_wet = biquad_filter(white, rng.uniform(2200, 3200), 1.6, "bandpass") * np.exp(-t * 16.0) * 1.1

    mix = slap * 0.95 + squish_mid + squish_wet

    # 3. Immediate squelchy bubble pop + trailing wall splatter droplets!
    add_wet_bubbles(mix, rng, 14 if not heavy else 24, 0.005, dur * 0.72, (160, 520), (680, 1850), (0.32, 0.72))
    # Trailing tiny drips hitting the floor/wall ("啪嗒嗒")
    add_wet_bubbles(mix, rng, 7 if not heavy else 12, dur * 0.35, dur * 0.92, (320, 750), (1100, 2300), (0.14, 0.34))

    return np.tanh(mix * 1.4)


def gen_all_wet_fart_pops():
    # Primary + 4 hilarious wet diarrhea variations!
    configs = [
        ("fart_pop",   0.36, 101, 76.0, 25.0, 1.15, 1.1),
        ("fart_pop_1", 0.30, 102, 88.0, 30.0, 1.25, 1.15),  # sharp bubbly "噗滋!"
        ("fart_pop_2", 0.44, 103, 64.0, 19.0, 1.35, 1.05),  # sloppy wet "噗噜噜咕!"
        ("fart_pop_3", 0.34, 104, 96.0, 34.0, 1.20, 1.25),  # pressurized "噗嗤!"
        ("fart_pop_4", 0.48, 105, 58.0, 22.0, 1.45, 1.10),  # mega-wet double gurgle!
    ]
    for name, dur, seed, fb, fl, wet, pres in configs:
        save_wav(name, synth_wet_diarrhea_burst(dur, seed, fb, fl, wet, pres), gain=0.90)


def gen_all_wet_rockets():
    # Sustained roaring wet diarrhea jetstream!
    for name, dur, seed, fb, fl in [
        ("fart_rocket",   0.85, 201, 72.0, 26.0),
        ("fart_rocket_1", 0.92, 202, 62.0, 21.0),
        ("fart_rocket_2", 0.78, 203, 84.0, 31.0),
    ]:
        sig = synth_wet_diarrhea_burst(dur, seed, fb, fl, wetness=1.45, pressure=1.35)
        # Add extra explosive wet splash right at ignition!
        ign = synth_wet_splat(0.24, seed + 50, heavy=True)
        sig[:len(ign)] += ign * 0.45
        save_wav(name, np.tanh(sig * 1.15), gain=0.92)


def gen_belly_rumble():
    # Hilarious deep bubbly stomach gurgle right before unleashing Giant Poop / Toxic Fart!
    rng = np.random.default_rng(303)
    dur = 0.72
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False)
    low = biquad_filter(rng.standard_normal(n), 115.0, 2.2, "bandpass") * (0.7 + 0.4 * np.sin(2 * np.pi * 8.5 * t))
    sig = low * np.sin(np.pi * t / dur) * 1.8
    add_wet_bubbles(sig, rng, 28, 0.04, 0.66, (90, 240), (260, 680), (0.35, 0.78))
    save_wav("belly_rumble", np.tanh(sig * 1.3), gain=0.86)


def gen_all_wet_splats():
    for name, dur, seed, heavy in [
        ("splat",   0.30, 401, False),
        ("splat_1", 0.26, 402, False),
        ("splat_2", 0.34, 403, True),
        ("splat_3", 0.28, 404, False),
        ("splat_4", 0.36, 405, True),
    ]:
        save_wav(name, synth_wet_splat(dur, seed, heavy=heavy), gain=0.92)


def gen_all_gun_shots():
    # Rapid-fire wet pressurized "噗滋/啪叽" blaster pops!
    for name, seed, fb in [
        ("gun_shot",   501, 108.0),
        ("gun_shot_1", 502, 94.0),
        ("gun_shot_2", 503, 122.0),
        ("gun_shot_3", 504, 86.0),
    ]:
        sig = synth_wet_diarrhea_burst(0.14, seed, f_base=fb, flutter_hz=38.0, wetness=1.35, pressure=1.3)
        save_wav(name, sig, gain=0.90)


def gen_boom():
    # Explosive comic "轰噗滋！！" — giant blast + wet mud rain aftermath!
    dur = 0.88
    rng = np.random.default_rng(601)
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, endpoint=False)
    white = rng.standard_normal(n)
    rumble = biquad_filter(white, 140.0, 0.8, "lowpass") * np.exp(-t * 3.6) * 2.2
    blast = biquad_filter(white, 950.0, 1.0, "bandpass") * np.exp(-t * 8.5) * 1.3
    sub_f = 130.0 * np.exp(-t * 7.5) + 34.0
    sub = np.sin(2.0 * np.pi * np.cumsum(sub_f) / SR) * np.exp(-t * 4.2) * 1.1
    sig = rumble + blast + sub
    # Add juicy diarrhea splat burst right after explosion!
    splat_tail = synth_wet_splat(0.55, 602, heavy=True)
    off = int(0.08 * SR)
    sig[off:off + len(splat_tail)] += splat_tail * 0.78
    save_wav("boom", np.tanh(sig * 1.1), gain=0.94)


def gen_hit_slap():
    # Juicy wet comic smack!
    sig = synth_wet_splat(0.20, 701, heavy=False)
    rng = np.random.default_rng(702)
    t = np.linspace(0, 0.20, len(sig), endpoint=False)
    crack = biquad_filter(rng.standard_normal(len(sig)), 2600.0, 1.4, "bandpass") * np.exp(-t * 32.0) * 1.2
    save_wav("hit_slap", np.tanh((sig + crack) * 1.2), gain=0.90)


def gen_fanfare():
    notes = [(523.25, 0.11), (659.25, 0.11), (783.99, 0.11), (1046.5, 0.38)]
    chunks = []
    for freq, dur in notes:
        t = np.linspace(0, dur, int(SR * dur), endpoint=False)
        env = np.minimum(t / 0.015, 1.0) * np.exp(-t * (2.6 if dur > 0.2 else 4.5))
        sig = (
            1.0 * np.sin(2 * np.pi * freq * t)
            + 0.55 * np.sin(2 * np.pi * freq * 2 * t)
            + 0.30 * np.sin(2 * np.pi * freq * 3 * t)
            + 0.15 * np.sin(2 * np.pi * freq * 4 * t)
        ) * env
        chunks.append(sig)
    save_wav("fanfare", np.concatenate(chunks), gain=0.72)


def gen_whoosh():
    dur = 0.25
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    rng = np.random.default_rng(801)
    noise = biquad_filter(rng.standard_normal(len(t)), 900.0, 1.1, "bandpass")
    env = np.sin(np.pi * t / dur) ** 1.4
    sweep = np.sin(2 * np.pi * (420 * t - 620 * t * t)) * 0.22
    save_wav("whoosh", (noise * 1.1 + sweep) * env, gain=0.75)


def gen_boing():
    dur = 0.34
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq = 185 + 325 * (1 - np.exp(-t * 11.5)) + 48 * np.sin(2 * np.pi * 24 * t) * np.exp(-t * 4)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    env = np.minimum(t / 0.008, 1.0) * np.exp(-t * 5.6)
    save_wav("boing", (np.sin(phase) + 0.35 * np.sin(2 * phase)) * env, gain=0.82)


def gen_fuse_tick():
    dur = 0.08
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    sig = (np.sin(2 * np.pi * 1180 * t) + 0.3 * np.sin(2 * np.pi * 2360 * t)) * np.exp(-t * 42.0)
    save_wav("fuse_tick", sig, gain=0.70)


def gen_click():
    dur = 0.05
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    save_wav("click", np.sin(2 * np.pi * 880 * t) * np.exp(-t * 65.0), gain=0.60)


def gen_clean():
    notes = [587.33, 739.99, 880.0, 1174.66]
    dur = 0.55
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    sig = np.zeros_like(t)
    for idx, f in enumerate(notes):
        start = int(idx * 0.065 * SR)
        nt = t[: len(t) - start]
        env = np.minimum(nt / 0.008, 1.0) * np.exp(-nt * 7.5)
        sig[start:] += (np.sin(2 * np.pi * f * nt) + 0.35 * np.sin(2 * np.pi * f * 2 * nt)) * env
    save_wav("clean", sig, gain=0.74)


def main():
    os.makedirs(SFX_DIR, exist_ok=True)
    gen_all_wet_fart_pops()
    gen_all_wet_rockets()
    gen_belly_rumble()
    gen_all_wet_splats()
    gen_all_gun_shots()
    gen_boom()
    gen_hit_slap()
    gen_fanfare()
    gen_whoosh()
    gen_boing()
    gen_fuse_tick()
    gen_click()
    gen_clean()
    print("All authentic wet diarrhea & retro cartoon SFX generated successfully!")


if __name__ == "__main__":
    main()
