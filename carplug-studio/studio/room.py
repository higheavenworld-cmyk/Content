"""Sound like a phone recording in your room – measured from YOUR original recording.

A clean voice model output sounds "too perfect": no room, no hiss, digital silence between sentences. The original
(your phone filming the laptop) has three things the model does not reproduce:

1. the colour of the phone microphone and the room (bass/treble balance)  -> matched with an EQ, measured per band
2. a little room reverb (short, small room)                               -> soft synthetic small-room reverb
3. room tone: the quiet hiss/hum that never stops, even in pauses         -> noise with the exact spectrum and level
                                                                             measured in the quiet moments of your
                                                                             recording
The measurements are stored next to the voice sample (".<name>_raum.npz"), so it is done only once per voice.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

# 1/3-octave bands from 50 Hz to 11 kHz
BANDS = 50.0 * 2 ** (np.arange(0, 25) / 3)
FRAME = 2048


def _spectra(x: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Power spectrum per frame (frames × bins), frame RMS in dB, bin frequencies."""
    n = len(x) // (FRAME // 2) - 1
    if n < 4:
        raise ValueError("Audio zu kurz für die Klangmessung.")
    idx = np.arange(FRAME)[None, :] + (np.arange(n) * (FRAME // 2))[:, None]
    fr = x[idx] * np.hanning(FRAME)[None, :]
    p = np.abs(np.fft.rfft(fr, axis=1)) ** 2
    rms_db = 10 * np.log10(np.mean(x[idx] ** 2, axis=1) + 1e-12)
    return p, rms_db, np.fft.rfftfreq(FRAME, 1 / sr)


def _band_db(p: np.ndarray, freqs: np.ndarray) -> np.ndarray:
    out = []
    for c in BANDS:
        lo, hi = c / 2 ** (1 / 6), c * 2 ** (1 / 6)
        sel = (freqs >= lo) & (freqs < hi)
        out.append(10 * np.log10(p[:, sel].mean() + 1e-14) if sel.any() else -140.0)
    return np.array(out)


def measure(x: np.ndarray, sr: int) -> dict:
    """Speech colour, room-tone colour and how loud the room tone is compared with the speech."""
    p, rms, freqs = _spectra(x.astype(np.float64), sr)
    speech = rms >= np.percentile(rms, 55)
    quiet = rms <= np.percentile(rms, 6)
    return {"speech": _band_db(p[speech].mean(0, keepdims=True), freqs),
            "noise": _band_db(p[quiet].mean(0, keepdims=True), freqs),
            "noise_rel_db": float(10 * np.log10(np.mean(10 ** (rms[quiet] / 10)) + 1e-14) -
                                  10 * np.log10(np.mean(10 ** (rms[speech] / 10)) + 1e-14))}


def profile_file(voice_wav: Path) -> Path:
    return voice_wav.parent / f".{voice_wav.stem}_raum.npz"


def save_profile(voice_wav: Path, x: np.ndarray, sr: int) -> dict:
    prof = measure(x, sr)
    if len(x) / sr < 20:   # a short sample of non-stop talking has no real pauses: room tone is overestimated
        prof["noise_rel_db"] = min(prof["noise_rel_db"], -36.0)
    np.savez(profile_file(voice_wav), **prof)
    return prof


def load_profile(voice_wav: Path, loader) -> dict:
    f = profile_file(voice_wav)
    if f.exists() and f.stat().st_mtime >= voice_wav.stat().st_mtime:
        d = np.load(f)
        return {k: (float(d[k]) if d[k].ndim == 0 else d[k]) for k in d.files}
    return save_profile(voice_wav, loader(voice_wav, 24000), 24000)


# --- filters -----------------------------------------------------------------------------------------
def _fir(band_gain_db: np.ndarray, sr: int, taps: int = 2048) -> np.ndarray:
    """Linear-phase filter with the given gain per band (smoothly interpolated in log frequency)."""
    freqs = np.fft.rfftfreq(taps, 1 / sr)
    lf = np.log2(np.maximum(freqs, 1.0))
    g = np.interp(lf, np.log2(BANDS), band_gain_db, left=band_gain_db[0], right=band_gain_db[-1])
    h = np.fft.irfft(10 ** (g / 20), taps)
    h = np.roll(h, taps // 2) * np.hanning(taps)
    return h


def _conv(x: np.ndarray, h: np.ndarray) -> np.ndarray:
    n = len(x) + len(h) - 1
    size = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(h, size), size)[:n]
    return y


def _smooth(v: np.ndarray) -> np.ndarray:
    k = np.array([0.25, 0.5, 0.25])
    return np.convolve(np.pad(v, 1, mode="edge"), k, mode="valid")


def small_room_ir(sr: int, rt60: float, rng: np.random.Generator) -> np.ndarray:
    """A small furnished room, phone ~0.5 m from the mouth: a few early reflections and a short, darker tail."""
    n = int(sr * min(1.2, rt60 * 1.6))
    t = np.arange(n) / sr
    ir = np.zeros(n)
    for ms, g in ((2.9, 0.55), (4.7, 0.42), (7.3, 0.35), (9.8, 0.3), (13.1, 0.22), (17.6, 0.18), (23.0, 0.12)):
        ir[int(ms / 1000 * sr)] += g * rng.choice([-1, 1])
    tail = rng.standard_normal(n) * np.exp(-6.9 * t / rt60)
    tail[: int(0.012 * sr)] *= np.linspace(0, 1, int(0.012 * sr))
    # walls and furniture absorb the highs: the tail gets darker over time (moving one-pole low-pass)
    out, a = np.zeros(n), 0.0
    coef = np.clip(0.25 + 2.5 * t, 0.25, 0.85)
    for i in range(n):
        a = coef[i] * a + (1 - coef[i]) * tail[i]
        out[i] = a
    ir += 0.35 * out / (np.sqrt(np.sum(out ** 2)) + 1e-9)
    return ir / (np.sqrt(np.sum(ir ** 2)) + 1e-9)


def phone_room(x: np.ndarray, sr: int, ref: dict, room: float = 0.5, seed: int = 0) -> np.ndarray:
    """Make generated speech sound like it was recorded live on the phone in the same room as the original.

    room: 0 = colour + room tone only, 0.5 = phone ~1 m away on the desk (default), 1 = far away in a bare room."""
    x = x.astype(np.float64)
    if len(x) < sr // 2:
        return x.astype(np.float32)
    rng = np.random.default_rng(seed)
    # 1. colour: the difference between your recording and the model output, per band (level-neutral);
    #    measured again after the first pass and corrected once more
    mid = (BANDS >= 300) & (BANDS <= 3000)
    total = np.zeros(len(BANDS))
    y = x
    for _ in range(2):
        diff = ref["speech"] - measure(y, sr)["speech"]
        total = np.clip(total + _smooth(diff - diff[mid].mean()), -12, 12)
        y = _conv(x, _fir(total, sr))[1024: 1024 + len(x)]
    # 2. distance: the phone is not right at your mouth but ~1 m away on the desk – less close-up bass, slightly
    #    duller direct sound, and much more of the room (reflections + short reverb) relative to the voice
    if room > 0:
        dist = np.zeros(len(BANDS))
        dist[BANDS < 160] = -4.0 * room
        dist[BANDS > 5000] = -3.0 * room
        y = _conv(y, _fir(_smooth(dist), sr))[1024: 1024 + len(y)]
        ir = small_room_ir(sr, 0.3 + 0.3 * room, rng)
        wet = _conv(y, ir)[: len(y)]
        dry_rms = np.sqrt(np.mean(y ** 2)) + 1e-9
        wet *= dry_rms / (np.sqrt(np.mean(wet ** 2)) + 1e-9) * 10 ** ((-12 + 12 * room) / 20)
        y = y + wet
    # 3. room tone, everywhere – also in the pauses (digital silence is what gives a voice-over away)
    noise = _conv(rng.standard_normal(len(y) + 4096), _fir(ref["noise"] - ref["noise"].max(), sr))[2048: 2048 + len(y)]
    _, rms, _ = _spectra(y, sr)
    loud = rms >= np.percentile(rms, 55)
    speech_lvl = np.sqrt(np.mean(10 ** (rms[loud] / 10)))
    # −5 dB: the phone-like compression and loudness levelling afterwards lift quiet parts by about that much
    noise *= speech_lvl * 10 ** ((ref["noise_rel_db"] - 5) / 20) / (np.sqrt(np.mean(noise ** 2)) + 1e-12)
    y = y + noise
    peak = np.abs(y).max()
    if peak > 0.99:
        y *= 0.99 / peak
    return y.astype(np.float32)
