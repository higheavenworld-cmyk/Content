"""One-time preparation: download all AI models (so the first video starts right away) and turn any video/audio
placed in the folder `stimmen` into a voice automatically."""
from __future__ import annotations

import sys

from .config import VOICES_DIR

MEDIA = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".mp3", ".m4a", ".aac", ".ogg", ".flac"}


def voices_from_folder(log=print) -> None:
    """E.g. your example video copied to stimmen/ -> stimmen/<name>.wav (the original file stays untouched)."""
    from . import voice
    for f in sorted(VOICES_DIR.iterdir()):
        if f.suffix.lower() in MEDIA and not (VOICES_DIR / f"{voice.safe_name(f.stem)}.wav").exists():
            log(f"Stimme wird aus {f.name} angelegt…")
            try:
                p, secs, _ = voice.create_voice(f.stem, str(f), log)
                log(f"  ✅ Stimme „{p.stem}“ ({secs:.0f} s Sprache)")
            except Exception as e:
                log(f"  ❌ {f.name}: {e}")


def download_models(log=print) -> None:
    from . import vision, voice
    log("[1/3] Stimmen-Modell (Chatterbox, ca. 3 GB)…")
    voice.ENGINE.load(log)
    log("[2/3] Hör-Modell (Whisper)…")
    voice.whisper()
    log("[3/3] Bild-KI (SigLIP 2) und Texterkennung…")
    vision.available()
    from .clips import _ocr
    _ocr()
    log("Alle Modelle sind bereit.")


if __name__ == "__main__":
    if "--models" in sys.argv:
        download_models()
    voices_from_folder()
