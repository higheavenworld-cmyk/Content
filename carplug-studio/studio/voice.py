"""Your cloned voice: learned from a short piece of your real voice, then speaks any text (Qwen3-TTS, local, free).

- A voice = a natural, unprocessed ~10 s piece of you speaking + what you say in it (the model imitates both
  sound and speaking style from it). It is cut automatically from any video/audio, e.g. your example video.
- Text is spoken in whole paragraphs, so pauses and intonation flow naturally (no sentence-by-sentence robot).
- Every paragraph is listened back with Whisper; if the model garbled something, it is spoken again.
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

MODEL_ID = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"   # Apache-2.0: free, also for commercial use
LANGUAGES = {"Deutsch": "de", "Englisch": "en", "Französisch": "fr", "Spanisch": "es", "Italienisch": "it",
             "Portugiesisch": "pt", "Russisch": "ru", "Japanisch": "ja", "Koreanisch": "ko", "Chinesisch": "zh"}
QWEN_LANG = {"de": "German", "en": "English", "fr": "French", "es": "Spanish", "it": "Italian", "pt": "Portuguese",
             "ru": "Russian", "ja": "Japanese", "ko": "Korean", "zh": "Chinese"}
STYLES = {  # name -> sampling settings
    "Natürlich": {"temperature": 0.9, "top_p": 1.0},
    "Ruhig / gleichmäßig": {"temperature": 0.7, "top_p": 0.9},
    "Lebendig": {"temperature": 1.0, "top_p": 1.0},
}
def _rss_gb() -> float:
    """Memory this program uses right now (Linux; elsewhere 0 = never reload)."""
    try:
        for line in open("/proc/self/status"):
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) / 1024 ** 2
    except OSError:
        pass
    return 0.0


def _release_memory() -> None:
    """Give freed memory back to the system. Without it, memory grows by ~1 GB with every take on CPU (the
    allocator keeps fragments), and several takes in a row can run the PC out of memory."""
    import gc
    gc.collect()
    try:
        import ctypes
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:
        pass


def _max_tokens(text: str) -> int:
    """Upper limit for the audio length (12.5 codes per second): ~1.8× the normal speaking time. Without it a
    take that goes off the rails can ramble on for minutes and fill the memory."""
    return int(12.5 * (len(text) / 13.0) * 1.8) + 60


MAX_TAKES = 6       # per paragraph; the 5th/6th only when no take so far is clean
CHUNK_CHARS = 480   # spoken characters per generation – long, so it flows like one recording (fewer seams)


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
    pause_after: float = 0.0    # extra silence to add after this sentence (0 inside a paragraph: natural pause kept)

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


HOTWORDS = "CarPlug, carplug.online, Smart-Repair, Deal-Score, Händler-Check."  # spelling hints for the check


def transcribe(audio16k: np.ndarray, language: str = "de", words: bool = True, probs: bool = False):
    """-> list of segments [(start, end, text, [(word, start, end)])]  (with probs: (word, start, end, p))."""
    with _whisper_lock:
        segs, _ = whisper().transcribe(audio16k, language=language, word_timestamps=words, beam_size=1,
                                       vad_filter=False, condition_on_previous_text=False,
                                       initial_prompt=HOTWORDS if language == "de" else None)
        out = []
        for s in segs:
            ws = [(w.word.strip(), w.start, w.end) + ((w.probability,) if probs else ()) for w in (s.words or [])] \
                if words else []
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


def _best_window(segs, total: float, lo: float = 13.0, hi: float = 19.0) -> tuple[float, float, str]:
    """The best ~16 s of continuous, relaxed speech (whole sentences, no long pauses) – the model copies exactly how
    you speak here. Not the very first sentence: that is the hook, spoken like an announcement; the part after it,
    where you talk through what you see ("So, der bekommt hier …"), makes the clone sound like a real person."""
    segs = [(s, e, t) for s, e, t, _ in segs if len(t.strip()) > 2]
    best, best_score = None, -1e9
    for i in range(len(segs)):
        start, end, texts = segs[i][0], segs[i][1], [segs[i][2]]
        for j in range(i, len(segs)):
            if j > i:
                if segs[j][0] - end > 0.7:
                    break
                end, texts = segs[j][1], texts + [segs[j][2]]
            dur = end - start
            if dur > hi + 2:
                break
            score = -abs(dur - 16) + (2 if lo <= dur <= hi else 0) - (3 if i == 0 and len(segs) > 3 else 0)
            score -= 1.5 if end > total - 4 and j > i else 0   # the call to action at the end is an announcement too
            if score > best_score:
                best, best_score = (start, end, " ".join(texts)), score
    if not best:
        raise ValueError("In der Datei wurde kaum Sprache erkannt. Bitte eine Aufnahme mit deiner Stimme nehmen.")
    s, e, t = best
    return max(0.0, s - 0.05), min(total, e + 0.2), t


REF_VERSION = 2   # 2: ~16 s of relaxed narration instead of the first ~10 s


def create_voice(name: str, media_file: str, log=print) -> tuple[Path, float, str]:
    """Video or audio -> natural voice sample: ~10 s of you speaking, unprocessed, plus what you say in it."""
    log("Lese Tonspur…")
    a16 = load_audio(media_file, 16000)
    if len(a16) < 16000 * 5:
        raise ValueError("Die Datei ist zu kurz. Bitte mindestens 8 Sekunden Sprache.")
    log("Erkenne, wo und was gesprochen wird…")
    segs = transcribe(a16, words=False)
    start, end, text = _best_window(segs, len(a16) / 16000)
    sr = 24000
    full = load_audio(media_file, sr)
    raw = VOICES_DIR / f".{safe_name(name)}_raw.wav"
    write_wav(raw, full[int(start * sr):int(end * sr)], sr)
    write_wav(VOICES_DIR / f".{safe_name(name)}_quelle.wav", full, sr)   # whole recording: a better sample can be
    #                                                                       picked again later without a new upload
    dst = VOICES_DIR / f"{safe_name(name)}.wav"
    # only remove rumble and even out the level – no denoising/compression (that makes clones sound metallic)
    run_ffmpeg("-i", str(raw), "-af", "highpass=f=50,loudnorm=I=-18:TP=-2:LRA=11", "-ac", "1", "-ar", str(sr), str(dst))
    raw.unlink(missing_ok=True)
    from . import room
    room.save_profile(dst, full, sr)   # phone + room sound, measured on the WHOLE recording (it has real pauses)
    _write_meta(dst, {"name": dst.stem, "quelle": Path(media_file).name, "sekunden": round(end - start, 1),
                      "ref_text": text, "vorlage": REF_VERSION, "angelegt": datetime.now().isoformat(timespec="seconds")})
    ENGINE.forget(dst)
    log(f"Stimmprobe: {end - start:.1f} s – „{text[:90]}…“")
    return dst, end - start, text


def _write_meta(wav: Path, d: dict) -> None:
    wav.with_suffix(".json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def reference(name: str) -> tuple[Path, str]:
    """(sample file, its transcript). Older/longer samples are trimmed to the best ~10 s once, automatically."""
    wav = voice_file(name)
    meta_f = wav.with_suffix(".json")
    meta = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
    ref = VOICES_DIR / f".{wav.stem}_ref.wav"
    if meta.get("ref_text") and meta.get("ref_file") == ref.name and ref.exists() and \
            ref.stat().st_mtime >= wav.stat().st_mtime:
        return ref, meta["ref_text"]
    src = VOICES_DIR / f".{wav.stem}_quelle.wav"
    if meta.get("vorlage", 1) < REF_VERSION and src.exists():
        # made with an older rule and the whole recording is still there: pick the sample again (relaxed part)
        a16 = load_audio(src, 16000)
        start, end, text = _best_window(transcribe(a16, words=False), len(a16) / 16000)
        sr = 24000
        raw = VOICES_DIR / f".{wav.stem}_raw.wav"
        write_wav(raw, load_audio(src, sr)[int(start * sr):int(end * sr)], sr)
        run_ffmpeg("-i", str(raw), "-af", "highpass=f=50,loudnorm=I=-18:TP=-2:LRA=11", "-ac", "1", "-ar", str(sr),
                   str(wav))
        raw.unlink(missing_ok=True)
        meta.update({"ref_text": text, "vorlage": REF_VERSION, "sekunden": round(end - start, 1)})
        meta.pop("ref_file", None)
        _write_meta(wav, meta)
        ENGINE.forget(wav)
        return wav, text
    if meta.get("ref_text") and not meta.get("ref_file"):
        return wav, meta["ref_text"]          # made by create_voice: already the right sample
    a16 = load_audio(wav, 16000)
    segs = transcribe(a16, words=False)
    start, end, text = _best_window(segs, len(a16) / 16000)
    sr = 24000
    write_wav(ref, load_audio(wav, sr)[int(start * sr):int(end * sr)], sr)
    meta.update({"ref_text": text, "ref_file": ref.name})
    _write_meta(wav, meta)
    return ref, text


def delete_voice(name: str) -> None:
    p = VOICES_DIR / f"{safe_name(name)}.wav"
    ENGINE.forget(p)
    p.unlink(missing_ok=True)
    p.with_suffix(".json").unlink(missing_ok=True)
    (VOICES_DIR / f".{p.stem}_ref.wav").unlink(missing_ok=True)


# --- the cloning model ---------------------------------------------------------------
class Engine:
    def __init__(self) -> None:
        self.model = None
        self.device = "cpu"
        self._prompts: dict = {}
        self.lock = threading.Lock()  # one synthesis at a time

    def installed(self) -> bool:
        try:
            import qwen_tts  # noqa: F401
            return True
        except ImportError:
            return False

    def load(self, log=print):
        if self.model is not None:
            return self.model
        try:
            import torch
            from qwen_tts import Qwen3TTSModel
        except ImportError as e:
            raise RuntimeError("Das Stimmen-Modul fehlt. Bitte „CarPlug-Studio-Installieren.bat“ erneut ausführen.") from e
        if torch.cuda.is_available():
            self.device = "cuda:0"
            dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        else:
            self.device, dtype = "cpu", torch.float32
            torch.set_num_threads(max(1, (__import__("os").cpu_count() or 4)))
        log(f"Lade Stimmen-Modell ({'Grafikkarte' if self.device != 'cpu' else 'Prozessor'}) – "
            "beim allerersten Mal wird es heruntergeladen (ca. 4 GB)…")
        self.model = Qwen3TTSModel.from_pretrained(MODEL_ID, device_map=self.device, dtype=dtype)
        return self.model

    def unload_if_cpu(self) -> None:
        """Without a graphics card the model sits in normal memory (~7 GB). Free it before the heavy video work,
        otherwise 4K clips can run the PC out of memory. It is loaded again for the next video."""
        if self.model is None or self.device != "cpu":
            return
        with self.lock:
            self.model, self._prompts = None, {}
        import gc
        gc.collect()

    def forget(self, ref: Path) -> None:
        self._prompts = {k: v for k, v in self._prompts.items() if k[0] != ref.stem}

    def _prompt(self, name: str):
        ref, text = reference(name)
        key = (voice_file(name).stem, ref.stat().st_mtime)
        if key not in self._prompts:
            self._prompts[key] = self.model.create_voice_clone_prompt(
                ref_audio=str(ref), ref_text=speech.spoken_sentence(text))
        return self._prompts[key]

    def _generate(self, text: str, prompt, language: str, style: str, seed: int | None) -> tuple[np.ndarray, int]:
        import torch
        if seed is not None:
            torch.manual_seed(seed)
        opts = STYLES.get(style, STYLES["Natürlich"])
        import gc
        with torch.inference_mode():   # no autograd buffers – several takes in a row must not pile up memory
            wavs, sr = self.model.generate_voice_clone(text=text, language=QWEN_LANG.get(language, "German"),
                                                       voice_clone_prompt=prompt, do_sample=True,
                                                       max_new_tokens=_max_tokens(text), **opts)
        out = np.array(wavs[0], dtype=np.float32)
        del wavs
        _release_memory()
        return out, sr

    def speak_sentences(self, sentences: list[str], voice: str, language: str = "de", style: str = "Natürlich",
                        seed: int | None = None, log=print, check: bool = True) -> list[Spoken]:
        """Sentences -> audio in your voice, spoken in natural paragraphs, with exact word timings per sentence."""
        out: list[Spoken] = []
        with self.lock:
            self.load(log)
            prompt = self._prompt(voice)
            try:
                ref_audio = load_audio(reference(voice)[0])
                ref_pitch = pitch_stats(ref_audio, 16000)
                ref_low = _pitch(ref_audio, 16000)
                end_floor = 100.0 * 2 ** (float(np.percentile(ref_low, 10)) / 12) if len(ref_low) >= 50 else None
            except Exception:   # noqa: BLE001 – the check is a bonus, never a reason to fail
                ref_pitch = end_floor = None
            spare = 3   # extra takes per video beyond two per paragraph (each take costs time and some memory)
            for c, group in enumerate(_paragraphs(sentences, language)):
                if c and self.device == "cpu" and _rss_gb() > 9.5:
                    # takes leave memory behind; a fresh model frees it (else a long video can run out of memory)
                    self.model, self._prompts, prompt = None, {}, None
                    _release_memory()
                    self.load(log)
                    prompt = self._prompt(voice)
                toks = [(i, t) for i, sent in group for t in _tokens(sent, language)]
                text = " ".join(_spoken(sent, language) for _, sent in group)
                first, last = group[0][0] + 1, group[-1][0] + 1
                log(f"🎙️ Spreche {'Satz ' + str(first) if first == last else f'Sätze {first}–{last}'} "
                    f"von {len(sentences)}: {group[0][1][:60]}…")
                best = None
                tries = MAX_TAKES
                for attempt in range(tries):   # takes the best take, like a speaker repeating a line
                    if attempt >= 4:   # two more only if no take so far is clean (a garbled word must not slip in)
                        if best[3] >= 0.9:
                            break
                    elif attempt >= 2:
                        if spare <= 0 and best[3] >= 0.9:
                            break
                        spare -= 1
                    audio, sr = self._generate(text, prompt, language, style,
                                               None if seed is None else seed * 1000 + c * 10 + attempt)
                    audio = _trim(audio, sr)
                    words, score = align(audio, sr, [t for _, t in toks], language) if check else (None, 1.0)
                    if check:
                        pen = _pitch_penalty(audio, sr, ref_pitch)
                        if pen >= 0.01:
                            log(f"   ~ Stimmlage springt ({pen:.0%} Abzug)")
                        score -= pen
                    _release_memory()
                    if best is None or score > best[3]:
                        best = (audio, sr, words, score)
                    if attempt >= 1 and best[3] >= 0.95:   # always two takes, more (up to 4) if neither is clean
                        break
                    if attempt < tries - 1 and (attempt < 1 or spare > 0 or best[3] < 0.9):
                        log(f"   ↻ nicht ganz sauber gesprochen ({score:.0%}) – neuer Versuch")
                audio, sr, words, _ = best
                words = words or estimate([t for _, t in toks], len(audio) / sr)
                audio, words = _tighten_letters(audio, sr, words)
                audio = _lift_sentence_ends(audio, sr, words, [i for i, _ in toks], end_floor)
                out += _split_paragraph(audio, sr, group, toks, words)
        return out


def _tokens(sentence: str, language: str) -> list[tuple[str, str]]:
    return speech.tokens(sentence) if language == "de" else [(t, t) for t in sentence.split()]


def _spoken(sentence: str, language: str) -> str:
    return speech.spoken_sentence(sentence) if language == "de" else sentence


def _paragraphs(sentences: list[str], language: str) -> list[list[tuple[int, str]]]:
    """Group sentences into paragraphs of up to ~CHUNK_CHARS spoken characters."""
    groups, cur, n = [], [], 0
    for i, s in enumerate(sentences):
        k = len(_spoken(s, language))
        if cur and n + k > CHUNK_CHARS:
            groups.append(cur)
            cur, n = [], 0
        cur.append((i, s))
        n += k
    return groups + ([cur] if cur else [])


LETTER_SECONDS = 0.42   # how long "GTI" takes in normal speech; spelled slowly it is ~0.65 s


def _stretch(x: np.ndarray, sr: int, tempo: float) -> np.ndarray:
    """Faster speech without a higher voice (ffmpeg atempo)."""
    p = subprocess.run([ffmpeg(), "-loglevel", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-",
                        "-af", f"atempo={tempo:.4f}", "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(),
                       capture_output=True)
    y = np.frombuffer(p.stdout, np.float32)
    return y if p.returncode == 0 and len(y) else x


def _tighten_letters(audio: np.ndarray, sr: int, words: list[Word]) -> tuple[np.ndarray, list[Word]]:
    """'Geh-Teh-Ih' comes out crisp and German, but slow: squeeze just that word to normal speaking speed."""
    for i, w in enumerate(words):
        if w.text.strip(" .,:;!?").lower() not in LETTER_WORDS or w.start < 0 or w.end <= w.start:
            continue
        dur = w.end - w.start
        if dur <= LETTER_SECONDS * 1.08:
            continue
        tempo = min(dur / LETTER_SECONDS, 1.6)
        a, b = int(w.start * sr), int(w.end * sr)
        fast = _stretch(audio[a:b], sr, tempo)
        f = min(int(0.008 * sr), len(fast) // 4, a, len(audio) - b)   # tiny crossfades, no clicks at the joins
        if f > 0:
            fast = fast.copy()
            fast[:f] = fast[:f] * np.linspace(0, 1, f) + audio[a:a + f] * np.linspace(1, 0, f)
            fast[-f:] = fast[-f:] * np.linspace(1, 0, f) + audio[b - f:b] * np.linspace(0, 1, f)
        audio = np.concatenate([audio[:a], fast, audio[b:]])
        shift = dur - len(fast) / sr
        w.end = w.start + len(fast) / sr
        for v in words[i + 1:]:
            if v.start >= 0:
                v.start, v.end = v.start - shift, v.end - shift
    return audio, words


def _lift_sentence_ends(audio: np.ndarray, sr: int, words: list[Word], owner: list[int],
                        floor: float | None, keep: float = 0.3) -> np.ndarray:
    """At the end of a statement the clone tends to drop below your natural range (≈80 Hz where you end at
    ≈110 Hz) and stay down there – that is what sounds robotic. Lift only those low tails back into your range
    (Praat PSOLA, keeps the voice's sound), the rest of the take stays untouched. Questions are left alone."""
    if not floor or not words:
        return audio
    try:
        import parselmouth
        from parselmouth.praat import call
    except ImportError:
        return audio
    regions = []
    for k, w in enumerate(words):
        last = k + 1 == len(words) or owner[k + 1] != owner[k]
        if not last or w.start < 0 or w.text.rstrip().endswith("?"):
            continue
        nxt = next((v.start for v in words[k + 1:] if v.start >= 0), len(audio) / sr)
        regions.append((max(w.start - 0.15, 0.0), max(nxt, w.end)))
    if not regions:
        return audio
    try:
        snd = parselmouth.Sound(audio.astype(np.float64), sr)
        man = call(snd, "To Manipulation", 0.01, 65, 320)
        tier = call(man, "Extract pitch tier")
        n = call(tier, "Get number of points")
        pts = [(call(tier, "Get time from index", i), call(tier, "Get value at index", i)) for i in range(1, n + 1)]
        call(tier, "Remove points between", 0, len(audio) / sr + 1)
        for t, f in pts:
            if f < floor and any(a <= t <= b for a, b in regions):
                f = floor - (floor - f) * keep   # still falls a little, like you, but stays in your range
            call(tier, "Add point", t, f)
        call([man, tier], "Replace pitch tier")
        lifted = call(man, "Get resynthesis (overlap-add)").values[0].astype(np.float32)
    except Exception:   # noqa: BLE001 – a polish step, never a reason to fail
        return audio
    lifted = np.pad(lifted, (0, max(0, len(audio) - len(lifted))))[:len(audio)]
    out, fade = audio.astype(np.float32).copy(), int(sr * 0.02)
    for a, b in regions:
        i, j = int(a * sr), min(int(b * sr), len(audio))
        if j - i <= 2 * fade:
            continue
        w = np.ones(j - i, np.float32)
        w[:fade], w[-fade:] = np.linspace(0, 1, fade), np.linspace(1, 0, fade)
        out[i:j] = out[i:j] * (1 - w) + lifted[i:j] * w
    return out


def _split_paragraph(audio: np.ndarray, sr: int, group, toks, words: list[Word]) -> list[Spoken]:
    """Cut a paragraph into its sentences in the middle of the natural pause between them."""
    owner = [i for i, _ in toks]
    out, start = [], 0.0
    for k, (i, sent) in enumerate(group):
        ws = [w for w, o in zip(words, owner) if o == i]
        if k + 1 < len(group):
            nxt = next((w for w, o in zip(words, owner) if o == group[k + 1][0]), None)
            end = (ws[-1].end + nxt.start) / 2 if ws and nxt else (ws[-1].end + 0.1 if ws else start)
        else:
            end = len(audio) / sr
        end = max(end, start + 0.05)
        seg = audio[int(start * sr):int(end * sr)]
        out.append(Spoken(sent, seg, sr, [Word(w.text, w.start - start, w.end - start) for w in ws],
                          0.0 if k + 1 < len(group) else 0.15))
        start = end
    return out


def _trim(x: np.ndarray, sr: int) -> np.ndarray:
    """Remove only real silence at both ends. Measured as loudness over 10 ms relative to the loudest part, with
    generous margins – a hard sample threshold used to cut off soft beginnings like the "D" in "Dazu"."""
    hop = max(1, int(sr * 0.01))
    n = len(x) // hop
    if n < 3:
        return x
    rms = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9
    db = 20 * np.log10(rms / rms.max())
    loud = np.flatnonzero(db > -38)
    if not len(loud):
        return x
    a = max(0, loud[0] * hop - int(sr * 0.12))
    b = min(len(x), (loud[-1] + 1) * hop + int(sr * 0.15))
    y = x[a:b].copy()
    f = min(len(y) // 4, int(sr * 0.008))
    if f:
        y[:f] *= np.linspace(0, 1, f)
        y[-f:] *= np.linspace(1, 0, f)
    return y


LETTER_WORDS = {"gti", "gtd", "gte", "tsi", "tdi", "dsg"}   # spoken letter by letter (see speech.BUILTIN)


def align(audio: np.ndarray, sr: int, toks: list[tuple[str, str]], language: str) -> tuple[list[Word] | None, float]:
    """Listen to the generated sentence: returns written-word timings and how well it matches the text (0..1)."""
    try:
        pad = 0.4   # a little silence first, so Whisper does not miss the first word of the take
        a16 = np.concatenate([np.zeros(int(16000 * pad), np.float32), resample(audio, sr, 16000)])
        segs = [(s0 - pad, s1 - pad, t, [(w, ws - pad, we - pad, pr) for w, ws, we, pr in wl])
                for s0, s1, t, wl in transcribe(a16, language, probs=True)]
    except Exception:
        return None, 1.0
    heard = []  # Whisper writes "143.000 km" – compare in spoken form ("hundertdreiundvierzigtausend Kilometer")
    merged = []  # Whisper splits numbers: "143" ".000" -> "143.000"
    unsure = 0   # words Whisper was unsure about = often slurred or oddly pronounced
    for *_, ws in segs:
        for w, s, e, pr in ws:
            unsure += pr < 0.35
            if w.strip(" .,:;!?").lower() in LETTER_WORDS and pr < 0.85:
                unsure += 3   # a spelled name like GTI must come out crisp – "GRT-E" or "GT-Ei" sounds wrong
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
    # strict: every word must be there and sound right (letters alone forgave "Fehlerspeiche")
    score = (0.5 * difflib.SequenceMatcher(None, "".join(a), "".join(b), autojunk=False).ratio()
             + 0.5 * sm.ratio()) if a else 1.0
    score -= 0.02 * unsure
    # each word that came out wrong costs extra: one slurred "GRTI" among 30 words barely moves the ratios
    missed = len(a) - sum(blk.size for blk in sm.get_matching_blocks())
    score -= 0.03 * min(missed, 5)
    hit = {blk.a + k for blk in sm.get_matching_blocks() for k in range(blk.size)}
    wrong_numbers = {ti for j, (_, ti) in enumerate(flat) if j not in hit and re.search(r"\d", toks[ti][0])}
    score -= 0.08 * len(wrong_numbers)   # a wrong price or mileage is the worst mistake a car video can make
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
    return words, score - _rhythm_penalty(words, toks, audio, sr)


def _pitch(x: np.ndarray, sr: int) -> np.ndarray:
    """Voice pitch in semitones (above 100 Hz) for the voiced parts."""
    import librosa   # comes with qwen-tts
    x = x.astype(np.float32)
    if sr != 16000:
        x = resample(x, sr, 16000).astype(np.float32)
    if len(x) < 16000:
        return np.zeros(0)
    f = librosa.yin(x, fmin=65, fmax=300, sr=16000, frame_length=1024, hop_length=160)
    rms = librosa.feature.rms(y=x, frame_length=1024, hop_length=160)[0][:len(f)]
    loud = rms[rms > 1e-4]
    v = (rms > 0.25 * np.median(loud) if len(loud) else rms > 0) & (f > 66) & (f < 295)
    return 12 * np.log2(f[v] / 100.0)


def pitch_stats(x: np.ndarray, sr: int) -> tuple[float, float] | None:
    """(median, spread) of the voice pitch – spread = middle 50 % range, in semitones."""
    p = _pitch(x, sr)
    if len(p) < 50:
        return None
    return float(np.median(p)), float(np.subtract(*np.percentile(p, [75, 25])))


def _pitch_penalty(audio: np.ndarray, sr: int, ref: tuple[float, float] | None) -> float:
    """A take whose pitch jumps around much more than your original recording (or sits clearly higher/lower)
    sounds like a list read out, not like flowing speech; one that is much flatter sounds bored. The take that
    sounds like you wins."""
    if not ref:
        return 0.0
    st = pitch_stats(audio, sr)
    if not st:
        return 0.0
    med, spread = st
    pen = 0.03 * max(0.0, abs(med - ref[0]) - 1.5) + 0.05 * max(0.0, spread - ref[1] - 0.8)
    # clearly flatter than you speak = bored / robotic: the take with natural ups and downs wins
    pen += 0.04 * max(0.0, ref[1] - spread - 1.0)
    return min(pen, 0.15)


def _rhythm_penalty(words: list[Word], toks: list[tuple[str, str]], audio: np.ndarray | None = None,
                    sr: int = 24000) -> float:
    """Odd pauses: a full stop or colon run straight into the next sentence (no breath – measured in the audio,
    not only from Whisper's timestamps), or a long hole in the middle of a sentence."""
    loud = None
    if audio is not None and len(audio) > sr // 10:
        hop = int(sr * 0.01)
        n = len(audio) // hop
        rms = np.sqrt((audio[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9
        loud = 20 * np.log10(rms / np.percentile(rms, 95))
    pen = 0.0
    for k in range(len(words) - 1):
        gap = words[k + 1].start - words[k].end
        mark = toks[k][0].rstrip()[-1:]
        if mark in ".!?:":
            breath = gap >= 0.12
            if loud is not None:   # a real pause: at least 120 ms clearly quieter around the boundary
                a = int(max(0.0, words[k].end - 0.15) * 100)
                b = int((words[k + 1].start + 0.15) * 100)
                quiet = loud[a:b] < -28
                run = best = 0
                for q in quiet:
                    run = run + 1 if q else 0
                    best = max(best, run)
                breath = best >= 12
            if not breath:
                pen += 0.06    # no breath at the end of a sentence – sounds rushed, like reading a list
        elif mark in ",;":
            pen += 0.03 if gap > 0.9 else 0.0
        elif gap > 0.55:
            pen += 0.05        # a hole in the middle of a sentence
    return pen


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


def _has_filter(name: str) -> bool:
    p = subprocess.run([ffmpeg(), "-hide_banner", "-filters"], capture_output=True, text=True, errors="replace")
    return f" {name} " in p.stdout


SOUNDS = ["Handy im Zimmer (wie Original)", "Sauber (Studio)"]


def studio_sound(src: Path, dst: Path, speed: float = 1.0, sr: int = 44100, voice: str = "",
                 sound: str = SOUNDS[0], room_amount: float = 0.5, seed: int = 0) -> None:
    """Default: sounds like your phone recording in your room (colour, small room, room tone – measured from your
    own recording). 'Sauber': only gentle cleanup. Both with even loudness (−14 LUFS for TikTok)."""
    chain = []
    if abs(speed - 1.0) > 0.01:
        sp = min(max(speed, 0.7), 1.4)
        # rubberband keeps the voice natural when changing the tempo (atempo sounds metallic)
        chain.append(f"rubberband=tempo={sp:.3f}:pitchq=quality:formant=preserved" if _has_filter("rubberband")
                     else f"atempo={sp:.3f}")
    tmp = None
    if sound == SOUNDS[0] and voice:
        try:
            from . import room
            wav = voice_file(voice)
            prof = room.load_profile(wav, load_audio)
            x = load_audio(src, 24000)
            tmp = src.with_name(src.stem + "_raum.wav")
            write_wav(tmp, room.phone_room(x, 24000, prof, float(room_amount), seed), 24000)
            src = tmp
            # a phone evens out the level a little by itself (gentle, no pumping)
            chain.append("acompressor=threshold=0.12:ratio=2:attack=10:release=150:makeup=1")
        except Exception as e:  # never fail a video because of the effect
            print("Raumklang übersprungen:", e)
    chain.append("highpass=f=60,loudnorm=I=-14:TP=-1.5:LRA=11")
    codec = ["-c:a", "libmp3lame", "-b:a", "192k"] if dst.suffix == ".mp3" else []
    try:
        run_ffmpeg("-i", str(src), "-af", ",".join(chain), "-ac", "1", "-ar", str(sr), *codec, str(dst))
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)


def text_to_speech(text: str, voice: str, out: Path, language: str = "de", style: str = "Natürlich",
                   speed: float = 1.0, log=print, sound: str = SOUNDS[0], room_amount: float = 0.5) -> Path:
    """Plain text-to-speech: any text -> MP3/WAV in your voice (paragraph breaks become longer pauses)."""
    sentences, breaks = [], set()
    for para in re.split(r"\n\s*\n", text.strip()):
        part = speech.split_sentences(para)
        sentences += part
        if part:
            breaks.add(len(sentences) - 1)
    if not sentences:
        raise ValueError("Kein Text zum Vorlesen.")
    t0 = time.time()
    spoken = ENGINE.speak_sentences(sentences, voice, language, style, log=log)
    sr = spoken[0].sr
    parts = []
    for i, s in enumerate(spoken):
        pause = 0.45 if i in breaks and i + 1 < len(spoken) else s.pause_after
        parts += [s.audio, np.zeros(int(sr * pause), np.float32)]
    raw = out.with_name(out.stem + "_roh.wav")
    parts.append(np.zeros(int(sr * 0.25), np.float32))   # a little room tone at the end, like a real recording
    write_wav(raw, np.concatenate([np.zeros(int(sr * 0.15), np.float32)] + parts), sr)
    studio_sound(raw, out, speed, voice=voice, sound=sound, room_amount=room_amount)
    raw.unlink(missing_ok=True)
    log(f"Fertig in {time.time() - t0:.0f} s.")
    return out


ENGINE = Engine()
