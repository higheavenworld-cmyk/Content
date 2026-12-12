"""Puts it together: clip parts (HDR -> normal colours), smooth zoom to what is being said, word-by-word captions,
your voice in studio sound, optional clip sound and music. Output: 1080×1920 MP4 for TikTok/Reels/Shorts."""
from __future__ import annotations

import random
import re
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .clips import tonemap_filter
from .config import CAPTION_STYLES, FONT_CAPTION, FONT_CAPTION_CAPS, FONT_OVERLAY, FPS, H, MUSIC_DIR, W
from .edit import Shot
from .voice import Word, ffmpeg, load_audio

RED = (235, 40, 35)
YELLOW = (255, 214, 0)
KEY_RE = re.compile(r"\d|€|euro|score|finger|nicht|achtung|vorsicht|teuer|fehlkauf|reparatur|empfehl", re.I)


# --- picture ---------------------------------------------------------------------------------
def decode(shot: Shot):
    """Yield the frames of one shot as PIL images (W×H, normal colours)."""
    c = shot.clip
    n = max(1, int(round(shot.duration * FPS)))
    # scale down FIRST: HDR colour conversion on full 4K frames needs gigabytes of memory and is slow
    rate = getattr(shot, "rate", 1.0) or 1.0
    slow = f"setpts=PTS/{rate:.4f}," if abs(rate - 1.0) > 1e-3 else ""   # gently slowed down (holds a picture)
    vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase:force_divisible_by=2:flags=bicubic,{tonemap_filter(c.hdr)}{slow}fps={FPS},"
          f"crop={W}:{H}")
    p = subprocess.Popen([ffmpeg(), "-loglevel", "error", "-threads", "2", "-ss", f"{shot.src_start:.3f}", "-i", c.path,
                          "-t", f"{shot.duration * rate + 0.5:.3f}", "-vf", vf, "-frames:v", str(n), "-an", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    size, last = W * H * 3, None
    try:
        for _ in range(n):
            buf = p.stdout.read(size)
            if len(buf) == size:
                last = Image.frombuffer("RGB", (W, H), buf)
            yield last if last is not None else Image.new("RGB", (W, H))
    finally:
        p.stdout.close()
        p.kill()
        p.wait()


def ease_out(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def zoom_frame(img: Image.Image, shot: Shot, lt: float) -> Image.Image:
    """Quick push-in towards the focus box (first ~0.45 s), then a slow drift – like zooming in on the phone."""
    if shot.zoom <= 1.001:
        return img
    if shot.focus:
        x0, y0, x1, y1 = shot.focus
        cx, cy = (x0 + x1) / 2 * W, (y0 + y1) / 2 * H
        k = ease_out(lt / 0.45)
        z = 1 + (shot.zoom - 1) * k + 0.03 * lt
    else:
        cx, cy = W / 2, H / 2
        z = 1 + (shot.zoom - 1) * min(lt / max(shot.duration, 0.1), 1)
        k = 1.0
    cw, ch = W / z, H / z
    # move the crop centre from the picture centre to the focus point (clamped to the picture)
    px = W / 2 + (cx - W / 2) * k
    py = H / 2 + (cy - H / 2) * k
    left = min(max(px - cw / 2, 0), W - cw)
    top = min(max(py - ch / 2, 0), H - ch)
    return img.transform((W, H), Image.Transform.EXTENT, (left, top, left + cw, top + ch), Image.Resampling.BILINEAR)


# --- captions ----------------------------------------------------------------------------------
CAPS, PLAIN, RED_KEYS, GROUPS, NONE = CAPTION_STYLES


@lru_cache(maxsize=8)
def font(size: int, path: str = str(FONT_CAPTION)) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def caption_word(text: str, caps: bool = False) -> str:
    """Plain style: no punctuation. Newest style: UPPERCASE and the punctuation stays ("RAUS:", "EURO.")."""
    t = text.strip().strip("\"„“”'()")
    t = re.sub(r"(\d)€", r"\1 €", t)
    if caps:
        return t.rstrip(";").upper().replace("ß", "SS") if t.strip(",.;:!?") else ""
    return t.strip(",.;:")


@lru_cache(maxsize=512)
def word_image(text: str, color: tuple, size: int, caps: bool = False) -> Image.Image:
    path = str(FONT_CAPTION_CAPS if caps else FONT_CAPTION)
    f = font(size, path)
    while f.getlength(text) > W * 0.86 and size > 40:
        size -= 6
        f = font(size, path)
    stroke = max(3, size // 22) if caps else max(4, size // 14)
    bbox = f.getbbox(text, stroke_width=stroke)
    w, h = bbox[2] - bbox[0] + 40, bbox[3] - bbox[1] + 40
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    off = (4, 5) if caps else (3, 6)
    ImageDraw.Draw(shadow).text((20 - bbox[0] + off[0], 20 - bbox[1] + off[1]), text, font=f, fill=(0, 0, 0, 170),
                                stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
    img = Image.alpha_composite(img, shadow.filter(ImageFilter.GaussianBlur(3 if caps else 6)))
    ImageDraw.Draw(img).text((20 - bbox[0], 20 - bbox[1]), text, font=f, fill=color + (255,), stroke_width=stroke,
                             stroke_fill=(0, 0, 0, 255))
    return img


@lru_cache(maxsize=4)
def overlay_image(text: str) -> Image.Image:
    """Small permanent line like 'Webseite: carplug.online' (white, soft shadow, no box)."""
    f = font(41, str(FONT_OVERLAY))
    bbox = f.getbbox(text)
    w, h = bbox[2] - bbox[0] + 24, bbox[3] - bbox[1] + 24
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((12 - bbox[0] + 1, 12 - bbox[1] + 2), text, font=f, fill=(0, 0, 0, 200))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(2.5)))
    ImageDraw.Draw(img).text((12 - bbox[0], 12 - bbox[1]), text, font=f, fill=(255, 255, 255, 255))
    return img


class Overlay:
    def __init__(self, text: str, y_pos: float, start: float):
        self.img = overlay_image(text.strip()) if text and text.strip() else None
        self.y, self.start = y_pos, start

    def draw(self, frame: Image.Image, t: float) -> None:
        if self.img is None or t < self.start:
            return
        img = self.img
        frame.paste(img, (W // 2 - img.width // 2, int(H * self.y) - img.height // 2), img)


class Captions:
    def __init__(self, words: list[Word], style: str, y_pos: float, seed: int):
        style = style if style in CAPTION_STYLES else CAPS
        self.caps = style == CAPS
        self.words = [w for w in words if caption_word(w.text, self.caps)]
        self.style = style
        self.y = y_pos
        self.rng = random.Random(seed)
        self.size = 80 if self.caps else 92
        # each word stays until the next one starts (short gaps are bridged)
        self.spans = []
        for i, w in enumerate(self.words):
            nxt = self.words[i + 1].start if i + 1 < len(self.words) else w.end + 0.3
            end = nxt if nxt - w.end < 0.45 else w.end + 0.15
            self.spans.append((w.start, max(end, w.start + 0.12)))
        self.groups = self._groups() if style == GROUPS else None

    def _groups(self) -> list[list[int]]:
        groups, cur = [], []
        for i, w in enumerate(self.words):
            cur.append(i)
            if len(cur) == 3 or w.text.rstrip()[-1:] in ".,!?:" or sum(len(self.words[j].text) for j in cur) > 16:
                groups.append(cur)
                cur = []
        if cur:
            groups.append(cur)
        return groups

    def draw(self, frame: Image.Image, t: float) -> None:
        if self.style == NONE:
            return
        idx = next((i for i, (a, b) in enumerate(self.spans) if a <= t < b), None)
        if idx is None:
            return
        cy = int(H * self.y)
        if self.groups is None:
            text = caption_word(self.words[idx].text, self.caps)
            color = (255, 255, 255)
            if self.style == RED_KEYS and KEY_RE.search(text):
                color = RED
            img = word_image(text, color, self.size, self.caps)
            age = t - self.spans[idx][0]
            s = 0.88 + 0.12 * ease_out(age / 0.09)        # small pop-in
            if s < 0.999:
                img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.Resampling.BILINEAR)
            frame.paste(img, (W // 2 - img.width // 2, cy - img.height // 2), img)
            return
        g = next(g for g in self.groups if idx in g)
        imgs = [word_image(caption_word(self.words[j].text), YELLOW if j == idx else (255, 255, 255), 78) for j in g]
        total = sum(i.width for i in imgs) - 24 * (len(imgs) - 1)
        x = W // 2 - total // 2
        for im in imgs:
            frame.paste(im, (x, cy - im.height // 2), im)
            x += im.width - 24


# --- sound -----------------------------------------------------------------------------------
def mix_audio(voice_wav: Path, shots: list[Shot], total: float, out_wav: Path, clip_vol: float, music_vol: float,
              seed: int) -> None:
    sr = 44100
    n = int(total * sr) + sr
    voice = load_audio(voice_wav, sr)
    mix = np.zeros(n, np.float32)
    mix[:len(voice)] += voice[:n]
    if clip_vol > 0:
        for s in shots:
            p = subprocess.run([ffmpeg(), "-loglevel", "error", "-ss", f"{s.src_start:.3f}", "-t", f"{s.duration:.3f}",
                                "-i", s.clip.path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                               capture_output=True)
            a = np.frombuffer(p.stdout, np.int16).astype(np.float32) / 32768.0
            i = int(s.start * sr)
            a = a[:max(0, n - i)]
            fade = min(len(a), int(0.02 * sr))
            if fade:
                a[:fade] *= np.linspace(0, 1, fade)
                a[-fade:] *= np.linspace(1, 0, fade)
            mix[i:i + len(a)] += a * clip_vol
    tracks = [p for p in MUSIC_DIR.glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg", ".flac")]
    if music_vol > 0 and tracks:
        m = load_audio(random.Random(seed).choice(tracks), sr)
        if len(m):
            m = np.tile(m, int(np.ceil(n / len(m))))[:n]
            env = np.ones(n, np.float32)
            env[-sr:] = np.linspace(1, 0, sr)
            mix += m * music_vol * env
    peak = float(np.abs(mix).max()) or 1.0
    if peak > 0.98:
        mix *= 0.98 / peak
    pcm = (mix[:int((total + 0.4) * sr)] * 32767).astype(np.int16)
    import wave
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


# --- putting it together ----------------------------------------------------------------------
def overlay_start(shots: list[Shot], total: float) -> float:
    """Like the example: the website line appears once the listing is over (first screen of the website)."""
    for s in shots:
        if s.start > 0.5 and s.kind not in ("inserat", "auto"):
            return s.start
    return min(6.0, total * 0.2)


def render(shots: list[Shot], words: list[Word], audio_wav: Path, total: float, out: Path, style: str,
           y_pos: float, seed: int, log=print, overlay: str = "", overlay_pos: float = 0.636) -> Path:
    caps = Captions(words, style, y_pos, seed)
    over = Overlay(overlay, overlay_pos, overlay_start(shots, total))
    enc = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(audio_wav),
                            "-c:v", "libx264", "-preset", "faster", "-crf", "21", "-pix_fmt", "yuv420p",
                            "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                            "-shortest", str(out)], stdin=subprocess.PIPE)
    frame_no, total_frames = 0, int(round(total * FPS))
    try:
        for k, shot in enumerate(shots):
            end_frame = int(round((shot.start + shot.duration) * FPS)) if k + 1 < len(shots) else total_frames
            count = max(0, end_frame - frame_no)
            if not count:
                continue
            shot.duration = count / FPS
            for j, img in enumerate(decode(shot)):
                lt = j / FPS
                fr = zoom_frame(img, shot, lt).copy()
                over.draw(fr, frame_no / FPS)
                caps.draw(fr, frame_no / FPS)
                enc.stdin.write(fr.tobytes())
                frame_no += 1
            if k % 4 == 0:
                log(f"🎬 Schnitt {min(100, int(100 * frame_no / max(total_frames, 1)))} %")
    finally:
        enc.stdin.close()
        enc.wait()
    if enc.returncode:
        raise RuntimeError("Video konnte nicht gespeichert werden (ffmpeg).")
    return out
