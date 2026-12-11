"""Your cloned voice: create it from any video/audio, then speak any text with it (Chatterbox, local, free).

- A voice is a cleaned WAV sample in `stimmen/` (made from e.g. your example video: speech only, no silence).
- Every sentence is listened back with Whisper; if the model garbled it, the sentence is spoken again.
- Whisper also gives the exact time of every word, which the captions and the cutting use.
"""
from __future__ import annotations

import difflib
import json
import re
import subprocess
import threading
import time
import wave
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import speech
from .config import CACHE_DIR, VOICES_DIR, load_settings

LANGUAGES = {
    "Deutsch": "de", "Englisch": "en", "Französisch": "fr", "Spanisch": "es", "Italienisch": "it",
    "Portugiesisch": "pt", "Niederländisch": "nl", "Polnisch": "pl", "Türkisch": "tr", "Russisch": "ru",
    "Schwedisch": "sv", "Dänisch": "da", "Norwegisch": "no", "Finnisch": "fi", "Griechisch": "el",
    "Arabisch": "ar", "Hebräisch": "he", "Hindi": "hi", "Japanisch": "ja", "Koreanisch": "ko",
    "Chinesisch": "zh", "Malaiisch": "ms", "Suaheli": "sw",
}
STYLES = {  # name -> (exaggeration, cfg_weight, temperature)
    "Natürlich": (0.5, 0.5, 0.8),
    "Locker / wie im Beispiel": (0.55, 0.45, 0.8),
    "Ruhig / Hörbuch": (0.35, 0.55, 0.7),
    "Energisch / Hook": (0.7, 0.4, 0.8),
}


@dataclass
class Word:
    text: str      # written form (shown in captions)
    start: float
    end: float


@dataclass
class Spoken:
    sentence: str
    audio: np.ndarray            # mono float32 at `sr`
    sr: int
    words: list[Word] = field(default_factory=list)

    @property
    def seconds(self) -> float:
        return len(self.audio) / self.sr


