"""Paths, look and user settings for CarPlug Studio."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"
CLIPS_DIR = ROOT / "clips"          # your own recordings (phone filming the laptop etc.)
VOICES_DIR = ROOT / "stimmen"       # your voice samples – never uploaded to the (public) repository
MUSIC_DIR = ROOT / "musik"          # optional background music (your own / royalty-free files)
OUTPUT_DIR = ROOT / "ausgabe"
WORK_DIR = ROOT / ".arbeit"
CACHE_DIR = ROOT / ".modelle"
SETTINGS_FILE = ROOT / "einstellungen.json"
HISTORY_FILE = ROOT / "verlauf.json"  # fingerprints of scripts already made, so no variant repeats

W, H, FPS = 1080, 1920, 30
FONT_CAPTION = FONTS / "Montserrat-ExtraBold.ttf"
BRAND_HASHTAGS = ["#carplug", "#autokauf", "#gebrauchtwagen", "#auto"]

LENGTHS = {"Kurz (~30 s)": 26, "Normal (~40 s)": 40, "Lang (~50 s)": 56}

CAPTION_STYLES = [
    "Ein Wort, weiß (wie Beispiel)",
    "Ein Wort, Schlüsselwörter rot",
    "2–3 Wörter, aktives Wort gelb",
    "Keine Untertitel",
]

DEFAULT_SETTINGS = {
    "voice": "",                          # default voice (empty = newest)
    "language": "de",
    "style": "Natürlich",
    "speed": 1.25,                        # the model speaks slower than you – 1.25 matches your example video
    "caption_style": CAPTION_STYLES[0],
    "caption_pos": 0.74,                  # vertical position of captions (0 = top, 1 = bottom)
    "length": "Normal (~40 s)",
    "zoom": True,                         # slowly push in on what is being talked about
    "clip_sound": 0.0,                    # original sound of the clips under the voice (0 = off)
    "music_volume": 0.0,                  # background music from the folder `musik` (0 = off)
    "ollama_model": "qwen2.5:7b",         # optional local AI for free-form instructions
    "ollama_url": "http://localhost:11434",
    # pronunciation: written = spoken (captions keep the written word)
    "aussprache": "CarPlug = Kahr Plagg",
}


def load_settings() -> dict:
    data = dict(DEFAULT_SETTINGS)
    try:
        data.update(json.loads(SETTINGS_FILE.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    return data


def save_settings(**changes) -> dict:
    data = load_settings()
    data.update(changes)
    SETTINGS_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return data


for _d in (CLIPS_DIR, VOICES_DIR, MUSIC_DIR, OUTPUT_DIR, WORK_DIR):
    _d.mkdir(parents=True, exist_ok=True)