# --- audio helpers -------------------------------------------------------------
def ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def run_ffmpeg(*args: str) -> None:
    p = subprocess.run([ffmpeg(), "-y", "-loglevel", "error", *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode:
        raise RuntimeError("ffmpeg: " + p.stderr.strip()[-400:])


def load_audio(path: Path | str, sr: int = 16000) -> np.ndarray:
    """Any audio/video file -> mono float32 at `sr`."""
    p = subprocess.run([ffmpeg(), "-loglevel", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr),
                        "-f", "s16le", "-"], capture_output=True)
    if p.returncode:
        raise RuntimeError(f"Audio konnte nicht gelesen werden: {Path(path).name}")
    return np.frombuffer(p.stdout, np.int16).astype(np.float32) / 32768.0


def write_wav(path: Path, samples: np.ndarray, sr: int) -> None:
    pcm = (np.clip(samples, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def resample(x: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    if sr_in == sr_out or not len(x):
        return x
    n = int(round(len(x) * sr_out / sr_in))
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


# --- Whisper (listening) ----------------------------------------------------------
@lru_cache(maxsize=1)
def whisper():
    from faster_whisper import WhisperModel
    CACHE_DIR.mkdir(exist_ok=True)
    try:
        import torch
        if torch.cuda.is_available():
            return WhisperModel("small", device="cuda", compute_type="float16", download_root=str(CACHE_DIR))
    except Exception:
        pass
    return WhisperModel("small", device="cpu", compute_type="int8", download_root=str(CACHE_DIR))


_whisper_lock = threading.Lock()


def transcribe(audio16k: np.ndarray, language: str = "de", words: bool = True):
    """-> list of segments [(start, end, text, [(word, start, end)])]."""
    with _whisper_lock:
        segs, _ = whisper().transcribe(audio16k, language=language, word_timestamps=words, beam_size=1,
                                       vad_filter=False, condition_on_previous_text=False)
        out = []
        for s in segs:
            ws = [(w.word.strip(), w.start, w.end) for w in (s.words or [])] if words else []
            out.append((s.start, s.end, s.text.strip(), ws))
        return out


def _norm(w: str) -> str:
    return re.sub(r"[^\wäöüß]", "", w.lower())


# --- voices ---------------------------------------------------------------------
def safe_name(name: str) -> str:
    return re.sub(r"[^\w\- ]", "", name or "").strip() or "Meine Stimme"


def list_voices() -> list[str]:
    files = sorted(VOICES_DIR.glob("*.wav"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [p.stem for p in files]


def default_voice() -> str:
    voices = list_voices()
    chosen = load_settings().get("voice", "")
    return chosen if chosen in voices else (voices[0] if voices else "")


def voice_file(name: str) -> Path:
    p = VOICES_DIR / f"{safe_name(name)}.wav"
    if not p.exists():
        raise FileNotFoundError("Es gibt noch keine Stimme. Lade im Tab „Stimmen“ dein Beispielvideo hoch – "
                                "daraus wird deine Stimme automatisch angelegt.")
    return p


def create_voice(name: str, media_file: str, log=print, max_seconds: float = 30.0) -> tuple[Path, float, str]:
    """Video or audio -> clean voice sample: only the parts where you speak, without pauses, max ~30 s."""
    log("Lese Tonspur…")
    a16 = load_audio(media_file, 16000)
    if len(a16) < 16000 * 3:
        raise ValueError("Die Datei ist zu kurz. Bitte mindestens 10 Sekunden Sprache.")
    log("Erkenne, wo gesprochen wird…")
    segs = transcribe(a16, words=False)
    spans, total = [], 0.0
    for s, e, text, _ in segs:
        if len(text) < 3:
            continue
        s, e = max(0.0, s - 0.08), e + 0.12
        spans.append((s, e))
        total += e - s
        if total >= max_seconds:
            break
    if total < 5:
        raise ValueError("In der Datei wurde kaum Sprache erkannt. Bitte eine Aufnahme mit deiner Stimme nehmen.")
    sr = 24000
    full = load_audio(media_file, sr)
    gap = np.zeros(int(sr * 0.15), np.float32)
    parts = []
    for s, e in spans:
        parts += [full[int(s * sr):int(e * sr)], gap]
    raw = VOICES_DIR / f".{safe_name(name)}_raw.wav"
    write_wav(raw, np.concatenate(parts[:-1]), sr)
    dst = VOICES_DIR / f"{safe_name(name)}.wav"
    run_ffmpeg("-i", str(raw), "-af", "highpass=f=70,afftdn=nf=-25,loudnorm=I=-18:TP=-2:LRA=11",
               "-ac", "1", "-ar", str(sr), "-t", str(max_seconds + 2), str(dst))
    raw.unlink(missing_ok=True)
    said = " ".join(t for _, _, t, _ in segs)[:300]
    dst.with_suffix(".json").write_text(json.dumps({
        "name": dst.stem, "quelle": Path(media_file).name, "angelegt": datetime.now().isoformat(timespec="seconds"),
        "sekunden": round(min(total, max_seconds), 1), "inhalt": said}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    ENGINE.forget(dst)
    return dst, min(total, max_seconds), said


def delete_voice(name: str) -> None:
    p = VOICES_DIR / f"{safe_name(name)}.wav"
    ENGINE.forget(p)
    p.unlink(missing_ok=True)
    p.with_suffix(".json").unlink(missing_ok=True)


# --- the cloning model ---------------------------------------------------------------
class Engine:
    def __init__(self) -> None:
        self.model = None
        self.device = "cpu"
        self._conds: dict = {}
        self.lock = threading.Lock()  # one synthesis at a time

    def installed(self) -> bool:
        try:
            import chatterbox  # noqa: F401
            return True
        except ImportError:
            return False

    def load(self, log=print):
        if self.model is not None:
            return self.model
        try:
            import torch
            from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        except ImportError as e:
            raise RuntimeError("Das Stimmen-Modul fehlt. Bitte „CarPlug-Studio-Installieren.bat“ erneut ausführen.") from e
        if torch.cuda.is_available():
            self.device = "cuda"
        elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            self.device = "mps"
        if self.device != "cuda":
            _map_torch_load(self.device)
        log(f"Lade Stimmen-Modell ({'Grafikkarte' if self.device == 'cuda' else self.device.upper()}) – "
            "beim allerersten Mal wird es heruntergeladen (ca. 3 GB)…")
        self.model = ChatterboxMultilingualTTS.from_pretrained(device=self.device)
        return self.model

    def forget(self, ref: Path) -> None:
        self._conds = {k: v for k, v in self._conds.items() if k[0] != str(ref)}

    def _use(self, ref: Path, exaggeration: float) -> None:
        key = (str(ref), ref.stat().st_mtime, float(exaggeration))
        if key not in self._conds:
            self.model.prepare_conditionals(str(ref), exaggeration=exaggeration)
            self._conds[key] = self.model.conds
        self.model.conds = self._conds[key]

    def speak_sentences(self, sentences: list[str], voice: str, language: str = "de", style: str = "Natürlich",
                        seed: int | None = None, log=print, check: bool = True) -> list[Spoken]:
        """Each sentence -> audio in your voice + exact word timings (written words)."""
        exaggeration, cfg, temp = STYLES.get(style, STYLES["Natürlich"])
        ref = voice_file(voice)
        out = []
        with self.lock:
            model = self.load(log)
            import torch
            self._use(ref, exaggeration)
            for i, sent in enumerate(sentences, 1):
                toks = speech.tokens(sent) if language == "de" else [(t, t) for t in sent.split()]
                spoken = speech.spoken_sentence(sent) if language == "de" else sent
                log(f"🎙️ Satz {i}/{len(sentences)}: {sent[:70]}")
                best = None
                for attempt in range(3):
                    if seed is not None:
                        torch.manual_seed(seed * 1000 + i * 10 + attempt)
                    with torch.inference_mode():
                        wav = model.generate(spoken, language_id=language, exaggeration=exaggeration,
                                             cfg_weight=cfg, temperature=temp if attempt == 0 else 0.7)
                    audio = _trim(wav.squeeze().cpu().numpy().astype(np.float32), model.sr)
                    words, score = align(audio, model.sr, toks, language) if check else (None, 1.0)
                    if best is None or score > best[2]:
                        best = (audio, words, score)
                    if score >= 0.8:
                        break
                    log(f"   ↻ nicht ganz sauber gesprochen ({score:.0%}) – neuer Versuch")
                audio, words, score = best
                out.append(Spoken(sent, audio, model.sr, words or estimate(toks, len(audio) / model.sr)))
        return out


def _trim(x: np.ndarray, sr: int, thresh: float = 0.012) -> np.ndarray:
    idx = np.flatnonzero(np.abs(x) > thresh)
    if not len(idx):
        return x
    return x[max(0, idx[0] - int(sr * 0.03)): idx[-1] + int(sr * 0.08)]


def align(audio: np.ndarray, sr: int, toks: list[tuple[str, str]], language: str) -> tuple[list[Word] | None, float]:
    """Listen to the generated sentence: returns written-word timings and how well it matches the text (0..1)."""
    try:
        segs = transcribe(resample(audio, sr, 16000), language)
    except Exception:
        return None, 1.0
    heard = []  # Whisper writes "143.000 km" – compare in spoken form ("hundertdreiundvierzigtausend Kilometer")
    merged = []  # Whisper splits numbers: "143" ".000" -> "143.000"
    for *_, ws in segs:
        for w, s, e in ws:
            if merged and re.fullmatch(r"[.,]\d+\S*", w) and re.search(r"\d$", merged[-1][0]):
                merged[-1] = (merged[-1][0] + w, merged[-1][1], e)
            else:
                merged.append((w, s, e))
    for w, s, e in merged:
        sp = (speech.spoken_token(w) if language == "de" else w).split()
        for k, part in enumerate(sp):
            if _norm(part):
                heard.append((part, s + (e - s) * k / len(sp), s + (e - s) * (k + 1) / len(sp)))
    # spoken words, each remembering which written token it belongs to
    flat = [(_norm(sw), ti) for ti, (_, sp) in enumerate(toks) for sw in sp.split() if _norm(sw)]
    a, b = [f for f, _ in flat], [_norm(w) for w, _, _ in heard]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    score = difflib.SequenceMatcher(None, "".join(a), "".join(b), autojunk=False).ratio() if a else 1.0
    if not heard:
        return None, score
    times: dict[int, list[float]] = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            ti = flat[blk.a + k][1]
            _, s, e = heard[blk.b + k]
            times.setdefault(ti, []).extend([s, e])
    words = []
    for ti, (written, _) in enumerate(toks):
        if ti in times:
            words.append(Word(written, min(times[ti]), max(times[ti])))
        else:
            words.append(Word(written, -1, -1))
    _fill_gaps(words, len(audio) / sr)
    return words, score


def _fill_gaps(words: list[Word], total: float) -> None:
    """Words Whisper did not catch get the time between their neighbours (shared by letter count)."""
    i = 0
    while i < len(words):
        if words[i].start >= 0:
            i += 1
            continue
        j = i
        while j < len(words) and words[j].start < 0:
            j += 1
        t0 = words[i - 1].end if i > 0 else 0.0
        t1 = words[j].start if j < len(words) else total
        span = max(t1 - t0, 0.05 * (j - i))
        weights = [len(w.text) + 1 for w in words[i:j]]
        t = t0
        for w, wt in zip(words[i:j], weights):
            d = span * wt / sum(weights)
            w.start, w.end = t, t + d
            t += d
        i = j


def estimate(toks: list[tuple[str, str]], duration: float) -> list[Word]:
    weights = [len(sp) + (4 if sp[-1:] in ".,!?:;" else 1) for _, sp in toks]
    if not weights:
        return []
    scale, t, out = duration * 0.96 / sum(weights), duration * 0.02, []
    for (written, _), wt in zip(toks, weights):
        out.append(Word(written, t, t + wt * scale * 0.9))
        t += wt * scale
    return out


def _map_torch_load(device: str) -> None:
    """Some checkpoints were saved on a graphics card; on CPU/Mac they must be mapped while loading."""
    import torch
    if getattr(torch.load, "_carplug", False):
        return
    original = torch.load

    def load(*a, **kw):
        kw.setdefault("map_location", torch.device(device))
        return original(*a, **kw)

    load._carplug = True
    torch.load = load


def studio_sound(src: Path, dst: Path, speed: float = 1.0, sr: int = 44100) -> None:
    """Speed, rumble filter, de-esser, gentle compression, presence and even loudness (−14 LUFS for TikTok)."""
    chain = []
    if abs(speed - 1.0) > 0.01:
        chain.append(f"atempo={min(max(speed, 0.5), 2.0):.3f}")
    chain.append("highpass=f=70,deesser=i=0.25,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,"
                 "equalizer=f=3200:t=q:w=1.4:g=1.5,loudnorm=I=-14:TP=-1.5:LRA=9")
    codec = ["-c:a", "libmp3lame", "-b:a", "192k"] if dst.suffix == ".mp3" else []
    run_ffmpeg("-i", str(src), "-af", ",".join(chain), "-ac", "1", "-ar", str(sr), *codec, str(dst))


def text_to_speech(text: str, voice: str, out: Path, language: str = "de", style: str = "Natürlich",
                   speed: float = 1.0, pause: float = 0.3, log=print) -> Path:
    """Plain text-to-speech: any text -> MP3/WAV in your voice."""
    sentences = speech.split_sentences(text)
    if not sentences:
        raise ValueError("Kein Text zum Vorlesen.")
    t0 = time.time()
    spoken = ENGINE.speak_sentences(sentences, voice, language, style, log=log)
    sr = spoken[0].sr
    gap = np.zeros(int(sr * pause), np.float32)
    audio = np.concatenate([x for s in spoken for x in (s.audio, gap)][:-1])
    raw = out.with_name(out.stem + "_roh.wav")
    write_wav(raw, audio, sr)
    studio_sound(raw, out, speed)
    raw.unlink(missing_ok=True)
    log(f"Fertig in {time.time() - t0:.0f} s.")
    return out


ENGINE = Engine()
